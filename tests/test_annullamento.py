"""Annullamento contabile (storno) e disponibilità: regole ricostruite dal gestionale di riferimento.

- la prenotazione originale e le sue righe non cambiano;
- lo storno è una prenotazione collegata (id_prenotazione_master) con le stesse righe a quantità negativa,
  causale 2 e importi/IVA originari; la riga originale punta alla riga di storno (id_dettaglio_slave);
- se pagata, lo storno ha un pagamento negativo nella stessa modalità; nessun rimborso automatico;
- i posti si liberano per somma algebrica delle quantità.
"""

import sqlite3
import threading
from pathlib import Path

import pytest

from pw26.backend.servizi import CAUSALE_ANNULLAMENTO, Biglietteria, ErroreDominio, RigaRichiesta

SQL_ATTIVE = """SELECT p.numero FROM prenotazioni p
    JOIN prenotazioni_dettaglio d ON d.id_prenotazione = p.id_prenotazione
    JOIN corse c ON c.id_corsa = d.id_corsa
    WHERE p.stato = 0 AND p.id_movimento IS NULL AND p.deleted_at IS NULL AND p.id_prenotazione_master IS NULL
      AND c.partenza_data > '2026-11-27'
      AND NOT EXISTS (SELECT 1 FROM prenotazioni s WHERE s.id_prenotazione_master = p.id_prenotazione)
      AND EXISTS (SELECT 1 FROM prenotazioni_pagamenti pp WHERE pp.id_prenotazione = p.id_prenotazione AND pp.stato = 0 AND pp.prezzo > 0)
    GROUP BY p.id_prenotazione ORDER BY p.id_prenotazione"""


def prenotazione_attiva_pagata(db: Path, indice: int = 0) -> str:
    with sqlite3.connect(db) as c:
        return c.execute(SQL_ATTIVE).fetchall()[indice][0]


def istantanea(db: Path, numero: str) -> dict:
    """Testata, righe e pagamenti della prenotazione originale (per verificare che non cambino)."""
    with sqlite3.connect(db) as c:
        c.row_factory = sqlite3.Row
        p = dict(c.execute("SELECT * FROM prenotazioni WHERE numero = ?", (numero,)).fetchone())
        righe = [dict(r) for r in c.execute("SELECT * FROM prenotazioni_dettaglio WHERE id_prenotazione = ? ORDER BY id_dettaglio", (p["id_prenotazione"],))]
        pag = [dict(r) for r in c.execute("SELECT * FROM prenotazioni_pagamenti WHERE id_prenotazione = ?", (p["id_prenotazione"],))]
    return {"testata": p, "righe": righe, "pagamenti": pag}


def righe_storno(db: Path, numero_storno: str) -> list[sqlite3.Row]:
    with sqlite3.connect(db) as c:
        c.row_factory = sqlite3.Row
        return c.execute("""SELECT d.* FROM prenotazioni_dettaglio d JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione
                            WHERE p.numero = ? ORDER BY d.id_dettaglio""", (numero_storno,)).fetchall()


def pagamenti(db: Path, numero: str) -> list[sqlite3.Row]:
    with sqlite3.connect(db) as c:
        c.row_factory = sqlite3.Row
        return c.execute("""SELECT pp.* FROM prenotazioni_pagamenti pp JOIN prenotazioni p ON p.id_prenotazione = pp.id_prenotazione
                            WHERE p.numero = ?""", (numero,)).fetchall()


def occupati(b: Biglietteria, id_corsa: int) -> float:
    return sum(s.occupati for s in b.disponibilita(id_corsa))


def corsa_futura(b: Biglietteria) -> int:
    for giorno in ("2026-12-05", "2026-12-12", "2026-12-19"):
        for c in b.cerca_corse("Pozzuoli", "Ischia", giorno):
            if c.stato == "regolare":
                return c.id_corsa
    pytest.fail("nessuna corsa futura")


