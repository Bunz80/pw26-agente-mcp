"""Annullamento contabile (storno), penali e disponibilità: regole ricostruite dal gestionale di riferimento.

- la prenotazione originale e le sue righe non cambiano;
- lo storno è una prenotazione collegata (id_prenotazione_master) con le stesse righe a quantità negativa,
  causale 2 e importi/IVA originari; la riga originale punta alla riga di storno (id_dettaglio_slave);
- il sistema aggiunge le righe di penale (parametri della tratta, ore alla partenza);
- se pagata, lo storno ha un pagamento negativo (pagato meno penale) nella stessa modalità; nessun rimborso automatico;
- una prenotazione non ancora pagata viene ritirata, senza effetti contabili;
- i posti li occupano solo le prenotazioni confermate e si liberano per somma algebrica delle quantità.
"""

import sqlite3
import threading
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from pw26.backend.genera import ID_BIGLIETTO_PENALE
from pw26.backend.pagamenti import GatewaySimulato
from pw26.backend.servizi import CAUSALE_ANNULLAMENTO, Biglietteria, ErroreDominio, RigaRichiesta

SQL_CONFERMATE = """SELECT p.numero FROM prenotazioni p
    JOIN prenotazioni_dettaglio d ON d.id_prenotazione = p.id_prenotazione
    JOIN corse c ON c.id_corsa = d.id_corsa
    WHERE p.stato = 0 AND p.numero IS NOT NULL AND p.id_movimento IS NULL AND p.deleted_at IS NULL AND p.id_prenotazione_master IS NULL
      AND c.partenza_data > '2026-11-27'
      AND NOT EXISTS (SELECT 1 FROM prenotazioni s WHERE s.id_prenotazione_master = p.id_prenotazione)
      AND EXISTS (SELECT 1 FROM prenotazioni_pagamenti pp WHERE pp.id_prenotazione = p.id_prenotazione AND pp.stato = 0 AND pp.prezzo > 0)
    GROUP BY p.id_prenotazione ORDER BY p.id_prenotazione"""


def prenotazione_attiva_pagata(db: Path, indice: int = 0) -> str:
    """Prenotazione confermata e pagata, con corsa futura, non emessa e non annullata."""
    with sqlite3.connect(db) as c:
        return c.execute(SQL_CONFERMATE).fetchall()[indice][0]


def prenota_e_paga(b: Biglietteria, id_corsa: int, righe: list[RigaRichiesta]) -> str:
    """Flusso completo: prenotazione in attesa → link → pagamento del cliente (gateway simulato) → conferma del sistema."""
    p = b.crea_prenotazione(id_corsa, 1, righe)
    esito = GatewaySimulato(b).paga(b.genera_link_pagamento(p.id_prenotazione).link)
    assert esito.stato_prenotazione == "confermata", esito
    return esito.numero


def istantanea(db: Path, numero: str) -> dict:
    """Testata, righe e pagamenti della prenotazione originale (per verificare che non cambino)."""
    with sqlite3.connect(db) as c:
        c.row_factory = sqlite3.Row
        p = dict(c.execute("SELECT * FROM prenotazioni WHERE numero = ?", (numero,)).fetchone())
        righe = [dict(r) for r in c.execute("SELECT * FROM prenotazioni_dettaglio WHERE id_prenotazione = ? ORDER BY id_dettaglio", (p["id_prenotazione"],))]
        pag = [dict(r) for r in c.execute("SELECT * FROM prenotazioni_pagamenti WHERE id_prenotazione = ?", (p["id_prenotazione"],))]
    return {"testata": p, "righe": righe, "pagamenti": pag}


