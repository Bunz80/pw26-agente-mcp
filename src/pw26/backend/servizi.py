"""Logica di dominio della biglietteria (indipendente da MCP).

Il server MCP (pw26.mcp_server.server) è un sottile adattatore sopra questa classe:
così le regole sono testabili senza modello linguistico né protocollo.
"""

from __future__ import annotations

import hashlib
import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path

from pydantic import BaseModel, Field

from pw26.backend.genera import IVA_DEFAULT, IVA_PER_TIPOLOGIA, PORTI_PASSEGGERI, TIPOLOGIE_VEICOLO


class ErroreDominio(Exception):
    """Errore di business comprensibile all'utente (parametro non valido, posti esauriti...)."""


class Corsa(BaseModel):
    id_corsa: int
    data: str
    ora: str
    tratta: str
    nave: str
    durata_minuti: int | None
    stato: str = Field(description="'regolare' oppure 'sospesa'/'chiusa'")


class Sezione(BaseModel):
    sezione: str
    capacita: int | None = Field(description="None = capacità non limitata in configurazione")
    occupati: float
    liberi: float | None = Field(description="None = nessun limite")


class RigaRichiesta(BaseModel):
    codice_biglietto: str = Field(description="Codice del biglietto, es. DCKA (adulto), DCKB (bambino 4-12). Per i veicoli usare "
                                              "AUTO, CAMPER o COMMERCIALE insieme a lunghezza_m: il codice esatto lo sceglie il sistema")
    quantita: int = Field(ge=1, le=50)
    lunghezza_m: float | None = Field(default=None, gt=0, le=20, description="Lunghezza del veicolo in metri (con AUTO, CAMPER, COMMERCIALE)")


# Famiglie di veicoli: il codice esatto dipende dalla lunghezza (biglietti.lunghezza_max), non va lasciato al modello.
FAMIGLIE_VEICOLO = {"AUTO": ("AA", "AB", "AC"), "CAMPER": ("KA", "KB"),
                    "COMMERCIALE": tuple(f"C{m:03d}" for m in (45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, 110, 120, 130, 140, 150, 160))}


class RigaPreventivo(BaseModel):
    codice_biglietto: str
    descrizione: str
    quantita: int
    prezzo_unitario: float
    iva_percentuale: int
    importo: float


class Preventivo(BaseModel):
    id_corsa: int
    tariffa: str
    righe: list[RigaPreventivo]
    totale: float


class Cliente(BaseModel):
    id_cliente: int
    nominativo: str
    partita_iva: str | None
    citta: str | None
    email: str | None


class Prenotazione(BaseModel):
    numero: str
    stato: str
    creata_il: str
    cliente: str
    corse: list[Corsa]
    righe: list[RigaPreventivo]
    totale: float
    pagato: float
    modalita_pagamento: str | None


def _normalizza(testo: str) -> str:
    t = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode().upper()
    return " ".join(t.replace("'", " ").split())