def test_annullamento_registra_storno_e_conserva_originale(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    prima = istantanea(db_copia, numero)
    originale = b.dettaglio_prenotazione(numero)

    esito = b.annulla_prenotazione(numero)

    assert esito.stato == "annullata" and esito.numero == numero
    assert esito.righe == originale.righe and esito.totale == originale.totale  # importi originari conservati
    dopo = istantanea(db_copia, numero)
    assert dopo["pagamenti"] == prima["pagamenti"]
    assert {k: v for k, v in dopo["testata"].items() if k != "updated_at"} == {k: v for k, v in prima["testata"].items() if k != "updated_at"}
    assert dopo["testata"]["deleted_at"] is None and dopo["testata"]["stato"] == prima["testata"]["stato"]
    for r_prima, r_dopo in zip(prima["righe"], dopo["righe"]):
        assert {k: v for k, v in r_dopo.items() if k not in ("id_dettaglio_slave", "updated_at")} == \
               {k: v for k, v in r_prima.items() if k not in ("id_dettaglio_slave", "updated_at")}

    storno = esito.annullamento
    assert storno is not None and storno.importo == -originale.totale
    righe = righe_storno(db_copia, storno.numero)
    assert len(righe) == len(prima["righe"])
    for orig, neg in zip(dopo["righe"], righe):
        assert neg["id_causale"] == CAUSALE_ANNULLAMENTO and neg["quantita"] == -orig["quantita"]
        assert (neg["id_log"], neg["prezzo"], neg["id_iva"], neg["id_corsa"]) == (orig["id_log"], orig["prezzo"], orig["id_iva"], orig["id_corsa"])
        assert orig["id_dettaglio_slave"] == neg["id_dettaglio"]
    doc = b.dettaglio_prenotazione(storno.numero)
    assert doc.stato == "storno" and doc.prenotazione_originale == numero and doc.totale == -originale.totale


def test_storno_usa_importi_originari_non_il_listino_corrente(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    originale = b.dettaglio_prenotazione(numero)
    with sqlite3.connect(db_copia) as c:  # il listino cambia dopo la vendita
        c.execute("UPDATE listini_dettaglio_log SET prezzo = prezzo * 3")
    esito = b.annulla_prenotazione(numero)
    assert esito.annullamento.importo == -originale.totale


def test_pagata_registra_importo_negativo_senza_rimborso(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    pag = pagamenti(db_copia, numero)[0]
    esito = b.annulla_prenotazione(numero)
    neg = pagamenti(db_copia, esito.annullamento.numero)
    assert len(neg) == 1
    assert neg[0]["prezzo"] == -pag["prezzo"] and neg[0]["id_modalita"] == pag["id_modalita"] and neg[0]["stato"] == 0
    assert neg[0]["importo_rimborsato"] == 0 and esito.annullamento.rimborsato == 0  # nessun rimborso automatico
    assert esito.annullamento.da_restituire == pag["prezzo"]
    assert pagamenti(db_copia, numero)[0]["importo_rimborsato"] == 0


def test_non_pagata_nessun_movimento_di_pagamento(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    p = b.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=2)])
    assert p.pagato == 0
    esito = b.annulla_prenotazione(p.numero)
    assert esito.stato == "annullata" and esito.annullamento.importo == -p.totale
    assert esito.annullamento.da_restituire == 0 and pagamenti(db_copia, esito.annullamento.numero) == []


def test_importi_e_iva_coerenti(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    esito = b.annulla_prenotazione(numero)
    with sqlite3.connect(db_copia) as c:
        per_iva = c.execute("""SELECT d.id_iva, ROUND(SUM(d.prezzo * d.quantita), 2) FROM prenotazioni_dettaglio d
                               JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione
                               WHERE p.numero IN (?, ?) GROUP BY d.id_iva""", (numero, esito.annullamento.numero)).fetchall()
    assert per_iva and all(tot == 0 for _, tot in per_iva)  # imponibile e imposta per aliquota si annullano
    assert esito.totale + esito.annullamento.importo == 0


def test_annullamento_libera_i_posti_senza_doppio_conteggio(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    base = occupati(b, id_corsa)
    p = b.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=3)])
    assert occupati(b, id_corsa) == pytest.approx(base + 3)
    b.annulla_prenotazione(p.numero)
    assert occupati(b, id_corsa) == pytest.approx(base)
    with pytest.raises(ErroreDominio, match="già annullata"):
        b.annulla_prenotazione(p.numero)
    assert occupati(b, id_corsa) == pytest.approx(base)