def righe_storno(db: Path, numero_storno: str, penale: bool = False) -> list[sqlite3.Row]:
    with sqlite3.connect(db) as c:
        c.row_factory = sqlite3.Row
        return c.execute(f"""SELECT d.*, ld.id_biglietto FROM prenotazioni_dettaglio d JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione
                             JOIN listini_dettaglio_log l ON l.id_log = d.id_log JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
                             WHERE p.numero = ? AND ld.id_biglietto {"=" if penale else "<>"} ? ORDER BY d.id_dettaglio""",
                         (numero_storno, ID_BIGLIETTO_PENALE)).fetchall()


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
    for r_prima, r_dopo in zip(prima["righe"], dopo["righe"]):
        assert {k: v for k, v in r_dopo.items() if k not in ("id_dettaglio_slave", "updated_at")} == \
               {k: v for k, v in r_prima.items() if k not in ("id_dettaglio_slave", "updated_at")}

    storno = esito.annullamento
    assert storno is not None and storno.importo == -originale.totale
    negative = righe_storno(db_copia, storno.numero)
    assert len(negative) == len(prima["righe"])
    for orig, neg in zip(dopo["righe"], negative):
        assert neg["id_causale"] == CAUSALE_ANNULLAMENTO and neg["quantita"] == -orig["quantita"]
        assert (neg["id_log"], neg["prezzo"], neg["id_iva"], neg["id_corsa"]) == (orig["id_log"], orig["prezzo"], orig["id_iva"], orig["id_corsa"])
        assert orig["id_dettaglio_slave"] == neg["id_dettaglio"]
    penali = righe_storno(db_copia, storno.numero, penale=True)
    assert {r["id_riga_master"] for r in penali} <= {r["id_gruppo"] for r in prima["righe"]}
    assert storno.penale == pytest.approx(sum(r["prezzo"] * r["quantita"] for r in penali))
    doc = b.dettaglio_prenotazione(storno.numero)
    assert doc.stato.startswith("storno") and doc.prenotazione_originale == numero
    assert doc.totale == pytest.approx(-originale.totale + storno.penale)


@pytest.mark.parametrize(("ore", "percentuale"), [(100, 10), (48, 20), (5, 30), (1, 50), (-3, 50)])
def test_penale_calcolata_dal_sistema_per_fascia_di_ore(db_copia: Path, ore: int, percentuale: int) -> None:
    b = Biglietteria(db_copia)
    c = b._corsa(corsa_futura(b))
    b._adesso = lambda: b._partenza(c) - timedelta(hours=ore)
    assert b._percentuale_penale(c) == percentuale  # parametri sintetici: 72h 10%, 24h 20%, 2h 30%, 0h 50% (anche a corsa partita)


