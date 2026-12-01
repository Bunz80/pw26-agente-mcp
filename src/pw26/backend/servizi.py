"""Logica di dominio della biglietteria (indipendente da MCP).

Il server MCP (pw26.mcp_server.server) è un sottile adattatore sopra questa classe:
così le regole sono testabili senza modello linguistico né protocollo.
"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
import unicodedata
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime, time
from decimal import ROUND_HALF_UP, Decimal
from functools import wraps
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, Field

from pw26.backend.genera import IVA_DEFAULT, IVA_PER_TIPOLOGIA, OGGI, PORTI_PASSEGGERI, TIPOLOGIE_VEICOLO

# Causali di riga (prenotazioni_dettaglio.id_causale), come nel gestionale di riferimento:
# 1 = vendita (segno +), 2 = annullamento (segno -). La tabella delle causali non fa parte delle 30 del prototipo.
CAUSALE_VENDITA = 1
CAUSALE_ANNULLAMENTO = 2
# prenotazioni.stato è lo stato del pagamento della testata: 0 = confermata, 1 = in attesa di pagamento.
# Non esiste uno stato "annullata": l'annullamento è un documento di storno collegato (id_prenotazione_master).
STATO_CONFERMATA = 0
STATO_IN_ATTESA = 1
ADESSO_DEFAULT = datetime.combine(OGGI, time(12, 0))  # istante di riferimento dei dati sintetici
CENTESIMO = Decimal("0.01")
F = TypeVar("F", bound=Callable[..., Any])


def euro(valore: float | int | str | Decimal | None) -> Decimal:
    """Importo monetario arrotondato al centesimo (mezzo centesimo per eccesso), senza errori binari dei float."""
    return Decimal(str(valore or 0)).quantize(CENTESIMO, rounding=ROUND_HALF_UP)


def _serializzato(f: F) -> F:
    """Un solo accesso alla volta alla connessione condivisa (il server HTTP può servire più sessioni in parallelo)."""

    @wraps(f)
    def wrapper(self: "Biglietteria", *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            return f(self, *args, **kwargs)

    return wrapper  # type: ignore[return-value]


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


class Storno(BaseModel):
    numero: str = Field(description="Numero del documento di storno (prenotazione collegata all'originale)")
    data: str
    importo: float = Field(description="Totale stornato, negativo: somma delle righe originali con quantità negativa")
    da_restituire: float = Field(description="Quota già pagata registrata in negativo sul pagamento dello storno (0 se non pagata)")
    rimborsato: float = Field(description="Rimborso effettivamente eseguito dalla biglietteria (l'agente non esegue rimborsi)")


class Prenotazione(BaseModel):
    numero: str
    stato: str = Field(description="attiva | in attesa di pagamento | emessa | annullata | storno (documento di annullamento)")
    creata_il: str
    cliente: str
    corse: list[Corsa]
    righe: list[RigaPreventivo]
    totale: float = Field(description="Totale delle righe del documento, con gli importi originari")
    pagato: float
    modalita_pagamento: str | None
    annullamento: Storno | None = Field(default=None, description="Presente se la prenotazione è stata annullata")
    prenotazione_originale: str | None = Field(default=None, description="Per un documento di storno: la prenotazione annullata")


def _normalizza(testo: str) -> str:
    t = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode().upper()
    return " ".join(t.replace("'", " ").split())


class Biglietteria:
    def __init__(self, percorso_db: str | Path, adesso: Callable[[], datetime] | None = None) -> None:
        """adesso: orologio di riferimento (default: il giorno dei dati sintetici, così test e scenari sono riproducibili)."""
        if not Path(percorso_db).exists():
            raise FileNotFoundError(f"Base dati non trovata: {percorso_db} (eseguire pw26.backend.genera)")
        # autocommit: le transazioni sono aperte esplicitamente con BEGIN IMMEDIATE (_transazione)
        self.db = sqlite3.connect(percorso_db, check_same_thread=False, isolation_level=None, timeout=15)
        self.db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._adesso = adesso or (lambda: ADESSO_DEFAULT)

    def _ora(self) -> str:
        return self._adesso().isoformat(sep=" ", timespec="seconds")

    @contextmanager
    def _transazione(self) -> Iterator[None]:
        """Transazione atomica con lock di scrittura acquisito subito: controlli e scritture vedono lo stesso stato
        anche con più processi sulla stessa base dati (niente overbooking né doppi storni per richieste concorrenti)."""
        with self._lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                yield
            except BaseException:
                self.db.execute("ROLLBACK")
                raise
            self.db.execute("COMMIT")

    # ---------- lettura ----------

    @_serializzato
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

    @_serializzato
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
        """Biglietto → sezione della nave che lo ospita (priorità più bassa). Il prototipo non registra l'allocazione
        per riga (prenotazioni_dettaglio_ncs non è tra le 30 tabelle): la sezione si ricava ogni volta dalla configurazione."""
        mappa: dict[int, int] = {}
        for r in self.db.execute(
            """SELECT b.id_biglietto, s.id_ncs FROM navi_configurazioni_sezioni s
               JOIN navi_configurazioni_sezioni_biglietti b ON b.id_ncs = s.id_ncs
               WHERE s.id_configurazione = ? AND s.deleted_at IS NULL ORDER BY b.priorita""",
            (id_configurazione,),
        ):
            mappa.setdefault(r["id_biglietto"], r["id_ncs"])
        return mappa

    def _occupazione(self, id_corsa: int, id_configurazione: int) -> dict[int, float]:
        """Posti impegnati per sezione. Come nel gestionale di riferimento contano le righe delle prenotazioni
        confermate (stato 0, non cancellate); le righe di storno hanno quantità negativa e liberano i posti per
        somma algebrica, quindi una prenotazione annullata vale zero e non è contata due volte. Le emissioni
        (movimenti_biglietti) non si sommano alle prenotazioni da cui nascono."""
        sezione = self._sezioni_biglietto(id_configurazione)
        occupato: dict[int, float] = {}
        for r in self.db.execute(
            """SELECT ld.id_biglietto, b.unita_allocata, SUM(d.quantita) quantita FROM prenotazioni_dettaglio d
               JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione AND p.deleted_at IS NULL AND p.stato = ?
               JOIN listini_dettaglio_log l ON l.id_log = d.id_log
               JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
               JOIN biglietti b ON b.id_biglietto = ld.id_biglietto
               WHERE d.id_corsa = ? AND d.deleted_at IS NULL GROUP BY ld.id_biglietto, b.unita_allocata""",
            (STATO_CONFERMATA, id_corsa),
        ):
            ncs = sezione.get(r["id_biglietto"])
            if ncs is not None:
                occupato[ncs] = occupato.get(ncs, 0) + r["unita_allocata"] * r["quantita"]
        return occupato

    def _capacita(self, id_configurazione: int) -> dict[int, int]:
        """Capacità per sezione; 0 in configurazione = sezione non limitata."""
        return {r["id_ncs"]: r["capacita"] or 0 for r in self.db.execute(
            "SELECT id_ncs, capacita FROM navi_configurazioni_sezioni WHERE id_configurazione = ? AND deleted_at IS NULL",
            (id_configurazione,))}

    @_serializzato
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

    def _voce_listino(self, c: sqlite3.Row, codice: str, tariffa: str) -> sqlite3.Row:
        """Voce di listino vendibile: biglietto attivo, nel listino della corsa con la tariffa richiesta, con prezzo,
        e ammesso in una sezione della configurazione della nave (biglietti vendibili = listino ∩ configurazione)."""
        r = self.db.execute(
            """SELECT b.id_biglietto, b.id_tipologia_passeggero, b.unita_allocata, bt.descrizione, l.prezzo, l.id_log
               FROM biglietti b
               JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
               JOIN listini_dettaglio ld ON ld.id_biglietto = b.id_biglietto AND ld.id_listino = ? AND ld.deleted_at IS NULL
               JOIN tariffe t ON t.id_tariffa = ld.id_tariffa AND t.codice = ?
               JOIN listini_dettaglio_log l ON l.id_log = ld.id_log
               WHERE b.codice = ? AND b.flag_attivo = 1 AND l.prezzo > 0 ORDER BY ld.id_dettaglio LIMIT 1""",
            (c["id_listino"], tariffa.upper(), codice.upper()),
        ).fetchone()
        if r is None:
            raise ErroreDominio(f"Biglietto '{codice}' con tariffa '{tariffa}' non vendibile sulla corsa {c['id_corsa']}")
        if r["id_biglietto"] not in self._sezioni_biglietto(c["id_configurazione"]):
            raise ErroreDominio(f"Il biglietto {codice.upper()} non è previsto sulla nave della corsa {c['id_corsa']}")
        return r

    def _preventivo(self, id_corsa: int, righe: list[RigaRichiesta], tariffa: str) -> tuple[Preventivo, list[sqlite3.Row]]:
        if not righe:
            raise ErroreDominio("Indicare almeno un biglietto")
        righe = [self.risolvi_codice(r) for r in righe]
        c = self._corsa(id_corsa)
        out, voci, totale = [], [], Decimal(0)
        for riga in righe:
            v = self._voce_listino(c, riga.codice_biglietto, tariffa)
            importo = euro(v["prezzo"]) * riga.quantita
            totale += importo
            voci.append(v)
            out.append(RigaPreventivo(codice_biglietto=riga.codice_biglietto.upper(), descrizione=v["descrizione"], quantita=riga.quantita,
                                      prezzo_unitario=float(euro(v["prezzo"])), iva_percentuale=self._iva(v["id_tipologia_passeggero"])[1],
                                      importo=float(importo)))
        return Preventivo(id_corsa=id_corsa, tariffa=tariffa.upper(), righe=out, totale=float(euro(totale))), voci

    @_serializzato
    def preventivo(self, id_corsa: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Preventivo:
        return self._preventivo(id_corsa, righe, tariffa)[0]

    def _iva(self, tipologia: int) -> tuple[int, int]:
        """IVA da applicare a una nuova riga. Semplificazione: dipende dalla tipologia di passeggero/veicolo
        (nel gestionale di riferimento è configurata per biglietto e tratta, tabella non inclusa nel prototipo)."""
        id_iva = IVA_PER_TIPOLOGIA.get(tipologia, IVA_DEFAULT)
        return id_iva, self._percentuale_iva(id_iva)

    def _percentuale_iva(self, id_iva: int) -> int:
        perc = self.db.execute("SELECT percentuale FROM ive WHERE id_iva = ?", (id_iva,)).fetchone()
        return perc[0] if perc else 0

    @_serializzato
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

    def _testata(self, numero: str) -> sqlite3.Row:
        p = self.db.execute(
            """SELECT p.*, cl.ragione_sociale, m.numero numero_master FROM prenotazioni p
               LEFT JOIN clienti cl ON cl.id_cliente = p.id_cliente
               LEFT JOIN prenotazioni m ON m.id_prenotazione = p.id_prenotazione_master
               WHERE p.numero = ? AND p.deleted_at IS NULL""",
            (numero.strip().upper(),),
        ).fetchone()
        if p is None:
            raise ErroreDominio(f"Prenotazione {numero} inesistente")
        return p

    def _righe(self, id_prenotazione: int) -> list[sqlite3.Row]:
        return self.db.execute(
            """SELECT d.*, b.codice, bt.descrizione FROM prenotazioni_dettaglio d
               JOIN listini_dettaglio_log l ON l.id_log = d.id_log
               JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
               JOIN biglietti b ON b.id_biglietto = ld.id_biglietto
               JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
               WHERE d.id_prenotazione = ? AND d.deleted_at IS NULL ORDER BY d.id_riga, d.id_dettaglio""",
            (id_prenotazione,),
        ).fetchall()

    def _pagamenti(self, id_prenotazione: int) -> sqlite3.Row:
        return self.db.execute(
            """SELECT SUM(pp.prezzo) pagato, SUM(pp.importo_rimborsato) rimborsato, MAX(m.nome) modalita, MAX(pp.id_modalita) id_modalita
               FROM prenotazioni_pagamenti pp LEFT JOIN pagamenti_modalita m ON m.id_modalita = pp.id_modalita
               WHERE pp.id_prenotazione = ? AND pp.deleted_at IS NULL AND pp.stato = 0""",
            (id_prenotazione,),
        ).fetchone()

    def _storno_di(self, id_prenotazione: int) -> sqlite3.Row | None:
        """Documento di storno (annullamento) collegato alla prenotazione, se esiste."""
        return self.db.execute(
            """SELECT s.* FROM prenotazioni s WHERE s.id_prenotazione_master = ? AND s.deleted_at IS NULL
                 AND EXISTS (SELECT 1 FROM prenotazioni_dettaglio d WHERE d.id_prenotazione = s.id_prenotazione
                             AND d.id_causale = ? AND d.deleted_at IS NULL)
               ORDER BY s.id_prenotazione LIMIT 1""",
            (id_prenotazione, CAUSALE_ANNULLAMENTO),
        ).fetchone()

    @staticmethod
    def _importo(righe: list[sqlite3.Row]) -> Decimal:
        return sum((euro(d["prezzo"]) + euro(d["prezzo_prevendita"])) * int(d["quantita"]) for d in righe) or Decimal(0)

    def _dettaglio(self, numero: str) -> Prenotazione:
        p = self._testata(numero)
        righe_db = self._righe(p["id_prenotazione"])
        righe, corse = [], {}
        for d in righe_db:
            corse.setdefault(d["id_corsa"], self._a_corsa(self._corsa(d["id_corsa"])))
            righe.append(RigaPreventivo(codice_biglietto=d["codice"], descrizione=d["descrizione"], quantita=int(d["quantita"]),
                                        prezzo_unitario=float(euro(d["prezzo"])), iva_percentuale=self._percentuale_iva(d["id_iva"]),
                                        importo=float((euro(d["prezzo"]) + euro(d["prezzo_prevendita"])) * int(d["quantita"]))))
        pag = self._pagamenti(p["id_prenotazione"])
        storno = self._storno_di(p["id_prenotazione"])
        annullamento = None
        if storno is not None:
            pag_s = self._pagamenti(storno["id_prenotazione"])
            annullamento = Storno(numero=storno["numero"], data=storno["created_at"], importo=float(self._importo(self._righe(storno["id_prenotazione"]))),
                                  da_restituire=float(-euro(pag_s["pagato"])), rimborsato=float(euro(pag_s["rimborsato"])))
        if p["id_prenotazione_master"] is not None and any(d["id_causale"] == CAUSALE_ANNULLAMENTO for d in righe_db):
            stato = "storno"
        elif storno is not None:
            stato = "annullata"
        elif p["id_movimento"]:
            stato = "emessa"
        elif p["stato"] == STATO_IN_ATTESA:
            stato = "in attesa di pagamento"
        else:
            stato = "attiva"
        return Prenotazione(numero=p["numero"], stato=stato, creata_il=p["created_at"], cliente=p["ragione_sociale"] or "n.d.",
                            corse=list(corse.values()), righe=righe, totale=float(self._importo(righe_db)), pagato=float(euro(pag["pagato"])),
                            modalita_pagamento=pag["modalita"], annullamento=annullamento, prenotazione_originale=p["numero_master"])

    @_serializzato
    def dettaglio_prenotazione(self, numero: str) -> Prenotazione:
        return self._dettaglio(numero)

    # ---------- scrittura ----------

    def _nuovo_numero(self) -> str:
        ultimo = self.db.execute("SELECT MAX(numero) FROM prenotazioni WHERE numero LIKE 'P26%'").fetchone()[0] or "P260000000"
        return f"P26{int(ultimo[3:]) + 1:07d}"

    def _inserisci_testata(self, numero: str, id_cliente: int, adesso: str, id_master: int | None = None) -> int:
        return self.db.execute(
            """INSERT INTO prenotazioni (data, created_at, updated_at, stato, numero, id_anno, id_cliente, password, id_vettore_andata,
                                         id_prenotazione_master, updated_by, created_by)
               VALUES (?, ?, ?, ?, ?, 2026, ?, ?, 1, ?, 0, 0)""",
            (adesso, adesso, adesso, STATO_CONFERMATA, numero, id_cliente, hashlib.sha256(numero.encode()).hexdigest(), id_master),
        ).lastrowid

    @_serializzato
    def crea_prenotazione(self, id_corsa: int, id_cliente: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Prenotazione:
        with self._transazione():
            c = self._corsa(id_corsa)
            if c["flag_sospeso"] or c["flag_chiuso"]:
                raise ErroreDominio(f"La corsa {id_corsa} non è prenotabile (sospesa o chiusa)")
            partenza = datetime.combine(date.fromisoformat(c["partenza_data"]), time.fromisoformat(c["partenza_ora"] or "00:00"))
            if partenza <= self._adesso() and not c["flag_bypassa"]:
                raise ErroreDominio(f"La corsa {id_corsa} è già partita ({c['partenza_data']} {c['partenza_ora'][:5]})")
            if not self.db.execute("SELECT 1 FROM clienti WHERE id_cliente = ? AND deleted_at IS NULL", (id_cliente,)).fetchone():
                raise ErroreDominio(f"Cliente {id_cliente} inesistente")
            righe = [self.risolvi_codice(r) for r in righe]
            prev, voci = self._preventivo(id_corsa, righe, tariffa)
            sezione = self._sezioni_biglietto(c["id_configurazione"])
            occupato = self._occupazione(id_corsa, c["id_configurazione"])
            capacita = self._capacita(c["id_configurazione"])
            for riga, v in zip(righe, voci):
                ncs = sezione[v["id_biglietto"]]
                occupato[ncs] = occupato.get(ncs, 0) + v["unita_allocata"] * riga.quantita
                if capacita.get(ncs, 0) and occupato[ncs] > capacita[ncs] + 1e-9:
                    raise ErroreDominio(f"Posti insufficienti per {riga.codice_biglietto} sulla corsa {id_corsa}")
            adesso = self._ora()
            numero = self._nuovo_numero()
            id_pren = self._inserisci_testata(numero, id_cliente, adesso)
            for i, (riga, v, rp) in enumerate(zip(righe, voci, prev.righe), 1):
                id_iva, _ = self._iva(v["id_tipologia_passeggero"])
                self.db.execute(
                    """INSERT INTO prenotazioni_dettaglio (id_prenotazione, id_corsa, id_log, quantita, flag_ar, id_riga, id_gruppo, prezzo, id_iva,
                       prezzo_prevendita, id_causale, rimborsato, created_at, updated_at, updated_by) VALUES (?, ?, ?, ?, 'A', ?, ?, ?, ?, 0, ?, 0, ?, ?, 0)""",
                    (id_pren, id_corsa, v["id_log"], riga.quantita, i, i, rp.prezzo_unitario, id_iva, CAUSALE_VENDITA, adesso, adesso),
                )
            return self._dettaglio(numero)

    @_serializzato
    def annulla_prenotazione(self, numero: str) -> Prenotazione:
        """Annullamento contabile, come nel gestionale di riferimento: la prenotazione e le sue righe restano invariate;
        si registra un documento di storno collegato (id_prenotazione_master) con le stesse righe a quantità negativa,
        causale di annullamento e importi/IVA originari (stesso id_log, prezzo e id_iva, non il listino corrente).
        Ogni riga originale punta alla propria riga di storno (id_dettaglio_slave). Se la prenotazione era pagata, lo
        storno porta un pagamento di importo negativo con la stessa modalità: è la somma da restituire, non un rimborso
        eseguito (importo_rimborsato resta 0, il rimborso è un'operazione separata della biglietteria). Tutto in una
        transazione: o si registra lo storno completo o nulla."""
        with self._transazione():
            p = self._testata(numero)
            righe = self._righe(p["id_prenotazione"])
            if any(d["id_causale"] == CAUSALE_ANNULLAMENTO for d in righe):
                raise ErroreDominio(f"{p['numero']} è un documento di storno: non si può annullare")
            storno = self._storno_di(p["id_prenotazione"])
            if storno is not None:
                raise ErroreDominio(f"La prenotazione {p['numero']} è già annullata (storno {storno['numero']})")
            if p["id_movimento"]:
                raise ErroreDominio(f"La prenotazione {p['numero']} ha già i biglietti emessi: l'annullamento va fatto sulla vendita "
                                    "dalla biglietteria (con eventuali penali e rimborso)")
            if p["stato"] != STATO_CONFERMATA:
                raise ErroreDominio(f"La prenotazione {p['numero']} è in attesa di pagamento e non è confermata: non c'è nulla da stornare "
                                    "(se il pagamento non arriva decade); verificare con la biglietteria")
            originali = [d for d in righe if d["id_dettaglio_slave"] is None]
            if not originali:
                raise ErroreDominio(f"La prenotazione {p['numero']} non ha righe da annullare")
            adesso = self._ora()
            numero_storno = self._nuovo_numero()
            id_storno = self._inserisci_testata(numero_storno, p["id_cliente"], adesso, id_master=p["id_prenotazione"])
            for d in originali:
                id_riga_storno = self.db.execute(
                    """INSERT INTO prenotazioni_dettaglio (id_prenotazione, id_corsa, id_log, quantita, flag_ar, id_riga, id_gruppo, prezzo,
                       id_iva, prezzo_prevendita, id_iva_prev, id_targa, id_passeggero, id_causale, rimborsato, created_at, updated_at, updated_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, 0)""",
                    (id_storno, d["id_corsa"], d["id_log"], -int(d["quantita"]), d["flag_ar"], d["id_riga"], d["id_gruppo"], d["prezzo"],
                     d["id_iva"], d["prezzo_prevendita"], d["id_iva_prev"], d["id_targa"], d["id_passeggero"], CAUSALE_ANNULLAMENTO, adesso, adesso),
                ).lastrowid
                agganciata = self.db.execute(
                    "UPDATE prenotazioni_dettaglio SET id_dettaglio_slave = ?, updated_at = ? WHERE id_dettaglio = ? AND id_dettaglio_slave IS NULL",
                    (id_riga_storno, adesso, d["id_dettaglio"]),
                ).rowcount
                if agganciata != 1:
                    raise ErroreDominio(f"La riga {d['id_dettaglio']} è già stata stornata: annullamento non eseguito")
            self._registra_pagamento_storno(p, id_storno, numero_storno, self._importo(originali), adesso)
            self.db.execute("UPDATE prenotazioni SET updated_at = ? WHERE id_prenotazione = ?", (adesso, p["id_prenotazione"]))
            return self._dettaglio(p["numero"])

    def _registra_pagamento_storno(self, p: sqlite3.Row, id_storno: int, numero_storno: str, totale: Decimal, adesso: str) -> None:
        """Pagamento negativo dello storno: la quota pagata da restituire (al più il totale stornato), stessa modalità.
        Nessuna riga se la prenotazione non era pagata: non c'è nulla da restituire."""
        pag = self._pagamenti(p["id_prenotazione"])
        da_restituire = min(euro(pag["pagato"]), totale)
        if da_restituire <= 0:
            return
        self.db.execute(
            """INSERT INTO prenotazioni_pagamenti (id_transazione, id_prenotazione, prezzo, prezzo_prevendita, id_modalita, id_cliente, stato,
               data_transazione, importo_rimborsato, created_at, updated_at, updated_by) VALUES (?, ?, ?, 0, ?, ?, 0, ?, 0, ?, ?, 0)""",
            (f"STORNO-{numero_storno}", id_storno, float(-da_restituire), pag["id_modalita"], p["id_cliente"], adesso, adesso, adesso),
        )