def test_doppio_annullamento_rifiutato(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    storno = b.annulla_prenotazione(numero).annullamento.numero
    with pytest.raises(ErroreDominio, match="già annullata"):
        b.annulla_prenotazione(numero)
    with pytest.raises(ErroreDominio, match="documento di storno"):
        b.annulla_prenotazione(storno)
    with sqlite3.connect(db_copia) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni p JOIN prenotazioni m ON m.id_prenotazione = p.id_prenotazione_master "
                         "WHERE m.numero = ?", (numero,)).fetchone()[0] == 1
    assert len(pagamenti(db_copia, storno)) == 1


def test_inesistente(db_copia: Path) -> None:
    with pytest.raises(ErroreDominio, match="inesistente"):
        Biglietteria(db_copia).annulla_prenotazione("P269999999")


def test_emessa_rifiutata_senza_modifiche(db_copia: Path) -> None:
    with sqlite3.connect(db_copia) as c:
        numero = c.execute("SELECT numero FROM prenotazioni WHERE id_movimento IS NOT NULL LIMIT 1").fetchone()[0]
        n = c.execute("SELECT COUNT(*) FROM prenotazioni").fetchone()[0]
    with pytest.raises(ErroreDominio, match="emessi"):
        Biglietteria(db_copia).annulla_prenotazione(numero)
    with sqlite3.connect(db_copia) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni").fetchone()[0] == n


def test_in_attesa_di_pagamento_rifiutata(db_copia: Path) -> None:
    with sqlite3.connect(db_copia) as c:
        numero = c.execute("SELECT numero FROM prenotazioni WHERE stato = 1 LIMIT 1").fetchone()[0]
    b = Biglietteria(db_copia)
    assert b.dettaglio_prenotazione(numero).stato == "in attesa di pagamento"
    with pytest.raises(ErroreDominio, match="attesa di pagamento"):
        b.annulla_prenotazione(numero)


def test_rollback_se_lo_storno_fallisce_a_meta(db_copia: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    prima = istantanea(db_copia, numero)
    with sqlite3.connect(db_copia) as c:
        conteggi = [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("prenotazioni", "prenotazioni_dettaglio", "prenotazioni_pagamenti")]

    def guasto(*_: object) -> None:
        raise RuntimeError("disco pieno (simulato)")

    monkeypatch.setattr(b, "_registra_pagamento_storno", guasto)
    with pytest.raises(RuntimeError):
        b.annulla_prenotazione(numero)
    assert istantanea(db_copia, numero) == prima
    with sqlite3.connect(db_copia) as c:
        assert [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("prenotazioni", "prenotazioni_dettaglio", "prenotazioni_pagamenti")] == conteggi
    monkeypatch.undo()
    assert b.annulla_prenotazione(numero).stato == "annullata"  # la connessione resta utilizzabile


def test_annullamenti_concorrenti_un_solo_storno(db_copia: Path) -> None:
    numero = prenotazione_attiva_pagata(db_copia)
    istanze = [Biglietteria(db_copia) for _ in range(4)]  # connessioni distinte, come processi diversi
    via = threading.Barrier(len(istanze))
    esiti: list[str] = []

    def annulla(b: Biglietteria) -> None:
        via.wait()
        try:
            b.annulla_prenotazione(numero)
            esiti.append("ok")
        except ErroreDominio as e:
            esiti.append(str(e))

    thread = [threading.Thread(target=annulla, args=(b,)) for b in istanze]
    for t in thread:
        t.start()
    for t in thread:
        t.join()
    assert esiti.count("ok") == 1 and all("già annullata" in e for e in esiti if e != "ok")
    with sqlite3.connect(db_copia) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni p JOIN prenotazioni m ON m.id_prenotazione = p.id_prenotazione_master "
                         "WHERE m.numero = ?", (numero,)).fetchone()[0] == 1