def test_nessuna_penale_su_corsa_sospesa_o_senza_parametri(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    with sqlite3.connect(db_copia) as c:
        c.execute("UPDATE corse SET flag_sospeso = 1 WHERE id_corsa = ?", (id_corsa,))
    assert b._percentuale_penale(b._corsa(id_corsa)) == 0
    with sqlite3.connect(db_copia) as c:
        c.execute("UPDATE corse SET flag_sospeso = 0 WHERE id_corsa = ?", (id_corsa,))
        c.execute("DELETE FROM tratte_parametri_annullamento")
    assert b._percentuale_penale(b._corsa(id_corsa)) == 0


def test_storno_usa_importi_originari_non_il_listino_corrente(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    originale = b.dettaglio_prenotazione(numero)
    perc = b._percentuale_penale(b._corsa(originale.corse[0].id_corsa))
    with sqlite3.connect(db_copia) as c:  # il listino cambia dopo la vendita
        c.execute("UPDATE listini_dettaglio_log SET prezzo = prezzo * 3")
    esito = b.annulla_prenotazione(numero)
    assert esito.annullamento.importo == -originale.totale
    attesa = sum(float((Decimal(str(r.prezzo_unitario)) * perc / 100).quantize(Decimal("0.01"))) * r.quantita for r in originale.righe)
    assert esito.annullamento.penale == pytest.approx(attesa)  # penale sul prezzo originario della riga


def test_pagata_registra_importo_negativo_meno_penale_senza_rimborso(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    pag = pagamenti(db_copia, numero)[0]
    esito = b.annulla_prenotazione(numero)
    s = esito.annullamento
    neg = pagamenti(db_copia, s.numero)
    assert len(neg) == 1 and neg[0]["id_modalita"] == pag["id_modalita"] and neg[0]["stato"] == 0
    assert neg[0]["prezzo"] == pytest.approx(-(pag["prezzo"] - s.penale))
    assert s.da_restituire == pytest.approx(pag["prezzo"] - s.penale) and s.penale > 0
    assert neg[0]["importo_rimborsato"] == 0 and s.rimborsato == 0 and s.rimborso == "da eseguire (biglietteria)"
    assert pagamenti(db_copia, numero)[0]["importo_rimborsato"] == 0


def test_iva_della_riga_conservata_e_scorporo_coerente(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    numero = prenotazione_attiva_pagata(db_copia)
    with sqlite3.connect(db_copia) as c:  # la configurazione IVA cambia dopo la vendita: lo storno usa quella della riga
        c.execute("UPDATE biglietti_tratte_ive SET id_iva = 38 WHERE id_biglietto <> ?", (ID_BIGLIETTO_PENALE,))
    esito = b.annulla_prenotazione(numero)
    with sqlite3.connect(db_copia) as c:
        per_iva = c.execute("""SELECT d.id_iva, ROUND(SUM(d.prezzo * d.quantita), 2) FROM prenotazioni_dettaglio d
                               JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione
                               WHERE p.numero IN (?, ?) AND d.id_riga_master IS NULL GROUP BY d.id_iva""",
                            (numero, esito.annullamento.numero)).fetchall()
        iva_penali = {r[0] for r in c.execute("""SELECT d.id_iva FROM prenotazioni_dettaglio d JOIN prenotazioni p ON p.id_prenotazione = d.id_prenotazione
                                                 WHERE p.numero = ? AND d.id_riga_master IS NOT NULL""", (esito.annullamento.numero,))}
    assert per_iva and all(tot == 0 for _, tot in per_iva)  # per ogni aliquota originale, vendita e storno si compensano
    assert iva_penali == {74}  # la penale usa l'IVA configurata per il biglietto penale sulla tratta
    doc = b.dettaglio_prenotazione(esito.annullamento.numero)
    assert sum(r.lordo for r in doc.riepilogo_iva) == pytest.approx(doc.totale)


def test_annullamento_libera_i_posti_senza_doppio_conteggio(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    base = occupati(b, id_corsa)
    numero = prenota_e_paga(b, id_corsa, [RigaRichiesta(codice_biglietto="DCKA", quantita=3)])
    assert occupati(b, id_corsa) == pytest.approx(base + 3)
    b.annulla_prenotazione(numero)
    assert occupati(b, id_corsa) == pytest.approx(base)  # la penale non occupa posti
    with pytest.raises(ErroreDominio, match="già annullata"):
        b.annulla_prenotazione(numero)
    assert occupati(b, id_corsa) == pytest.approx(base)


def test_in_attesa_non_occupa_posti_e_viene_ritirata(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    base = occupati(b, id_corsa)
    p = b.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=2)])
    link = b.genera_link_pagamento(p.id_prenotazione)
    assert p.numero is None and p.stato == "in attesa di pagamento" and occupati(b, id_corsa) == pytest.approx(base)
    with sqlite3.connect(db_copia) as c:
        n = c.execute("SELECT COUNT(*) FROM prenotazioni").fetchone()[0]
    ritirata = b.annulla_prenotazione(str(p.id_prenotazione))
    assert ritirata.stato == "ritirata (non pagata)" and ritirata.annullamento is None and ritirata.pagamento.stato == "annullato"
    with sqlite3.connect(db_copia) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni").fetchone()[0] == n  # nessun documento di storno
    with pytest.raises(ErroreDominio, match="ritirata"):
        b.annulla_prenotazione(str(p.id_prenotazione))
    with pytest.raises(ErroreDominio, match="ritirata"):
        b.genera_link_pagamento(p.id_prenotazione)
    esito = GatewaySimulato(b).paga(link.link)  # il cliente paga comunque il vecchio link
    assert "da rimborsare" in esito.esito and esito.numero is None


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


def _sezione_adulti(b: Biglietteria, id_corsa: int) -> tuple[int, float]:
    conf = b._corsa(id_corsa)["id_configurazione"]
    id_dcka = b.db.execute("SELECT id_biglietto FROM biglietti WHERE codice = 'DCKA'").fetchone()[0]
    ncs = b._sezioni_biglietto(conf)[id_dcka]
    return ncs, b._occupazione(id_corsa, conf).get(ncs, 0)


def test_pagamenti_concorrenti_senza_overbooking(db_copia: Path) -> None:
    """Le prenotazioni in attesa non occupano posti (come nel gestionale): la capienza si ricontrolla alla conferma,
    nella stessa transazione. Due clienti pagano insieme gli ultimi posti: uno è confermato, l'altro va in verifica."""
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    ncs, occupati_ora = _sezione_adulti(b, id_corsa)
    with sqlite3.connect(db_copia) as c:
        c.execute("UPDATE navi_configurazioni_sezioni SET capacita = ? WHERE id_ncs = ?", (int(occupati_ora) + 4, ncs))
    link = [b.genera_link_pagamento(b.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=3)]).id_prenotazione).link
            for _ in range(2)]
    istanze = [Biglietteria(db_copia) for _ in range(2)]
    via = threading.Barrier(2)
    esiti: list[str] = []

    def paga(x: Biglietteria, l: str) -> None:
        via.wait()
        esiti.append(GatewaySimulato(x).paga(l).stato_prenotazione)

    thread = [threading.Thread(target=paga, args=(x, l)) for x, l in zip(istanze, link)]
    for t in thread:
        t.start()
    for t in thread:
        t.join()
    assert sorted(esiti) == ["confermata", "pagata, in verifica dalla biglietteria"]
    assert all(s.liberi is None or s.liberi >= 0 for s in b.disponibilita(id_corsa))


