"""Costruisce la base dati SQLite di "Golfo Linee Marittime".

Struttura derivata dal nucleo di un gestionale di biglietteria reale (vedi schema.sql).
- Dati di riferimento (porti, navi, tratte, orari 2026, configurazioni, listini):
  caricati da data/riferimento/*.csv.
- Dati transazionali (clienti, targhe, prenotazioni, biglietti, pagamenti):
  generati da zero con Faker, calibrati solo su statistiche aggregate
  (data/calibrazione.json). Nessuna riga reale.
- IVA per biglietto e tratta (biglietti_tratte_ive) e parametri delle penali di annullamento
  (tratte_parametri_annullamento): valori sintetici, non quelli del gestionale reale.
- Prenotazioni in attesa di pagamento (stato 1): senza numero, come nel gestionale. Le più vecchie hanno il link
  di pagamento scaduto e quasi tutte sono state ritirate; alcune recenti hanno un link ancora valido.
- Annullamenti: un campione dimostrativo (non calibrato) di prenotazioni confermate e non emesse viene
  annullato con la stessa funzione del gestionale (Biglietteria.annulla_prenotazione), quindi con storno
  contabile, penale e pagamento negativo coerenti con le regole del dominio.

Uso:  uv run python -m pw26.backend.genera --db data/golfo.db --prenotazioni 6000
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sqlite3
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

from faker import Faker

RADICE = Path(__file__).resolve().parents[3]
DIR_RIF = RADICE / "data" / "riferimento"
SCHEMA = Path(__file__).with_name("schema.sql")
CALIBRAZIONE = RADICE / "data" / "calibrazione.json"
OGGI = date(2026, 11, 27)
ADESSO = "2026-01-01 00:00:00"

IVA_PER_TIPOLOGIA = {1: 32, 2: 35, 26: 35, 11: 38, 14: 38, 34: 38, 37: 35}
IVA_DEFAULT = 8
TIPOLOGIE_VEICOLO = {2, 11, 14, 26, 33, 34, 37}
QUOTA_ANNULLATE = 0.05  # campione dimostrativo, non derivato dai dati di riferimento
MODALITA_ONLINE = 6
ID_BIGLIETTO_PENALE = 246  # "PENALE ANNULLAMENTO" (dati di riferimento)
IVA_PENALE = 74  # non soggetta: l'aliquota prevalente delle penali nel gestionale di riferimento
ID_LISTINO_SISTEMA = 9000  # listino dei biglietti di sistema (penale), sintetico
PENALI_SINTETICHE = ((0, 50.0), (2, 30.0), (24, 20.0), (72, 10.0))  # (ore minime alla partenza, % penale): valori dimostrativi
MINUTI_VALIDITA_LINK = 60  # validità di un link di pagamento (valore predefinito del gestionale di riferimento)
QUOTA_ATTESA_RECENTI = 0.15  # quota delle prenotazioni in attesa con link ancora valido (dimostrativa)
QUOTA_RITIRATE = 0.98  # prenotazioni con pagamento scaduto poi ritirate (nel riferimento sono la quasi totalità)
ADESSO_DATI = datetime.combine(OGGI, time(12, 0))
PORTI_PASSEGGERI = {1, 2, 41, 44, 47}  # Napoli, Casamicciola, Ischia, Pozzuoli, Procida (escluse linee merci speciali)


def leggi_csv(nome: str) -> list[dict[str, str]]:
    with open(DIR_RIF / f"{nome}.csv", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def valore(v: str) -> object:
    if v in ("", "NULL", "None"):
        return None
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


class Generatore:
    def __init__(self, db: sqlite3.Connection, seme: int) -> None:
        self.db = db
        self.rnd = random.Random(seme)
        self.fake = Faker("it_IT")
        Faker.seed(seme)
        self.cal = json.loads(CALIBRAZIONE.read_text(encoding="utf-8"))
        self.colonne: dict[str, list[str]] = {}

    def inserisci(self, tabella: str, riga: dict[str, object]) -> int:
        if tabella not in self.colonne:
            self.colonne[tabella] = [r[1] for r in self.db.execute(f"PRAGMA table_info({tabella})")]
        dati = {k: v for k, v in riga.items() if k in self.colonne[tabella]}
        dati.setdefault("created_at", ADESSO) if "created_at" in self.colonne[tabella] else None
        dati.setdefault("updated_at", ADESSO) if "updated_at" in self.colonne[tabella] else None
        sql = f"INSERT INTO {tabella} ({', '.join(dati)}) VALUES ({', '.join('?' * len(dati))})"
        return self.db.execute(sql, list(dati.values())).lastrowid

    def carica_riferimento(self) -> None:
        semplici = [
            "navi", "navi_configurazioni", "navi_sezioni", "navi_configurazioni_sezioni",
            "navi_configurazioni_sezioni_biglietti", "tratte_navi", "stagioni", "tariffe",
            "biglietti", "biglietti_testi", "listini_codici", "listini_dettaglio", "ive", "pagamenti_modalita", "corse",
        ]
        for nome in semplici:
            for r in leggi_csv(nome):
                self.inserisci(nome, {k: valore(v) for k, v in r.items()})
        for r in leggi_csv("porti"):
            self.inserisci("porti", {"id_porto": int(r["id_porto"]), "codice": r["codice"]})
            self.inserisci("porti_testi", {"id_porto": int(r["id_porto"]), "id_lingua": 1, "nome": r["nome"]})
        for r in leggi_csv("tratte"):
            riga = {k: valore(v) for k, v in r.items() if k != "descrizione"}
            self.inserisci("tratte", riga)
            self.inserisci("tratte_testi", {"id_tratta": riga["id_tratta"], "id_lingua": 1, "descrizione": r["descrizione"]})
        for r in leggi_csv("passeggeri_tipologie"):
            idt = int(r["id_tipologia_passeggero"])
            self.inserisci("passeggeri_tipologie", {"id_tipologia_passeggero": idt, "id_macro_tipologia_passeggero": valore(r["id_macro_tipologia_passeggero"])})
            self.inserisci("passeggeri_tipologie_testi", {"id_tipologia_passeggero": idt, "id_lingua": 1, "nome": r["nome"], "um": r["um"]})

    def genera_configurazione_contabile(self) -> None:
        """IVA per biglietto e tratta, listino di sistema della penale e parametri delle penali (tutti sintetici)."""
        tratte = [r[0] for r in self.db.execute("SELECT id_tratta FROM tratte ORDER BY id_tratta")]
        for id_big, tipo in self.db.execute("SELECT id_biglietto, id_tipologia_passeggero FROM biglietti ORDER BY id_biglietto").fetchall():
            id_iva = IVA_PENALE if id_big == ID_BIGLIETTO_PENALE else IVA_PER_TIPOLOGIA.get(tipo, IVA_DEFAULT)
            for t in tratte:
                self.inserisci("biglietti_tratte_ive", {"id_biglietto": id_big, "id_tratta": t, "id_iva": id_iva})
        for t in tratte:
            for a, perc in PENALI_SINTETICHE:
                self.inserisci("tratte_parametri_annullamento", {"id_tratta": t, "a": a, "percentuale": perc})
        self.inserisci("listini_codici", {"id_listino": ID_LISTINO_SISTEMA, "id_stagione": 7, "codice": "SYSTEM", "listino_agenzia": 0})
        id_tariffa = self.db.execute("SELECT id_tariffa FROM tariffe WHERE codice = 'ORD'").fetchone()[0]
        id_dett = self.inserisci("listini_dettaglio", {"id_listino": ID_LISTINO_SISTEMA, "id_biglietto": ID_BIGLIETTO_PENALE, "id_tariffa": id_tariffa})
        id_log = self.inserisci("listini_dettaglio_log", {"id_dettaglio": id_dett, "prezzo": 0, "prezzo_ar": 0, "prezzo_prevendita": 0})
        self.db.execute("UPDATE listini_dettaglio SET id_log = ? WHERE id_dettaglio = ?", (id_log, id_dett))

    def genera_prezzi(self) -> None:
        prezzi = self.cal["prezzi"]
        tipologia = dict(self.db.execute("SELECT id_biglietto, id_tipologia_passeggero FROM biglietti"))
        medie: dict[int, list[float]] = defaultdict(list)
        for chiave, (p, _, _) in prezzi.items():
            b = int(chiave.split("|")[0])
            if p > 0 and b in tipologia:
                medie[tipologia[b]].append(p)
        for id_dett, id_big, id_tar in self.db.execute("SELECT id_dettaglio, id_biglietto, id_tariffa FROM listini_dettaglio").fetchall():
            p, par, prev = prezzi.get(f"{id_big}|{id_tar}", [0.0, 0.0, 0.0])
            if p <= 0:
                base = medie.get(tipologia.get(id_big), [10.0])
                p = round(self.rnd.choice(base) * 2) / 2
                par, prev = round(p * 1.9 * 2) / 2, 1.0
            id_log = self.inserisci("listini_dettaglio_log", {"id_dettaglio": id_dett, "prezzo": p, "prezzo_ar": par, "prezzo_prevendita": prev})
            self.db.execute("UPDATE listini_dettaglio SET id_log = ? WHERE id_dettaglio = ?", (id_log, id_dett))

    def genera_clienti(self, quanti: int) -> list[int]:
        ids = []
        for i in range(quanti):
            azienda = self.rnd.random() < self.cal["quota_clienti_azienda"]
            nome, cognome = self.fake.first_name(), self.fake.last_name()
            ragione = self.fake.company() if azienda else f"{cognome} {nome}"
            slug = "".join(c for c in ragione.lower() if c.isalnum())[:20] or f"cliente{i}"
            ids.append(self.inserisci("clienti", {
                "ragione_sociale": ragione,
                "partita_iva": self.fake.company_vat()[2:] if azienda else "",
                "nome": "" if azienda else nome,
                "cognome": "" if azienda else cognome,
                "email": f"{slug}{i}@esempio.test",
                "codice_fiscale": "" if azienda else self.fake.ssn(),
                "indirizzo": self.fake.street_address(),
                "cap": self.fake.postcode(),
                "citta": self.fake.city(),
                "provincia": self.fake.state_abbr(),
                "stato": "Italia",
                "telefono_1": self.fake.phone_number(),
                "id_tipologia_cliente": 1 if azienda else 2,
                "split_payment": 0,
                "saldo": round(self.rnd.uniform(0, 2500), 2) if azienda else 0,
                "fido": 5000 if azienda else 0,
                "id_nazione": "IT",
            }))
        return ids

    def _offerta_corse(self) -> tuple[dict, dict, dict, dict]:
        """Per ogni corsa: biglietti vendibili (listino ∩ configurazione) e capacità per sezione."""
        biglietti = {r[0]: (r[1], r[2]) for r in self.db.execute("SELECT id_biglietto, id_tipologia_passeggero, unita_allocata FROM biglietti WHERE flag_attivo = 1")}
        listino: dict[int, dict[int, tuple[int, float]]] = defaultdict(dict)
        for id_lis, id_big, id_log, prezzo in self.db.execute(
            "SELECT d.id_listino, d.id_biglietto, d.id_log, l.prezzo FROM listini_dettaglio d JOIN listini_dettaglio_log l ON l.id_log = d.id_log WHERE l.prezzo > 0"
        ):
            listino[id_lis].setdefault(id_big, (id_log, prezzo))
        sezione: dict[int, dict[int, int]] = defaultdict(dict)
        capacita: dict[int, int] = {}
        for id_conf, id_ncs, cap, id_big, prio in self.db.execute(
            "SELECT s.id_configurazione, s.id_ncs, s.capacita, b.id_biglietto, b.priorita FROM navi_configurazioni_sezioni s JOIN navi_configurazioni_sezioni_biglietti b ON b.id_ncs = s.id_ncs ORDER BY b.priorita"
        ):
            sezione[id_conf].setdefault(id_big, id_ncs)
            capacita[id_ncs] = cap or 0
        return biglietti, listino, sezione, capacita

    def genera_prenotazioni(self, quante: int, clienti: list[int]) -> None:
        biglietti, listino, sezione, capacita = self._offerta_corse()
        corse_mese: dict[int, list[tuple]] = defaultdict(list)
        for c in self.db.execute("SELECT c.id_corsa, c.id_listino, c.id_configurazione, c.partenza_data, c.partenza_ora FROM corse c JOIN tratte t ON t.id_tratta = c.id_tratta "
            f"WHERE c.flag_sospeso = 0 AND c.flag_chiuso = 0 AND t.id_porto_partenza IN {tuple(PORTI_PASSEGGERI)} AND t.id_porto_arrivo IN {tuple(PORTI_PASSEGGERI)}"):
            corse_mese[int(c[3][5:7])].append(c)
        mesi = [m for m in self.cal["quota_per_mese"] if corse_mese.get(int(m))]
        pesi = [self.cal["quota_per_mese"][m] for m in mesi]
        occupato: dict[tuple[int, int], float] = defaultdict(float)
        modalita = list(self.cal["quota_modalita_pagamento"].items())
        n_mov = 0
        for n in range(1, quante + 1):
            mese = self.rnd.choices(mesi, pesi)[0]
            id_corsa, id_lis, id_conf, pdata, pora = self.rnd.choice(corse_mese[int(mese)])
            vendibili = [b for b in listino.get(id_lis, {}) if b in biglietti and b in sezione.get(id_conf, {})]
            if not vendibili:
                continue
            mix = self.cal["mix_tipologie_per_mese"][mese]
            per_tipo: dict[int, list[int]] = defaultdict(list)
            for b in vendibili:
                per_tipo[biglietti[b][0]].append(b)
            tipi = [t for t in per_tipo if str(t) in mix] or list(per_tipo)
            partenza = datetime.combine(date.fromisoformat(pdata), time.fromisoformat(pora or "08:00:00"))
            creata = partenza - timedelta(days=self.rnd.randint(0, 45), hours=self.rnd.randint(1, 12))
            limite = datetime.combine(OGGI, time(12, 0)) - timedelta(minutes=self.rnd.randint(0, 60 * 24 * 20))
            creata = min(creata, limite)
            id_cliente = self.rnd.choice(clienti)
            stato = 1 if self.rnd.random() < self.cal["quota_stato_prenotazione"]["1"] else 0
            link_valido = stato == 1 and partenza > ADESSO_DATI and self.rnd.random() < QUOTA_ATTESA_RECENTI
            if link_valido:  # in attesa del pagamento del cliente: link generato da pochi minuti
                creata = ADESSO_DATI - timedelta(minutes=self.rnd.randint(5, MINUTI_VALIDITA_LINK - 10))
            scelte: dict[int, list] = {}
            for _ in range(max(1, round(self.rnd.gauss(self.cal["righe_medie_per_prenotazione"], 2)))):
                tipo = self.rnd.choices(tipi, [mix.get(str(t), 0.01) for t in tipi])[0]
                b = self.rnd.choice(per_tipo[tipo])
                qta = self.rnd.randint(1, 3) if tipo == 1 else 1
                ncs = sezione[id_conf][b]
                carico = biglietti[b][1] * qta
                if capacita.get(ncs, 0) and occupato[(id_corsa, ncs)] + carico > capacita[ncs]:
                    continue
                occupato[(id_corsa, ncs)] += carico
                id_log, prezzo = listino[id_lis][b]
                if b in scelte and tipo not in TIPOLOGIE_VEICOLO:
                    scelte[b][2] += qta
                else:
                    scelte[b if b not in scelte else -len(scelte) - 1] = [b, tipo, qta, id_log, prezzo]
            righe = [tuple(r) for r in scelte.values()]
            if not righe:
                continue
            id_pren = self.inserisci("prenotazioni", {
                "data": creata.isoformat(sep=" "), "created_at": creata.isoformat(sep=" "),
                "stato": stato, "numero": f"P26{n:07d}" if stato == 0 else None, "id_anno": 2026, "id_cliente": id_cliente,
                "password": hashlib.sha256(f"demo{n}".encode()).hexdigest(), "id_vettore_andata": 1,
            })
            totale = 0.0
            dettagli = []
            for i, (b, tipo, qta, id_log, prezzo) in enumerate(righe, 1):
                id_targa = None
                if tipo in TIPOLOGIE_VEICOLO:
                    id_targa = self.inserisci("targhe", {"targa": self.fake.license_plate(), "modello": self.rnd.choice(["Fiat Panda", "VW Golf", "Iveco Daily", "Renault Clio", "Ford Transit", "Piaggio Beverly"]), "id_biglietto": b, "id_cliente": id_cliente, "registrato": 1})
                riga = {"id_corsa": id_corsa, "id_log": id_log, "quantita": qta, "flag_ar": "A", "id_riga": i, "id_gruppo": i, "id_causale": 1,
                        "prezzo": prezzo, "id_targa": id_targa, "id_iva": IVA_PER_TIPOLOGIA.get(tipo, IVA_DEFAULT), "prezzo_prevendita": 0, "rimborsato": 0}
                riga["id_dettaglio"] = self.inserisci("prenotazioni_dettaglio", {**riga, "id_prenotazione": id_pren})
                dettagli.append(riga)
                totale += prezzo * qta
            id_mod = int(self.rnd.choices([m for m, _ in modalita], [q for _, q in modalita])[0])
            # stato 1 = in attesa di pagamento (non occupa posti): link online ancora valido (pagamento stato 1) oppure
            # scaduto (pagamento stato 2) e, quasi sempre, prenotazione poi ritirata (deleted_at), come nel riferimento
            pagamento = {
                "id_transazione": hashlib.md5(f"pag{n}".encode()).hexdigest()[:20], "id_prenotazione": id_pren,
                "prezzo": round(totale, 2), "id_modalita": MODALITA_ONLINE if stato == 1 else id_mod, "id_cliente": id_cliente,
                "stato": 0 if stato == 0 else 1 if link_valido else 2,
                "data_transazione": creata.isoformat(sep=" "), "nome": self.fake.first_name(), "cognome": self.fake.last_name(),
                "email": f"pagatore{n}@esempio.test", "prezzo_prevendita": 0, "importo_rimborsato": 0,
            }
            if stato == 1:
                codice = hashlib.sha256(f"link{n}".encode()).hexdigest()[:16]
                scadenza = creata + timedelta(minutes=MINUTI_VALIDITA_LINK)
                pagamento.update({"paymentId": codice, "shopId": f"P{id_pren}", "nome": None, "cognome": None, "email": None,
                                  "risposta": json.dumps({"esito": "in attesa" if link_valido else "scaduto",
                                                          "link": f"https://pagamenti.esempio.test/paybylink/{codice}",
                                                          "scadenza": scadenza.isoformat(sep=" ", timespec="seconds")})})
                if not link_valido and self.rnd.random() < QUOTA_RITIRATE:
                    ritirata = scadenza.isoformat(sep=" ", timespec="seconds")
                    self.db.execute("UPDATE prenotazioni SET deleted_at = ? WHERE id_prenotazione = ?", (ritirata, id_pren))
                    self.db.execute("UPDATE prenotazioni_dettaglio SET deleted_at = ? WHERE id_prenotazione = ?", (ritirata, id_pren))
            self.inserisci("prenotazioni_pagamenti", pagamento)
            if stato == 0 and partenza.date() <= OGGI:
                n_mov += 1
                id_mov = self.inserisci("movimenti_biglietti", {
                    "data": creata.isoformat(sep=" "), "id_cliente": id_cliente, "id_prenotazione": id_pren,
                    "stato": 0, "numero": f"B26{n_mov:07d}", "id_vettore_andata": 1, "checkin": 1, "flag_ristampa": 0,
                })
                for d in dettagli:
                    self.inserisci("movimenti_biglietti_dettagli", {**{k: v for k, v in d.items() if k not in ("id_dettaglio", "rimborsato")},
                                                                    "id_movimento": id_mov, "id_dettaglio_prenotazione": d["id_dettaglio"], "checkin": 1, "flag_ristampa": 0})
                self.inserisci("movimenti_biglietti_pagamenti", {"id_movimento": id_mov, "prezzo": round(totale, 2), "id_modalita": id_mod, "stato": 0})
                self.db.execute("UPDATE prenotazioni SET id_movimento = ? WHERE id_prenotazione = ?", (id_mov, id_pren))


def genera_annullamenti(percorso: Path, seme: int, quota: float = QUOTA_ANNULLATE) -> int:
    """Annulla un campione di prenotazioni confermate e non emesse con la logica di dominio (storno contabile)."""
    from pw26.backend.servizi import ADESSO_DEFAULT, Biglietteria

    rnd = random.Random(seme + 1)
    b = Biglietteria(percorso)
    candidati = b.db.execute("SELECT numero, created_at FROM prenotazioni WHERE stato = 0 AND numero IS NOT NULL AND id_movimento IS NULL "
                             "AND id_prenotazione_master IS NULL AND deleted_at IS NULL ORDER BY id_prenotazione").fetchall()
    scelti = sorted(rnd.sample(range(len(candidati)), k=max(1, round(len(candidati) * quota)))) if candidati else []
    n = 0
    for i in scelti:
        numero, creata = candidati[i]
        quando = min(datetime.fromisoformat(creata) + timedelta(hours=rnd.randint(1, 240)), ADESSO_DEFAULT)
        b._adesso = lambda q=quando: q
        b.annulla_prenotazione(numero)
        n += 1
    b.db.close()
    return n


def costruisci(percorso: Path, prenotazioni: int = 6000, clienti: int = 800, seme: int = 42) -> Path:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    percorso.unlink(missing_ok=True)
    db = sqlite3.connect(percorso)
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    g = Generatore(db, seme)
    g.carica_riferimento()
    g.genera_prezzi()
    g.genera_configurazione_contabile()  # dopo i prezzi: la penale ha prezzo 0 nel listino di sistema
    g.genera_prenotazioni(prenotazioni, g.genera_clienti(clienti))
    db.commit()
    db.close()
    genera_annullamenti(percorso, seme)
    return percorso


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(RADICE / "data" / "golfo.db"))
    ap.add_argument("--prenotazioni", type=int, default=6000)
    ap.add_argument("--clienti", type=int, default=800)
    ap.add_argument("--seme", type=int, default=42)
    a = ap.parse_args()
    p = costruisci(Path(a.db), a.prenotazioni, a.clienti, a.seme)
    db = sqlite3.connect(p)
    for t in ("corse", "clienti", "prenotazioni", "prenotazioni_dettaglio", "prenotazioni_pagamenti", "movimenti_biglietti", "targhe"):
        print(f"{t:28} {db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>7}")
    print(f"{'di cui storni (annullamenti)':28} {db.execute('SELECT COUNT(*) FROM prenotazioni WHERE id_prenotazione_master IS NOT NULL').fetchone()[0]:>7}")


if __name__ == "__main__":
    main()