def test_prenotazioni_concorrenti_senza_overbooking(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    conf = b._corsa(id_corsa)["id_configurazione"]
    id_dcka = b.db.execute("SELECT id_biglietto FROM biglietti WHERE codice = 'DCKA'").fetchone()[0]
    ncs = b._sezioni_biglietto(conf)[id_dcka]
    occupati_ora = b._occupazione(id_corsa, conf).get(ncs, 0)
    with sqlite3.connect(db_copia) as c:  # restano 4 posti nella sezione degli adulti: due richieste concorrenti da 3
        c.execute("UPDATE navi_configurazioni_sezioni SET capacita = ? WHERE id_ncs = ?", (int(occupati_ora) + 4, ncs))
    istanze = [Biglietteria(db_copia) for _ in range(2)]
    via = threading.Barrier(2)
    esiti: list[str] = []

    def prenota(x: Biglietteria) -> None:
        via.wait()
        try:
            x.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=3)])
            esiti.append("ok")
        except ErroreDominio as e:
            esiti.append(str(e))

    thread = [threading.Thread(target=prenota, args=(x,)) for x in istanze]
    for t in thread:
        t.start()
    for t in thread:
        t.join()
    assert esiti.count("ok") == 1 and any("Posti insufficienti" in e for e in esiti)
    assert all(s.liberi is None or s.liberi >= 0 for s in b.disponibilita(id_corsa))


def test_corsa_gia_partita_non_prenotabile(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    passata = b.cerca_corse("Pozzuoli", "Ischia", "2026-11-20")[0].id_corsa
    with sqlite3.connect(db_copia) as c:  # anche se fosse ancora aperta alle vendite
        c.execute("UPDATE corse SET flag_chiuso = 0, flag_sospeso = 0, flag_bypassa = 0 WHERE id_corsa = ?", (passata,))
    with pytest.raises(ErroreDominio, match="già partita"):
        b.crea_prenotazione(passata, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=1)])


def test_dati_generati_coerenti_con_gli_storni(db_base: Path) -> None:
    with sqlite3.connect(db_base) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni WHERE id_prenotazione_master IS NOT NULL").fetchone()[0] > 0
        # ogni catena (originale + storno) ha totale zero e il pagamento dello storno compensa il pagato
        assert c.execute("""SELECT COUNT(*) FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master
            WHERE ABS((SELECT SUM(prezzo * quantita) FROM prenotazioni_dettaglio WHERE id_prenotazione IN (s.id_prenotazione, m.id_prenotazione))) > 0.001
               OR ABS((SELECT SUM(prezzo) FROM prenotazioni_pagamenti WHERE id_prenotazione IN (s.id_prenotazione, m.id_prenotazione))) > 0.001""").fetchone()[0] == 0
        # nessuna riga stornata due volte, nessun rimborso registrato automaticamente
        assert c.execute("SELECT COUNT(*) FROM (SELECT id_dettaglio_slave FROM prenotazioni_dettaglio WHERE id_dettaglio_slave IS NOT NULL "
                         "GROUP BY id_dettaglio_slave HAVING COUNT(*) > 1)").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM prenotazioni_pagamenti WHERE importo_rimborsato <> 0").fetchone()[0] == 0
        # le prenotazioni in attesa hanno un pagamento in attesa, non concluso
        assert c.execute("SELECT COUNT(*) FROM prenotazioni p JOIN prenotazioni_pagamenti pp ON pp.id_prenotazione = p.id_prenotazione "
                         "WHERE p.stato = 1 AND pp.stato <> 1").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM prenotazioni WHERE deleted_at IS NOT NULL").fetchone()[0] == 0
