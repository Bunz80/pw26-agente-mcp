"""Logica di dominio della biglietteria (indipendente da MCP).

Il server MCP (pw26.mcp_server.server) è un sottile adattatore sopra questa classe:
così le regole sono testabili senza modello linguistico né protocollo.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import threading
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import wraps
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, Field

from pw26.backend.genera import ID_BIGLIETTO_PENALE, MINUTI_VALIDITA_LINK, MODALITA_ONLINE, OGGI, PORTI_PASSEGGERI

# Causali di riga (prenotazioni_dettaglio.id_causale), come nel gestionale di riferimento:
# 1 = vendita (segno +), 2 = annullamento (segno -). La tabella delle causali non fa parte delle 30 del prototipo.
CAUSALE_VENDITA = 1
CAUSALE_ANNULLAMENTO = 2
# prenotazioni.stato è lo stato del pagamento della testata: 0 = confermata, 1 = in attesa di pagamento.
# Non esiste uno stato "annullata": l'annullamento è un documento di storno collegato (id_prenotazione_master).
# Una prenotazione in attesa non ha numero e non occupa posti: il numero lo assegna la conferma, dopo il pagamento.
STATO_CONFERMATA = 0
STATO_IN_ATTESA = 1
# prenotazioni_pagamenti.stato: 0 = pagato, 1 = in attesa del gateway, 2 = fallito/scaduto/annullato
PAGAMENTO_RICEVUTO, PAGAMENTO_IN_ATTESA, PAGAMENTO_CHIUSO = 0, 1, 2
URL_PAGAMENTO = "https://pagamenti.esempio.test/paybylink/"  # gateway simulato (dominio riservato ai test)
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
    partenza: str
    arrivo: str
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
    prezzo_unitario: float = Field(description="Prezzo IVA inclusa della versione di listino (id_log)")
    iva_percentuale: int = Field(description="Aliquota della riga: IVA configurata per biglietto e tratta")
    importo: float = Field(description="Importo IVA inclusa (prezzo × quantità)")


class RiepilogoIva(BaseModel):
    aliquota: int
    lordo: float = Field(description="Somma degli importi IVA inclusa con questa aliquota")
    imponibile: float = Field(description="Scorporo: lordo / (1 + aliquota/100), arrotondato al centesimo")
    imposta: float = Field(description="lordo - imponibile")


class Preventivo(BaseModel):
    id_corsa: int
    tariffa: str
    righe: list[RigaPreventivo]
    totale: float = Field(description="Totale IVA inclusa: i prezzi di listino comprendono già l'IVA")
    riepilogo_iva: list[RiepilogoIva]


class BigliettoVendibile(BaseModel):
    codice: str
    descrizione: str
    prezzo: float = Field(description="IVA inclusa")
    iva_percentuale: int


class Cliente(BaseModel):
    id_cliente: int
    nominativo: str
    partita_iva: str | None
    citta: str | None
    email: str | None


class Pagamento(BaseModel):
    stato: str = Field(description="da richiedere | in attesa del cliente | ricevuto | fallito | scaduto | annullato | anomalia | "
                                   "da restituire (documento di storno)")
    importo: float
    modalita: str | None = None
    link: str | None = Field(default=None, description="Link di pagamento da inviare al cliente (solo se in attesa)")
    scadenza: str | None = None
    nota: str | None = None


class Storno(BaseModel):
    numero: str = Field(description="Numero del documento di storno (prenotazione collegata all'originale)")
    data: str
    importo: float = Field(description="Totale stornato, negativo: righe originali con quantità negativa e importi originari")
    penale: float = Field(description="Penale calcolata dal sistema (parametri della tratta, ore mancanti alla partenza)")
    da_restituire: float = Field(description="Quota pagata meno la penale, registrata in negativo sul pagamento dello storno")
    rimborso: str = Field(description="nessuno | da eseguire (biglietteria) | eseguito: l'agente non esegue rimborsi")
    rimborsato: float


class Prenotazione(BaseModel):
    id_prenotazione: int
    numero: str | None = Field(description="Assegnato dal sistema alla conferma, dopo il pagamento; assente finché è in attesa")
    stato: str = Field(description="in attesa di pagamento | pagata, in verifica dalla biglietteria | confermata | emessa | annullata | "
                                   "ritirata (non pagata) | storno (documento di annullamento)")
    creata_il: str
    cliente: str
    corse: list[Corsa]
    righe: list[RigaPreventivo]
    totale: float = Field(description="Totale IVA inclusa delle righe del documento, con gli importi originari")
    riepilogo_iva: list[RiepilogoIva]
    pagato: float
    pagamento: Pagamento
    annullamento: Storno | None = Field(default=None, description="Presente se la prenotazione è stata annullata")
    prenotazione_originale: str | None = Field(default=None, description="Per un documento di storno: la prenotazione annullata")


class LinkPagamento(BaseModel):
    id_prenotazione: int
    importo: float = Field(description="Determinato dal sistema: totale della prenotazione, IVA inclusa")
    link: str
    scadenza: str
    stato_prenotazione: str
    nota: str


class EsitoNotifica(BaseModel):
    """Esito di una notifica del gateway di pagamento (componente esterno: non è un tool dell'agente)."""
    id_prenotazione: int
    numero: str | None
    esito: str
    stato_prenotazione: str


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
            """SELECT c.*, tt.descrizione tratta, pp.nome porto_partenza, pa.nome porto_arrivo, n.descrizione nave,
                      tn.tempo_percorrenza
               FROM corse c
               JOIN tratte_testi tt ON tt.id_tratta = c.id_tratta AND tt.id_lingua = 1
               JOIN tratte t ON t.id_tratta = c.id_tratta
               JOIN porti_testi pp ON pp.id_porto = t.id_porto_partenza AND pp.id_lingua = 1
               JOIN porti_testi pa ON pa.id_porto = t.id_porto_arrivo AND pa.id_lingua = 1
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
                     partenza=r["porto_partenza"].title(), arrivo=r["porto_arrivo"].title(), nave=r["nave"] or "n.d.", durata_minuti=r["tempo_percorrenza"], stato=stato)

    @_serializzato
    def cerca_corse(self, partenza: str, arrivo: str | None, data: str, dalle: str | None = None) -> list[Corsa]:
        """Senza arrivo: tutte le destinazioni dal porto. Oggi, senza orario: solo le corse non ancora partite."""
        try:
            giorno = date.fromisoformat(data)
        except ValueError as e:
            raise ErroreDominio(f"Data '{data}' non valida: usare il formato AAAA-MM-GG") from e
        da = self._porto(partenza)
        a = self._porto(arrivo) if arrivo else None
        if da == a:
            raise ErroreDominio("Porto di partenza e di arrivo coincidono")
        destinazioni = self.db.execute(
            "SELECT DISTINCT id_porto_arrivo FROM tratte WHERE id_porto_partenza = ? AND deleted_at IS NULL", (da,)
        ).fetchall()
        porti = self.porti()
        if a is not None and a not in {r[0] for r in destinazioni}:
            servite = sorted(porti[r[0]] for r in destinazioni if r[0] in porti)
            raise ErroreDominio(f"Nessun collegamento da {porti[da]} a {porti[a]}. Destinazioni da {porti[da]}: "
                                f"{', '.join(servite) or 'nessuna'}")
        if dalle is None and giorno == self._adesso().date():
            dalle = self._adesso().strftime("%H:%M")
        righe = self.db.execute(
            """SELECT c.id_corsa FROM corse c JOIN tratte t ON t.id_tratta = c.id_tratta
               WHERE t.id_porto_partenza = ? AND (? IS NULL OR t.id_porto_arrivo = ?) AND c.partenza_data = ?
                 AND c.partenza_ora >= ? AND c.deleted_at IS NULL ORDER BY c.partenza_ora""",
            (da, a, a, giorno.isoformat(), (dalle or "00:00")[:5]),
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
               JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione AND p.deleted_at IS NULL AND p.stato = ? AND p.numero IS NOT NULL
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
        con l'IVA configurata per la tratta (senza IVA il biglietto non è vendibile, come nel gestionale) e ammesso in
        una sezione della configurazione della nave (biglietti vendibili = listino ∩ configurazione)."""
        r = self.db.execute(
            """SELECT b.id_biglietto, b.id_tipologia_passeggero, b.unita_allocata, bt.descrizione, l.prezzo, l.id_log, bti.id_iva
               FROM biglietti b
               JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
               JOIN listini_dettaglio ld ON ld.id_biglietto = b.id_biglietto AND ld.id_listino = ? AND ld.deleted_at IS NULL
               JOIN tariffe t ON t.id_tariffa = ld.id_tariffa AND t.codice = ?
               JOIN listini_dettaglio_log l ON l.id_log = ld.id_log
               JOIN biglietti_tratte_ive bti ON bti.id_biglietto = b.id_biglietto AND bti.id_tratta = ?
               WHERE b.codice = ? AND b.flag_attivo = 1 AND l.prezzo > 0 ORDER BY ld.id_dettaglio LIMIT 1""",
            (c["id_listino"], tariffa.upper(), c["id_tratta"], codice.upper()),
        ).fetchone()
        if r is None:
            raise ErroreDominio(f"Biglietto '{codice}' con tariffa '{tariffa}' non vendibile sulla corsa {c['id_corsa']}")
        if r["id_biglietto"] not in self._sezioni_biglietto(c["id_configurazione"]):
            raise ErroreDominio(f"Il biglietto {codice.upper()} non è previsto sulla nave della corsa {c['id_corsa']}")
        return r

    @staticmethod
    def _scorporo(voci: Iterable[tuple[Decimal, int]]) -> list[RiepilogoIva]:
        """Riepilogo per aliquota con scorporo dell'IVA dal lordo: i prezzi sono IVA inclusa, l'IVA non si aggiunge."""
        lordi: dict[int, Decimal] = {}
        for lordo, aliquota in voci:
            lordi[aliquota] = lordi.get(aliquota, Decimal(0)) + lordo
        out = []
        for aliquota in sorted(lordi):
            lordo = euro(lordi[aliquota])
            imponibile = euro(lordo / (1 + Decimal(aliquota) / 100))
            out.append(RiepilogoIva(aliquota=aliquota, lordo=float(lordo), imponibile=float(imponibile), imposta=float(lordo - imponibile)))
        return out

    def _preventivo(self, id_corsa: int, righe: list[RigaRichiesta], tariffa: str) -> tuple[Preventivo, list[sqlite3.Row]]:
        if not righe:
            raise ErroreDominio("Indicare almeno un biglietto")
        righe = [self.risolvi_codice(r) for r in righe]
        c = self._corsa(id_corsa)
        out, voci, totale, iva = [], [], Decimal(0), []
        for riga in righe:
            v = self._voce_listino(c, riga.codice_biglietto, tariffa)
            importo = euro(v["prezzo"]) * riga.quantita
            perc = self._percentuale_iva(v["id_iva"])
            totale += importo
            iva.append((importo, perc))
            voci.append(v)
            out.append(RigaPreventivo(codice_biglietto=riga.codice_biglietto.upper(), descrizione=v["descrizione"], quantita=riga.quantita,
                                      prezzo_unitario=float(euro(v["prezzo"])), iva_percentuale=perc, importo=float(importo)))
        return Preventivo(id_corsa=id_corsa, tariffa=tariffa.upper(), righe=out, totale=float(euro(totale)), riepilogo_iva=self._scorporo(iva)), voci

    @_serializzato
    def preventivo(self, id_corsa: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Preventivo:
        return self._preventivo(id_corsa, righe, tariffa)[0]

    @_serializzato
    def biglietti_vendibili(self, id_corsa: int, tariffa: str = "ORD") -> list[BigliettoVendibile]:
        """Biglietti vendibili sulla corsa: listino della corsa ∩ IVA della tratta ∩ configurazione della nave."""
        c = self._corsa(id_corsa)
        ammessi = self._sezioni_biglietto(c["id_configurazione"])
        out, visti = [], set()
        for r in self.db.execute(
            """SELECT b.id_biglietto, b.codice, bt.descrizione, l.prezzo, bti.id_iva FROM biglietti b
               JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
               JOIN listini_dettaglio ld ON ld.id_biglietto = b.id_biglietto AND ld.id_listino = ? AND ld.deleted_at IS NULL
               JOIN tariffe t ON t.id_tariffa = ld.id_tariffa AND t.codice = ?
               JOIN listini_dettaglio_log l ON l.id_log = ld.id_log
               JOIN biglietti_tratte_ive bti ON bti.id_biglietto = b.id_biglietto AND bti.id_tratta = ?
               WHERE b.flag_attivo = 1 AND l.prezzo > 0 ORDER BY b.codice, ld.id_dettaglio""",
            (c["id_listino"], tariffa.upper(), c["id_tratta"]),
        ):
            if r["id_biglietto"] in ammessi and r["id_biglietto"] not in visti:
                visti.add(r["id_biglietto"])
                out.append(BigliettoVendibile(codice=r["codice"], descrizione=r["descrizione"], prezzo=float(euro(r["prezzo"])),
                                              iva_percentuale=self._percentuale_iva(r["id_iva"])))
        return out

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

    # ---------- lettura delle prenotazioni ----------

    def _testata(self, riferimento: str | int, ritirate: bool = False) -> sqlite3.Row:
        """Prenotazione per numero (P26…) o, se ancora senza numero perché in attesa di pagamento, per id."""
        rif = str(riferimento).strip().upper()
        campo, valore = ("p.id_prenotazione", int(rif)) if rif.isdigit() else ("p.numero", rif)
        p = self.db.execute(
            f"""SELECT p.*, cl.ragione_sociale, m.numero numero_master FROM prenotazioni p
               LEFT JOIN clienti cl ON cl.id_cliente = p.id_cliente
               LEFT JOIN prenotazioni m ON m.id_prenotazione = p.id_prenotazione_master
               WHERE {campo} = ? {"" if ritirate else "AND p.deleted_at IS NULL"}""",
            (valore,),
        ).fetchone()
        if p is None:
            raise ErroreDominio(f"Prenotazione {riferimento} inesistente")
        return p

    def _righe(self, id_prenotazione: int, ritirate: bool = False) -> list[sqlite3.Row]:
        return self.db.execute(
            f"""SELECT d.*, b.codice, b.id_biglietto, b.unita_allocata, bt.descrizione FROM prenotazioni_dettaglio d
               JOIN listini_dettaglio_log l ON l.id_log = d.id_log
               JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
               JOIN biglietti b ON b.id_biglietto = ld.id_biglietto
               JOIN biglietti_testi bt ON bt.id_biglietto = b.id_biglietto AND bt.id_lingua = 1
               WHERE d.id_prenotazione = ? {"" if ritirate else "AND d.deleted_at IS NULL"} ORDER BY d.id_riga, d.id_dettaglio""",
            (id_prenotazione,),
        ).fetchall()

    def _pagamenti(self, id_prenotazione: int) -> sqlite3.Row:
        """Pagamenti ricevuti (stato 0): importo, rimborsato, modalità."""
        return self.db.execute(
            """SELECT SUM(pp.prezzo) pagato, SUM(pp.importo_rimborsato) rimborsato, MAX(m.nome) modalita, MAX(pp.id_modalita) id_modalita
               FROM prenotazioni_pagamenti pp LEFT JOIN pagamenti_modalita m ON m.id_modalita = pp.id_modalita
               WHERE pp.id_prenotazione = ? AND pp.deleted_at IS NULL AND pp.stato = 0""",
            (id_prenotazione,),
        ).fetchone()

    def _ultimo_pagamento(self, id_prenotazione: int) -> sqlite3.Row | None:
        return self.db.execute(
            """SELECT * FROM prenotazioni_pagamenti WHERE id_prenotazione = ? AND deleted_at IS NULL
               ORDER BY data_transazione DESC, rowid DESC LIMIT 1""",
            (id_prenotazione,),
        ).fetchone()

    def _link_scaduto(self, pp: sqlite3.Row) -> bool:
        scadenza = json.loads(pp["risposta"] or "{}").get("scadenza")
        return scadenza is None or datetime.fromisoformat(scadenza) <= self._adesso()

    def _vista_pagamento(self, id_prenotazione: int) -> Pagamento:
        """Stato del pagamento ricavato solo dai dati registrati (mai da ciò che dichiara il modello)."""
        ric = self._pagamenti(id_prenotazione)
        pagato = euro(ric["pagato"])
        ultimo = self._ultimo_pagamento(id_prenotazione)
        nota = json.loads(ultimo["risposta"] or "{}").get("nota") if ultimo is not None else None
        if pagato < 0:
            return Pagamento(stato="da restituire", importo=float(pagato), modalita=ric["modalita"], nota=nota)
        if pagato > 0:
            return Pagamento(stato="ricevuto", importo=float(pagato), modalita=ric["modalita"], nota=nota)
        if ultimo is None:
            return Pagamento(stato="da richiedere", importo=0.0, nota="Nessun link di pagamento generato")
        risposta = json.loads(ultimo["risposta"] or "{}")
        if ultimo["stato"] == PAGAMENTO_IN_ATTESA and not self._link_scaduto(ultimo):
            return Pagamento(stato="in attesa del cliente", importo=float(euro(ultimo["prezzo"])), modalita="Pagamento online",
                             link=risposta.get("link"), scadenza=risposta.get("scadenza"))
        esito = "scaduto" if ultimo["stato"] == PAGAMENTO_IN_ATTESA else risposta.get("esito", "fallito")
        return Pagamento(stato=esito, importo=float(euro(ultimo["prezzo"])), modalita="Pagamento online", nota=risposta.get("nota"))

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
    def _lordo(d: sqlite3.Row) -> Decimal:
        return (euro(d["prezzo"]) + euro(d["prezzo_prevendita"])) * int(d["quantita"])

    def _importo(self, righe: Iterable[sqlite3.Row]) -> Decimal:
        return sum((self._lordo(d) for d in righe), Decimal(0))

    def _vista_storno(self, storno: sqlite3.Row) -> Storno:
        righe = self._righe(storno["id_prenotazione"])
        pag = self._pagamenti(storno["id_prenotazione"])
        da_restituire = -euro(pag["pagato"])
        rimborsato = euro(pag["rimborsato"])
        rimborso = "nessuno" if da_restituire == 0 else "eseguito" if rimborsato >= da_restituire else "da eseguire (biglietteria)"
        return Storno(numero=storno["numero"], data=storno["created_at"],
                      importo=float(self._importo(d for d in righe if d["id_causale"] == CAUSALE_ANNULLAMENTO)),
                      penale=float(self._importo(d for d in righe if d["id_biglietto"] == ID_BIGLIETTO_PENALE)),
                      da_restituire=float(da_restituire), rimborso=rimborso, rimborsato=float(rimborsato))

    def _dettaglio(self, riferimento: str | int) -> Prenotazione:
        p = self._testata(riferimento, ritirate=True)
        righe_db = self._righe(p["id_prenotazione"], ritirate=p["deleted_at"] is not None)
        righe, corse = [], {}
        for d in righe_db:
            corse.setdefault(d["id_corsa"], self._a_corsa(self._corsa(d["id_corsa"])))
            righe.append(RigaPreventivo(codice_biglietto=d["codice"], descrizione=d["descrizione"], quantita=int(d["quantita"]),
                                        prezzo_unitario=float(euro(d["prezzo"])), iva_percentuale=self._percentuale_iva(d["id_iva"]),
                                        importo=float(self._lordo(d))))
        pagamento = self._vista_pagamento(p["id_prenotazione"])
        storno = self._storno_di(p["id_prenotazione"])
        if p["deleted_at"] is not None:
            stato = "ritirata (non pagata)"
        elif p["id_prenotazione_master"] is not None and any(d["id_causale"] == CAUSALE_ANNULLAMENTO for d in righe_db):
            stato = "storno (documento di annullamento)"
        elif storno is not None:
            stato = "annullata"
        elif p["id_movimento"]:
            stato = "emessa"
        elif p["stato"] == STATO_CONFERMATA and p["numero"]:
            stato = "confermata"
        elif pagamento.stato == "ricevuto":
            stato = "pagata, in verifica dalla biglietteria"
        else:
            stato = "in attesa di pagamento"
        return Prenotazione(id_prenotazione=p["id_prenotazione"], numero=p["numero"], stato=stato, creata_il=p["created_at"],
                            cliente=p["ragione_sociale"] or "n.d.", corse=list(corse.values()), righe=righe,
                            totale=float(self._importo(righe_db)),
                            riepilogo_iva=self._scorporo((self._lordo(d), self._percentuale_iva(d["id_iva"])) for d in righe_db),
                            pagato=float(euro(self._pagamenti(p["id_prenotazione"])["pagato"])), pagamento=pagamento,
                            annullamento=self._vista_storno(storno) if storno is not None else None, prenotazione_originale=p["numero_master"])

    @_serializzato
    def dettaglio_prenotazione(self, numero: str) -> Prenotazione:
        return self._dettaglio(numero)

    # ---------- scrittura ----------

    def _nuovo_numero(self) -> str:
        ultimo = self.db.execute("SELECT MAX(numero) FROM prenotazioni WHERE numero LIKE 'P26%'").fetchone()[0] or "P260000000"
        return f"P26{int(ultimo[3:]) + 1:07d}"

    def _inserisci_testata(self, numero: str | None, stato: int, id_cliente: int, adesso: str, id_master: int | None = None) -> int:
        return self.db.execute(
            """INSERT INTO prenotazioni (data, created_at, updated_at, stato, numero, id_anno, id_cliente, password, id_vettore_andata,
                                         id_prenotazione_master, updated_by, created_by)
               VALUES (?, ?, ?, ?, ?, 2026, ?, ?, 1, ?, 0, 0)""",
            (adesso, adesso, adesso, stato, numero, id_cliente, hashlib.sha256(secrets.token_bytes(16)).hexdigest(), id_master),
        ).lastrowid

    def _verifica_capienza(self, c: sqlite3.Row, richieste: list[tuple[int, float, str]]) -> None:
        """richieste: (id_biglietto, unità da occupare, codice). Contano solo le prenotazioni confermate."""
        sezione = self._sezioni_biglietto(c["id_configurazione"])
        occupato = self._occupazione(c["id_corsa"], c["id_configurazione"])
        capacita = self._capacita(c["id_configurazione"])
        for id_biglietto, unita, codice in richieste:
            ncs = sezione.get(id_biglietto)
            if ncs is None:
                continue
            occupato[ncs] = occupato.get(ncs, 0) + unita
            if capacita.get(ncs, 0) and occupato[ncs] > capacita[ncs] + 1e-9:
                raise ErroreDominio(f"Posti insufficienti per {codice} sulla corsa {c['id_corsa']}")

    @_serializzato
    def crea_prenotazione(self, id_corsa: int, id_cliente: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Prenotazione:
        """Registra la prenotazione IN ATTESA DI PAGAMENTO (stato 1, senza numero), come il gestionale: non è confermata
        e non occupa posti finché il cliente non paga; la conferma la esegue il sistema alla notifica del pagamento."""
        with self._transazione():
            c = self._corsa(id_corsa)
            if c["flag_sospeso"] or c["flag_chiuso"]:
                raise ErroreDominio(f"La corsa {id_corsa} non è prenotabile (sospesa o chiusa)")
            if self._partenza(c) <= self._adesso() and not c["flag_bypassa"]:
                raise ErroreDominio(f"La corsa {id_corsa} è già partita ({c['partenza_data']} {c['partenza_ora'][:5]})")
            if not self.db.execute("SELECT 1 FROM clienti WHERE id_cliente = ? AND deleted_at IS NULL", (id_cliente,)).fetchone():
                raise ErroreDominio(f"Cliente {id_cliente} inesistente")
            righe = [self.risolvi_codice(r) for r in righe]
            prev, voci = self._preventivo(id_corsa, righe, tariffa)
            self._verifica_capienza(c, [(v["id_biglietto"], v["unita_allocata"] * r.quantita, r.codice_biglietto) for r, v in zip(righe, voci)])
            adesso = self._ora()
            id_pren = self._inserisci_testata(None, STATO_IN_ATTESA, id_cliente, adesso)
            for i, (riga, v, rp) in enumerate(zip(righe, voci, prev.righe), 1):
                self.db.execute(
                    """INSERT INTO prenotazioni_dettaglio (id_prenotazione, id_corsa, id_log, quantita, flag_ar, id_riga, id_gruppo, prezzo, id_iva,
                       prezzo_prevendita, id_causale, rimborsato, created_at, updated_at, updated_by) VALUES (?, ?, ?, ?, 'A', ?, ?, ?, ?, 0, ?, 0, ?, ?, 0)""",
                    (id_pren, id_corsa, v["id_log"], riga.quantita, i, i, rp.prezzo_unitario, v["id_iva"], CAUSALE_VENDITA, adesso, adesso),
                )
            return self._dettaglio(id_pren)

    @staticmethod
    def _partenza(c: sqlite3.Row) -> datetime:
        partenza = datetime.combine(date.fromisoformat(c["partenza_data"]), time.fromisoformat(c["partenza_ora"] or "00:00"))
        return partenza + timedelta(minutes=c["time_ritardo"] or 0)

    @_serializzato
    def genera_link_pagamento(self, id_prenotazione: int) -> LinkPagamento:
        """Link di pagamento (PayByLink, gateway simulato) per una prenotazione in attesa. L'importo è il totale calcolato
        dal sistema; se esiste già un link valido si restituisce quello (nessun pagamento duplicato)."""
        with self._transazione():
            p = self._testata(id_prenotazione, ritirate=True)
            if p["deleted_at"] is not None:
                raise ErroreDominio(f"La prenotazione {id_prenotazione} è stata ritirata: non si può pagare")
            if p["stato"] == STATO_CONFERMATA:
                raise ErroreDominio(f"La prenotazione {p['numero'] or id_prenotazione} è già confermata: non c'è nulla da pagare")
            ultimo = self._ultimo_pagamento(p["id_prenotazione"])
            if ultimo is not None and ultimo["stato"] == PAGAMENTO_RICEVUTO:
                raise ErroreDominio(f"Il pagamento della prenotazione {id_prenotazione} risulta già ricevuto: è in verifica dalla biglietteria")
            if ultimo is not None and ultimo["stato"] == PAGAMENTO_IN_ATTESA and not self._link_scaduto(ultimo):
                r = json.loads(ultimo["risposta"])
                return LinkPagamento(id_prenotazione=p["id_prenotazione"], importo=float(euro(ultimo["prezzo"])), link=r["link"],
                                     scadenza=r["scadenza"], stato_prenotazione="in attesa di pagamento",
                                     nota="Link già generato e ancora valido: è lo stesso da inviare al cliente.")
            totale = self._importo(self._righe(p["id_prenotazione"]))
            if totale <= 0:
                raise ErroreDominio(f"La prenotazione {id_prenotazione} non ha importi da pagare")
            adesso = self._ora()
            if ultimo is not None and ultimo["stato"] == PAGAMENTO_IN_ATTESA:  # link precedente scaduto
                self._chiudi_pagamento(ultimo, "scaduto", adesso)
            codice = secrets.token_urlsafe(12)
            scadenza = (self._adesso() + timedelta(minutes=MINUTI_VALIDITA_LINK)).isoformat(sep=" ", timespec="seconds")
            link = URL_PAGAMENTO + codice
            n = self.db.execute("SELECT COUNT(*) FROM prenotazioni_pagamenti WHERE id_prenotazione = ?", (p["id_prenotazione"],)).fetchone()[0]
            self.db.execute(
                """INSERT INTO prenotazioni_pagamenti (id_transazione, id_prenotazione, prezzo, prezzo_prevendita, id_modalita, id_cliente, stato,
                   data_transazione, paymentId, shopId, risposta, importo_rimborsato, created_at, updated_at, updated_by)
                   VALUES (?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, 0)""",
                (f"PBL-{p['id_prenotazione']}-{n + 1}", p["id_prenotazione"], float(totale), MODALITA_ONLINE, p["id_cliente"], PAGAMENTO_IN_ATTESA,
                 adesso, codice, f"P{p['id_prenotazione']}", json.dumps({"esito": "in attesa", "link": link, "scadenza": scadenza}), adesso, adesso),
            )
            return LinkPagamento(id_prenotazione=p["id_prenotazione"], importo=float(totale), link=link, scadenza=scadenza,
                                 stato_prenotazione="in attesa di pagamento",
                                 nota="Inviare il link al cliente. La prenotazione sarà confermata dal sistema solo dopo il pagamento.")

    def _chiudi_pagamento(self, pp: sqlite3.Row, esito: str, adesso: str, nota: str | None = None, stato: int = PAGAMENTO_CHIUSO) -> None:
        risposta = {**json.loads(pp["risposta"] or "{}"), "esito": esito, **({"nota": nota} if nota else {})}
        self.db.execute("UPDATE prenotazioni_pagamenti SET stato = ?, risposta = ?, updated_at = ? WHERE id_transazione = ?",
                        (stato, json.dumps(risposta), adesso, pp["id_transazione"]))

    def notifica_pagamento(self, codice: str, riuscito: bool, importo: float | str | Decimal, id_banca: str = "") -> EsitoNotifica:
        """Notifica server-to-server del gateway di pagamento (simulato in pw26.backend.pagamenti). NON è un tool MCP:
        né il modello né l'operatore possono dichiarare pagata una prenotazione. Idempotente sulle notifiche ripetute."""
        with self._lock, self._transazione():
            pp = self.db.execute("SELECT * FROM prenotazioni_pagamenti WHERE paymentId = ? AND deleted_at IS NULL", (codice,)).fetchone()
            if pp is None:
                raise ErroreDominio("Transazione di pagamento sconosciuta")
            p = self._testata(pp["id_prenotazione"], ritirate=True)
            adesso = self._ora()

            def esito(testo: str) -> EsitoNotifica:
                return EsitoNotifica(id_prenotazione=p["id_prenotazione"], numero=self._testata(p["id_prenotazione"], ritirate=True)["numero"],
                                     esito=testo, stato_prenotazione=self._dettaglio(p["id_prenotazione"]).stato)

            if pp["stato"] == PAGAMENTO_RICEVUTO:
                return esito("notifica duplicata: pagamento già registrato, nessuna modifica")
            if not riuscito:
                if pp["stato"] == PAGAMENTO_IN_ATTESA:
                    self._chiudi_pagamento(pp, "fallito", adesso)
                return esito("pagamento non riuscito: la prenotazione resta in attesa")
            if euro(importo) != euro(pp["prezzo"]):
                self._chiudi_pagamento(pp, "anomalia", adesso, f"importo notificato {euro(importo)} diverso da {euro(pp['prezzo'])}: verifica della biglietteria")
                return esito("importo non corrispondente: prenotazione non confermata")
            self.db.execute("UPDATE prenotazioni_pagamenti SET stato = ?, bankId = ?, data_transazione = ?, updated_at = ? WHERE id_transazione = ?",
                            (PAGAMENTO_RICEVUTO, id_banca or None, adesso, adesso, pp["id_transazione"]))
            pp = self.db.execute("SELECT * FROM prenotazioni_pagamenti WHERE id_transazione = ?", (pp["id_transazione"],)).fetchone()
            if p["deleted_at"] is not None:
                self._chiudi_pagamento(pp, "ricevuto", adesso, "pagamento arrivato su prenotazione ritirata: da rimborsare", PAGAMENTO_RICEVUTO)
                return esito("pagamento ricevuto su prenotazione ritirata: da rimborsare")
            if p["stato"] == STATO_CONFERMATA:
                self._chiudi_pagamento(pp, "ricevuto", adesso, "secondo pagamento su prenotazione già confermata: da rimborsare", PAGAMENTO_RICEVUTO)
                return esito("pagamento duplicato: da rimborsare")
            righe = self._righe(p["id_prenotazione"])
            try:
                for id_corsa in sorted({d["id_corsa"] for d in righe}):
                    self._verifica_capienza(self._corsa(id_corsa), [(d["id_biglietto"], d["unita_allocata"] * int(d["quantita"]), d["codice"])
                                                                    for d in righe if d["id_corsa"] == id_corsa])
            except ErroreDominio as e:
                self._chiudi_pagamento(pp, "ricevuto", adesso, f"{e}: conferma non possibile, intervento della biglietteria", PAGAMENTO_RICEVUTO)
                return esito("pagamento ricevuto ma posti esauriti: prenotazione non confermata")
            self._chiudi_pagamento(pp, "ricevuto", adesso, stato=PAGAMENTO_RICEVUTO)
            self.db.execute("UPDATE prenotazioni SET stato = ?, numero = ?, updated_at = ? WHERE id_prenotazione = ?",
                            (STATO_CONFERMATA, self._nuovo_numero(), adesso, p["id_prenotazione"]))
            return esito("pagamento ricevuto: prenotazione confermata")

    def scadi_pagamenti(self) -> int:
        """Chiude i link online non pagati entro la validità (come il job periodico del gestionale). La prenotazione resta
        in attesa: si può generare un nuovo link oppure ritirarla."""
        with self._lock, self._transazione():
            adesso = self._ora()
            scaduti = [pp for pp in self.db.execute("SELECT * FROM prenotazioni_pagamenti WHERE stato = ? AND id_modalita = ? AND deleted_at IS NULL",
                                                    (PAGAMENTO_IN_ATTESA, MODALITA_ONLINE)).fetchall() if self._link_scaduto(pp)]
            for pp in scaduti:
                self._chiudi_pagamento(pp, "scaduto", adesso)
            return len(scaduti)

    def _percentuale_penale(self, c: sqlite3.Row) -> Decimal:
        """Penale di annullamento calcolata dal sistema: percentuale della tratta per la fascia di ore mancanti alla
        partenza (la più alta con a·60 ≤ minuti); a corsa partita vale la fascia minima; nessuna penale su corsa sospesa."""
        if c["flag_sospeso"]:
            return Decimal(0)
        minuti = int((self._partenza(c) - self._adesso()).total_seconds() // 60)
        r = self.db.execute("SELECT percentuale FROM tratte_parametri_annullamento WHERE id_tratta = ? AND a * 60 <= ? ORDER BY a DESC LIMIT 1",
                            (c["id_tratta"], minuti)).fetchone()
        if r is None and minuti < 0:
            r = self.db.execute("SELECT percentuale FROM tratte_parametri_annullamento WHERE id_tratta = ? ORDER BY a LIMIT 1",
                                (c["id_tratta"],)).fetchone()
        return Decimal(str(r[0])) if r else Decimal(0)

    def _voce_penale(self, id_tratta: int) -> tuple[int, int | None]:
        """id_log della penale (listino di sistema) e IVA configurata per la tratta."""
        r = self.db.execute("SELECT id_log FROM listini_dettaglio WHERE id_biglietto = ? AND deleted_at IS NULL ORDER BY id_dettaglio LIMIT 1",
                            (ID_BIGLIETTO_PENALE,)).fetchone()
        if r is None:
            raise ErroreDominio("Biglietto penale non configurato nel listino di sistema: annullamento non eseguito")
        iva = self.db.execute("SELECT id_iva FROM biglietti_tratte_ive WHERE id_biglietto = ? AND id_tratta = ?",
                              (ID_BIGLIETTO_PENALE, id_tratta)).fetchone()
        return r[0], iva[0] if iva else None

    @_serializzato
    def annulla_prenotazione(self, numero: str) -> Prenotazione:
        """Prenotazione in attesa di pagamento: nessun effetto contabile, viene ritirata (come nel gestionale) e il link
        di pagamento non è più valido. Prenotazione confermata: annullamento contabile. La prenotazione e le sue righe
        restano invariate; si registra un documento di storno collegato (id_prenotazione_master) con le stesse righe a
        quantità negativa, causale di annullamento e importi/IVA originari (stesso id_log, prezzo e id_iva), più le righe
        di penale calcolate dal sistema. Ogni riga originale punta alla propria riga di storno (id_dettaglio_slave). Se
        era pagata, lo storno porta un pagamento negativo pari al pagato meno la penale: è la somma da restituire, non un
        rimborso eseguito. Tutto in una transazione: o si registra lo storno completo o nulla."""
        with self._transazione():
            p = self._testata(numero, ritirate=True)
            if p["deleted_at"] is not None:
                raise ErroreDominio(f"La prenotazione {numero} è già stata ritirata")
            righe = self._righe(p["id_prenotazione"])
            if any(d["id_causale"] == CAUSALE_ANNULLAMENTO for d in righe):
                raise ErroreDominio(f"{p['numero']} è un documento di storno: non si può annullare")
            storno = self._storno_di(p["id_prenotazione"])
            if storno is not None:
                raise ErroreDominio(f"La prenotazione {p['numero']} è già annullata (storno {storno['numero']})")
            if p["id_movimento"]:
                raise ErroreDominio(f"La prenotazione {p['numero']} ha già i biglietti emessi: l'annullamento va fatto sulla vendita "
                                    "dalla biglietteria (con eventuali penali e rimborso)")
            adesso = self._ora()
            if p["stato"] != STATO_CONFERMATA:
                return self._ritira(p, adesso)
            originali = [d for d in righe if d["id_dettaglio_slave"] is None]
            if not originali:
                raise ErroreDominio(f"La prenotazione {p['numero']} non ha righe da annullare")
            numero_storno = self._nuovo_numero()
            id_storno = self._inserisci_testata(numero_storno, STATO_CONFERMATA, p["id_cliente"], adesso, id_master=p["id_prenotazione"])
            penali = Decimal(0)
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
                penali += self._registra_penale(d, adesso, id_storno)
            self._registra_pagamento_storno(p, id_storno, numero_storno, self._importo(originali), penali, adesso)
            self.db.execute("UPDATE prenotazioni SET updated_at = ? WHERE id_prenotazione = ?", (adesso, p["id_prenotazione"]))
            return self._dettaglio(p["numero"])

    def _ritira(self, p: sqlite3.Row, adesso: str) -> Prenotazione:
        ultimo = self._ultimo_pagamento(p["id_prenotazione"])
        if ultimo is not None and ultimo["stato"] == PAGAMENTO_RICEVUTO:
            raise ErroreDominio(f"Il pagamento della prenotazione {p['id_prenotazione']} risulta già ricevuto: la prenotazione è in "
                                "verifica dalla biglietteria, che deciderà conferma o rimborso")
        if ultimo is not None and ultimo["stato"] == PAGAMENTO_IN_ATTESA:
            self._chiudi_pagamento(ultimo, "annullato", adesso, "prenotazione ritirata prima del pagamento")
        self.db.execute("UPDATE prenotazioni SET deleted_at = ?, updated_at = ? WHERE id_prenotazione = ?", (adesso, adesso, p["id_prenotazione"]))
        self.db.execute("UPDATE prenotazioni_dettaglio SET deleted_at = ?, updated_at = ? WHERE id_prenotazione = ? AND deleted_at IS NULL",
                        (adesso, adesso, p["id_prenotazione"]))
        return self._dettaglio(p["id_prenotazione"])

    def _registra_penale(self, d: sqlite3.Row, adesso: str, id_storno: int) -> Decimal:
        """Riga di penale nel documento di storno: prezzo = prezzo della riga × percentuale (al centesimo), stessa
        quantità, collegata al gruppo della riga annullata (id_riga_master). Nessuna riga se la penale è zero."""
        c = self._corsa(d["id_corsa"])
        perc = self._percentuale_penale(c)
        prezzo = euro(euro(d["prezzo"]) * perc / 100)
        if prezzo <= 0:
            return Decimal(0)
        id_log, id_iva = self._voce_penale(c["id_tratta"])
        self.db.execute(
            """INSERT INTO prenotazioni_dettaglio (id_prenotazione, id_corsa, id_log, quantita, flag_ar, id_riga, id_gruppo, id_riga_master, prezzo,
               id_iva, prezzo_prevendita, id_causale, rimborsato, created_at, updated_at, updated_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 0, ?, ?, 0)""",
            (id_storno, d["id_corsa"], id_log, abs(int(d["quantita"])), d["flag_ar"], d["id_riga"], d["id_gruppo"], d["id_gruppo"], float(prezzo),
             id_iva if id_iva is not None else d["id_iva"], CAUSALE_VENDITA, adesso, adesso),
        )
        return prezzo * abs(int(d["quantita"]))

    def _registra_pagamento_storno(self, p: sqlite3.Row, id_storno: int, numero_storno: str, totale: Decimal, penali: Decimal, adesso: str) -> None:
        """Pagamento negativo dello storno: la quota pagata (al più il totale stornato) meno la penale, stessa modalità.
        Nessuna riga se non c'è nulla da restituire."""
        pag = self._pagamenti(p["id_prenotazione"])
        da_restituire = min(euro(pag["pagato"]), totale) - penali
        if da_restituire <= 0:
            return
        self.db.execute(
            """INSERT INTO prenotazioni_pagamenti (id_transazione, id_prenotazione, prezzo, prezzo_prevendita, id_modalita, id_cliente, stato,
               data_transazione, importo_rimborsato, created_at, updated_at, updated_by) VALUES (?, ?, ?, 0, ?, ?, 0, ?, 0, ?, ?, 0)""",
            (f"STORNO-{numero_storno}", id_storno, float(-da_restituire), pag["id_modalita"], p["id_cliente"], adesso, adesso, adesso),
        )