class Biglietteria:
    def __init__(self, percorso_db: str | Path) -> None:
        if not Path(percorso_db).exists():
            raise FileNotFoundError(f"Base dati non trovata: {percorso_db} (eseguire pw26.backend.genera)")
        self.db = sqlite3.connect(percorso_db, check_same_thread=False)
        self.db.row_factory = sqlite3.Row

    # ---------- lettura ----------

    def porti(self) -> dict[int, str]:
        righe = self.db.execute(
            f"SELECT p.id_porto, t.nome FROM porti p JOIN porti_testi t ON t.id_porto = p.id_porto AND t.id_lingua = 1 "
            f"WHERE p.id_porto IN {tuple(PORTI_PASSEGGERI)} AND p.deleted_at IS NULL"
        )
        return {r["id_porto"]: r["nome"] for r in righe}

    def _porto(self, nome: str) -> int:
        cercato = _normalizza(nome)
        porti = self.porti()
        trovati = [i for i, n in porti.items() if _normalizza(n) == cercato] or [i for i, n in porti.items() if cercato in _normalizza(n)]
        if len(trovati) != 1:
            raise ErroreDominio(f"Porto '{nome}' non riconosciuto. Porti serviti: {', '.join(sorted(porti.values()))}")
        return trovati[0]

    def _corsa(self, id_corsa: int) -> sqlite3.Row:
        r = self.db.execute(
            """SELECT c.*, tt.descrizione tratta, n.descrizione nave, tn.tempo_percorrenza
               FROM corse c
               JOIN tratte_testi tt ON tt.id_tratta = c.id_tratta AND tt.id_lingua = 1
               LEFT JOIN navi_configurazioni nc ON nc.id_configurazione = c.id_configurazione
               LEFT JOIN navi n ON n.id_nave = nc.id_nave
               LEFT JOIN tratte_navi tn ON tn.id_tratta = c.id_tratta AND tn.id_nave = nc.id_nave
               WHERE c.id_corsa = ? AND c.deleted_at IS NULL""",
            (id_corsa,),
        ).fetchone()
        if r is None:
            raise ErroreDominio(f"Corsa {id_corsa} inesistente")
        return r

    @staticmethod
    def _a_corsa(r: sqlite3.Row) -> Corsa:
        stato = "sospesa" if r["flag_sospeso"] else "chiusa" if r["flag_chiuso"] else "regolare"
        return Corsa(id_corsa=r["id_corsa"], data=r["partenza_data"], ora=(r["partenza_ora"] or "")[:5], tratta=r["tratta"],
                     nave=r["nave"] or "n.d.", durata_minuti=r["tempo_percorrenza"], stato=stato)

    def cerca_corse(self, partenza: str, arrivo: str, data: str, dalle: str | None = None) -> list[Corsa]:
        try:
            giorno = date.fromisoformat(data)
        except ValueError as e:
            raise ErroreDominio(f"Data '{data}' non valida: usare il formato AAAA-MM-GG") from e
        da, a = self._porto(partenza), self._porto(arrivo)
        if da == a:
            raise ErroreDominio("Porto di partenza e di arrivo coincidono")
        righe = self.db.execute(
            """SELECT c.id_corsa FROM corse c JOIN tratte t ON t.id_tratta = c.id_tratta
               WHERE t.id_porto_partenza = ? AND t.id_porto_arrivo = ? AND c.partenza_data = ?
                 AND c.partenza_ora >= ? AND c.deleted_at IS NULL ORDER BY c.partenza_ora""",
            (da, a, giorno.isoformat(), (dalle or "00:00")[:5]),
        ).fetchall()
        return [self._a_corsa(self._corsa(r["id_corsa"])) for r in righe]

    def _sezioni_biglietto(self, id_configurazione: int) -> dict[int, int]:
        mappa: dict[int, int] = {}
        for r in self.db.execute(
            """SELECT b.id_biglietto, s.id_ncs FROM navi_configurazioni_sezioni s
               JOIN navi_configurazioni_sezioni_biglietti b ON b.id_ncs = s.id_ncs
               WHERE s.id_configurazione = ? ORDER BY b.priorita""",
            (id_configurazione,),
        ):
            mappa.setdefault(r["id_biglietto"], r["id_ncs"])
        return mappa

    def _occupazione(self, id_corsa: int, id_configurazione: int) -> dict[int, float]:
        sezione = self._sezioni_biglietto(id_configurazione)
        occupato: dict[int, float] = {}
        for r in self.db.execute(
            """SELECT ld.id_biglietto, b.unita_allocata, d.quantita FROM prenotazioni_dettaglio d
               JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione AND p.deleted_at IS NULL
               JOIN listini_dettaglio_log l ON l.id_log = d.id_log
               JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
               JOIN biglietti b ON b.id_biglietto = ld.id_biglietto
               WHERE d.id_corsa = ? AND d.deleted_at IS NULL""",
            (id_corsa,),
        ):
            ncs = sezione.get(r["id_biglietto"])
            if ncs is not None:
                occupato[ncs] = occupato.get(ncs, 0) + r["unita_allocata"] * r["quantita"]
        return occupato

    def disponibilita(self, id_corsa: int) -> list[Sezione]:
        c = self._corsa(id_corsa)
        occupato = self._occupazione(id_corsa, c["id_configurazione"])
        out = []
        for r in self.db.execute(
            """SELECT s.id_ncs, s.capacita, ns.nome FROM navi_configurazioni_sezioni s
               JOIN navi_sezioni ns ON ns.id_sezione = s.id_sezione
               WHERE s.id_configurazione = ? AND s.deleted_at IS NULL ORDER BY ns.id_sezione""",
            (c["id_configurazione"],),
        ):
            occ = round(occupato.get(r["id_ncs"], 0.0), 1)
            cap = r["capacita"] or None
            out.append(Sezione(sezione=r["nome"], capacita=cap, occupati=occ, liberi=None if cap is None else round(max(0, cap - occ), 1)))
        return out

    def risolvi_codice(self, riga: RigaRichiesta) -> RigaRichiesta:
        """AUTO/CAMPER/COMMERCIALE + lunghezza → codice del listino (la classe più piccola che contiene il veicolo)."""
        famiglia = FAMIGLIE_VEICOLO.get(riga.codice_biglietto.upper())
        if famiglia is None:
            return riga
        if riga.lunghezza_m is None:
            raise ErroreDominio(f"Per {riga.codice_biglietto.upper()} indicare la lunghezza del veicolo (lunghezza_m)")
        segnaposto = ",".join("?" * len(famiglia))
        classi = self.db.execute(f"SELECT codice, lunghezza_max FROM biglietti WHERE codice IN ({segnaposto}) ORDER BY lunghezza_max",
                                 famiglia).fetchall()
        for c in classi:
            if riga.lunghezza_m <= c["lunghezza_max"] + 1e-9:
                return RigaRichiesta(codice_biglietto=c["codice"], quantita=riga.quantita, lunghezza_m=riga.lunghezza_m)
        raise ErroreDominio(f"Nessuna classe {riga.codice_biglietto.upper()} per un veicolo di {riga.lunghezza_m} m "
                            f"(massimo {classi[-1]['lunghezza_max']} m)")

    def preventivo(self, id_corsa: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Preventivo:
        if not righe:
            raise ErroreDominio("Indicare almeno un biglietto")
        righe = [self.risolvi_codice(r) for r in righe]
        c = self._corsa(id_corsa)
        out, totale = [], 0.0
        for riga in righe:
            r = self.db.execute(
                """SELECT b.id_biglietto, b.id_tipologia_passeggero, bt.descrizione, l.prezzo, l.id_log
                   FROM biglietti b
                   JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
                   JOIN listini_dettaglio ld ON ld.id_biglietto = b.id_biglietto AND ld.id_listino = ?
                   JOIN tariffe t ON t.id_tariffa = ld.id_tariffa AND t.codice = ?
                   JOIN listini_dettaglio_log l ON l.id_log = ld.id_log
                   WHERE b.codice = ? AND b.flag_attivo = 1 AND l.prezzo > 0""",
                (c["id_listino"], tariffa.upper(), riga.codice_biglietto.upper()),
            ).fetchone()
            if r is None:
                raise ErroreDominio(f"Biglietto '{riga.codice_biglietto}' con tariffa '{tariffa}' non vendibile sulla corsa {id_corsa}")
            importo = round(r["prezzo"] * riga.quantita, 2)
            totale += importo
            out.append(RigaPreventivo(codice_biglietto=riga.codice_biglietto.upper(), descrizione=r["descrizione"], quantita=riga.quantita,
                                      prezzo_unitario=r["prezzo"], iva_percentuale=self._iva(r["id_tipologia_passeggero"])[1], importo=importo))
        return Preventivo(id_corsa=id_corsa, tariffa=tariffa.upper(), righe=out, totale=round(totale, 2))

    def _iva(self, tipologia: int) -> tuple[int, int]:
        id_iva = IVA_PER_TIPOLOGIA.get(tipologia, IVA_DEFAULT)
        perc = self.db.execute("SELECT percentuale FROM ive WHERE id_iva = ?", (id_iva,)).fetchone()
        return id_iva, perc[0] if perc else 0

    def cerca_clienti(self, testo: str, limite: int = 10) -> list[Cliente]:
        if len(testo.strip()) < 3:
            raise ErroreDominio("Inserire almeno 3 caratteri per la ricerca del cliente")
        like = f"%{testo.strip()}%"
        righe = self.db.execute(
            """SELECT id_cliente, ragione_sociale, partita_iva, citta, email FROM clienti
               WHERE deleted_at IS NULL AND (ragione_sociale LIKE ? OR partita_iva LIKE ? OR email LIKE ? OR codice_fiscale LIKE ?)
               ORDER BY ragione_sociale LIMIT ?""",
            (like, like, like, like, limite),
        )
        return [Cliente(id_cliente=r["id_cliente"], nominativo=r["ragione_sociale"], partita_iva=r["partita_iva"] or None,
                        citta=r["citta"], email=r["email"]) for r in righe]

    def dettaglio_prenotazione(self, numero: str) -> Prenotazione:
        p = self.db.execute(
            """SELECT p.*, cl.ragione_sociale FROM prenotazioni p LEFT JOIN clienti cl ON cl.id_cliente = p.id_cliente
               WHERE p.numero = ?""",
            (numero.strip().upper(),),
        ).fetchone()
        if p is None:
            raise ErroreDominio(f"Prenotazione {numero} inesistente")
        righe, corse, totale = [], {}, 0.0
        for d in self.db.execute(
            """SELECT d.*, b.codice, bt.descrizione, b.id_tipologia_passeggero FROM prenotazioni_dettaglio d
               JOIN listini_dettaglio_log l ON l.id_log = d.id_log
               JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
               JOIN biglietti b ON b.id_biglietto = ld.id_biglietto
               JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
               WHERE d.id_prenotazione = ? AND d.deleted_at IS NULL ORDER BY d.id_riga""",
            (p["id_prenotazione"],),
        ):
            corse.setdefault(d["id_corsa"], self._a_corsa(self._corsa(d["id_corsa"])))
            importo = round(d["prezzo"] * d["quantita"], 2)
            totale += importo
            righe.append(RigaPreventivo(codice_biglietto=d["codice"], descrizione=d["descrizione"], quantita=int(d["quantita"]),
                                        prezzo_unitario=d["prezzo"], iva_percentuale=self._iva(d["id_tipologia_passeggero"])[1], importo=importo))
        pag = self.db.execute(
            """SELECT SUM(pp.prezzo) pagato, MAX(m.nome) modalita FROM prenotazioni_pagamenti pp
               LEFT JOIN pagamenti_modalita m ON m.id_modalita = pp.id_modalita WHERE pp.id_prenotazione = ? AND pp.deleted_at IS NULL""",
            (p["id_prenotazione"],),
        ).fetchone()
        stato = "annullata" if p["deleted_at"] else "emessa" if p["id_movimento"] else "attiva"
        return Prenotazione(numero=p["numero"], stato=stato, creata_il=p["created_at"], cliente=p["ragione_sociale"] or "n.d.",
                            corse=list(corse.values()), righe=righe, totale=round(totale, 2), pagato=round(pag["pagato"] or 0, 2),
                            modalita_pagamento=pag["modalita"])

    # ---------- scrittura ----------

    def crea_prenotazione(self, id_corsa: int, id_cliente: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Prenotazione:
        c = self._corsa(id_corsa)
        if c["flag_sospeso"] or c["flag_chiuso"]:
            raise ErroreDominio(f"La corsa {id_corsa} non è prenotabile (sospesa o chiusa)")
        if not self.db.execute("SELECT 1 FROM clienti WHERE id_cliente = ? AND deleted_at IS NULL", (id_cliente,)).fetchone():
            raise ErroreDominio(f"Cliente {id_cliente} inesistente")
        righe = [self.risolvi_codice(r) for r in righe]
        prev = self.preventivo(id_corsa, righe, tariffa)
        sezione = self._sezioni_biglietto(c["id_configurazione"])
        occupato = self._occupazione(id_corsa, c["id_configurazione"])
        capacita = {r["id_ncs"]: r["capacita"] or 0 for r in self.db.execute(
            "SELECT id_ncs, capacita FROM navi_configurazioni_sezioni WHERE id_configurazione = ?", (c["id_configurazione"],))}
        info = []
        for riga in righe:
            b = self.db.execute(
                """SELECT b.id_biglietto, b.unita_allocata, b.id_tipologia_passeggero, ld.id_log FROM biglietti b
                   JOIN listini_dettaglio ld ON ld.id_biglietto = b.id_biglietto AND ld.id_listino = ?
                   JOIN tariffe t ON t.id_tariffa = ld.id_tariffa AND t.codice = ? WHERE b.codice = ?""",
                (c["id_listino"], tariffa.upper(), riga.codice_biglietto.upper()),
            ).fetchone()
            ncs = sezione.get(b["id_biglietto"])
            if ncs is None:
                raise ErroreDominio(f"Il biglietto {riga.codice_biglietto} non è previsto sulla nave di questa corsa")
            occupato[ncs] = occupato.get(ncs, 0) + b["unita_allocata"] * riga.quantita
            if capacita.get(ncs, 0) and occupato[ncs] > capacita[ncs]:
                raise ErroreDominio(f"Posti insufficienti per {riga.codice_biglietto} sulla corsa {id_corsa}")
            info.append(b)
        adesso = datetime.now().isoformat(sep=" ", timespec="seconds")
        with self.db:
            ultimo = self.db.execute("SELECT MAX(numero) FROM prenotazioni WHERE numero LIKE 'P26%'").fetchone()[0] or "P260000000"
            numero = f"P26{int(ultimo[3:]) + 1:07d}"
            cur = self.db.execute(
                """INSERT INTO prenotazioni (data, created_at, updated_at, stato, numero, id_anno, id_cliente, password, id_vettore_andata, updated_by, created_by)
                   VALUES (?, ?, ?, 0, ?, 2026, ?, ?, 1, 0, 0)""",
                (adesso, adesso, adesso, numero, id_cliente, hashlib.sha256(numero.encode()).hexdigest()),
            )
            id_pren = cur.lastrowid
            for i, (riga, b, rp) in enumerate(zip(righe, info, prev.righe), 1):
                id_iva, _ = self._iva(b["id_tipologia_passeggero"])
                self.db.execute(
                    """INSERT INTO prenotazioni_dettaglio (id_prenotazione, id_corsa, id_log, quantita, flag_ar, id_riga, prezzo, id_iva,
                       prezzo_prevendita, rimborsato, created_at, updated_at, updated_by) VALUES (?, ?, ?, ?, 'A', ?, ?, ?, 0, 0, ?, ?, 0)""",
                    (id_pren, id_corsa, b["id_log"], riga.quantita, i, rp.prezzo_unitario, id_iva, adesso, adesso),
                )
        return self.dettaglio_prenotazione(numero)

    def annulla_prenotazione(self, numero: str) -> Prenotazione:
        p = self.dettaglio_prenotazione(numero)
        if p.stato == "annullata":
            raise ErroreDominio(f"La prenotazione {numero} è già annullata")
        if p.stato == "emessa":
            raise ErroreDominio(f"La prenotazione {numero} ha già i biglietti emessi: serve un rimborso dalla biglietteria")
        adesso = datetime.now().isoformat(sep=" ", timespec="seconds")
        with self.db:
            self.db.execute("UPDATE prenotazioni SET deleted_at = ?, updated_at = ? WHERE numero = ?", (adesso, adesso, p.numero))
        return self.dettaglio_prenotazione(numero)