def test_creazione_rifiutata_senza_posti(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_futura(b)
    ncs, occupati_ora = _sezione_adulti(b, id_corsa)
    with sqlite3.connect(db_copia) as c:
        c.execute("UPDATE navi_configurazioni_sezioni SET capacita = ? WHERE id_ncs = ?", (int(occupati_ora) + 2, ncs))
    with pytest.raises(ErroreDominio, match="Posti insufficienti"):
        b.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=3)])


def test_corsa_gia_partita_non_prenotabile(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    passata = b.cerca_corse("Pozzuoli", "Ischia", "2026-11-20")[0].id_corsa
    with sqlite3.connect(db_copia) as c:  # anche se fosse ancora aperta alle vendite
        c.execute("UPDATE corse SET flag_chiuso = 0, flag_sospeso = 0, flag_bypassa = 0 WHERE id_corsa = ?", (passata,))
    with pytest.raises(ErroreDominio, match="già partita"):
        b.crea_prenotazione(passata, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=1)])


def test_dati_generati_coerenti(db_base: Path) -> None:
    with sqlite3.connect(db_base) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni WHERE id_prenotazione_master IS NOT NULL").fetchone()[0] > 0
        # ogni catena (originale + storno): le righe si compensano a meno della penale, e così i pagamenti
        assert c.execute("""SELECT COUNT(*) FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master
            WHERE ABS((SELECT SUM(prezzo * quantita) FROM prenotazioni_dettaglio WHERE id_prenotazione IN (s.id_prenotazione, m.id_prenotazione))
                    - (SELECT COALESCE(SUM(prezzo * quantita), 0) FROM prenotazioni_dettaglio WHERE id_prenotazione = s.id_prenotazione AND id_riga_master IS NOT NULL)) > 0.001
               OR ABS((SELECT SUM(prezzo) FROM prenotazioni_pagamenti WHERE id_prenotazione IN (s.id_prenotazione, m.id_prenotazione) AND stato = 0)
                    - (SELECT COALESCE(SUM(prezzo * quantita), 0) FROM prenotazioni_dettaglio WHERE id_prenotazione = s.id_prenotazione AND id_riga_master IS NOT NULL)) > 0.001
            """).fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM (SELECT id_dettaglio_slave FROM prenotazioni_dettaglio WHERE id_dettaglio_slave IS NOT NULL "
                         "GROUP BY id_dettaglio_slave HAVING COUNT(*) > 1)").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM prenotazioni_pagamenti WHERE importo_rimborsato <> 0").fetchone()[0] == 0
        # in attesa: senza numero e con pagamento online non concluso (in attesa o scaduto); ritirate solo se non pagate
        assert c.execute("SELECT COUNT(*) FROM prenotazioni WHERE stato = 1 AND numero IS NOT NULL").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM prenotazioni p JOIN prenotazioni_pagamenti pp ON pp.id_prenotazione = p.id_prenotazione "
                         "WHERE p.stato = 1 AND (pp.stato = 0 OR pp.id_modalita <> 6)").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM prenotazioni WHERE deleted_at IS NOT NULL AND stato = 0").fetchone()[0] == 0
        # ogni biglietto ha l'IVA configurata su ogni tratta e le righe usano quella configurazione
        assert c.execute("""SELECT COUNT(*) FROM prenotazioni_dettaglio d JOIN corse co ON co.id_corsa = d.id_corsa
            JOIN listini_dettaglio_log l ON l.id_log = d.id_log JOIN listini_dettaglio ld ON ld.id_dettaglio = l.id_dettaglio
            JOIN biglietti_tratte_ive bti ON bti.id_biglietto = ld.id_biglietto AND bti.id_tratta = co.id_tratta
            WHERE bti.id_iva <> d.id_iva""").fetchone()[0] == 0
