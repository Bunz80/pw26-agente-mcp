import sqlite3
from pathlib import Path

import pytest

from pw26.backend.genera import costruisci


@pytest.fixture(scope="module")
def db(tmp_path_factory: pytest.TempPathFactory) -> sqlite3.Connection:
    percorso = costruisci(tmp_path_factory.mktemp("db") / "golfo.db", prenotazioni=400, clienti=60, seme=7)
    return sqlite3.connect(percorso)


def conta(db: sqlite3.Connection, sql: str) -> int:
    return db.execute(sql).fetchone()[0]


def test_schema_ha_le_32_tabelle_del_nucleo(db: sqlite3.Connection) -> None:
    assert conta(db, "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'") == 32


def test_dati_di_riferimento_caricati(db: sqlite3.Connection) -> None:
    for tabella, minimo in {"porti": 18, "navi": 14, "tratte": 54, "corse": 14000, "biglietti": 150}.items():
        assert conta(db, f"SELECT COUNT(*) FROM {tabella}") >= minimo, tabella


def test_ogni_riga_di_listino_ha_un_prezzo(db: sqlite3.Connection) -> None:
    assert conta(db, "SELECT COUNT(*) FROM listini_dettaglio d LEFT JOIN listini_dettaglio_log l ON l.id_log = d.id_log WHERE l.id_log IS NULL") == 0


def test_prenotazioni_coerenti(db: sqlite3.Connection) -> None:
    assert conta(db, "SELECT COUNT(*) FROM prenotazioni") > 300
    assert conta(db, "SELECT COUNT(*) FROM prenotazioni p WHERE NOT EXISTS (SELECT 1 FROM prenotazioni_dettaglio d WHERE d.id_prenotazione = p.id_prenotazione)") == 0
    assert conta(db, "SELECT COUNT(*) FROM prenotazioni_dettaglio d LEFT JOIN corse c ON c.id_corsa = d.id_corsa WHERE c.id_corsa IS NULL") == 0
    assert conta(db, "SELECT COUNT(*) FROM prenotazioni_dettaglio WHERE prezzo <= 0") == 0


def test_totale_pagamento_uguale_alla_somma_righe(db: sqlite3.Connection) -> None:
    assert conta(db, """
        SELECT COUNT(*) FROM prenotazioni_pagamenti pp
        JOIN (SELECT id_prenotazione, ROUND(SUM(prezzo * quantita), 2) tot FROM prenotazioni_dettaglio GROUP BY id_prenotazione) t
          ON t.id_prenotazione = pp.id_prenotazione
        WHERE ABS(pp.prezzo - t.tot) > 0.01""") == 0


def test_capacita_delle_sezioni_rispettata(db: sqlite3.Connection) -> None:
    assert conta(db, """
        SELECT COUNT(*) FROM (
          SELECT d.id_corsa, s.id_ncs, s.capacita, SUM(b.unita_allocata * d.quantita) carico
          FROM prenotazioni_dettaglio d
          JOIN corse c ON c.id_corsa = d.id_corsa
          JOIN listini_dettaglio_log l ON l.id_log = d.id_log
          JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
          JOIN biglietti b ON b.id_biglietto = ld.id_biglietto
          JOIN navi_configurazioni_sezioni s ON s.id_configurazione = c.id_configurazione
          JOIN navi_configurazioni_sezioni_biglietti sb ON sb.id_ncs = s.id_ncs AND sb.id_biglietto = b.id_biglietto
          GROUP BY d.id_corsa, s.id_ncs HAVING s.capacita > 0 AND carico > s.capacita)""") == 0


def test_biglietti_emessi_solo_per_corse_passate(db: sqlite3.Connection) -> None:
    assert conta(db, "SELECT COUNT(*) FROM movimenti_biglietti") > 0
    assert conta(db, """
        SELECT COUNT(*) FROM movimenti_biglietti_dettagli d JOIN corse c ON c.id_corsa = d.id_corsa
        WHERE c.partenza_data > '2026-11-27'""") == 0


def test_nessun_contatto_reale(db: sqlite3.Connection) -> None:
    assert conta(db, "SELECT COUNT(*) FROM clienti WHERE email NOT LIKE '%@esempio.test'") == 0
    assert conta(db, "SELECT COUNT(*) FROM prenotazioni_pagamenti WHERE email NOT LIKE '%@esempio.test'") == 0


def test_generazione_deterministica(tmp_path: Path) -> None:
    a = sqlite3.connect(costruisci(tmp_path / "a.db", prenotazioni=50, clienti=10, seme=1))
    b = sqlite3.connect(costruisci(tmp_path / "b.db", prenotazioni=50, clienti=10, seme=1))
    q = "SELECT numero, id_cliente FROM prenotazioni ORDER BY id_prenotazione"
    assert a.execute(q).fetchall() == b.execute(q).fetchall()

