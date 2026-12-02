"""Flusso PayByLink: prenotazione in attesa → link → pagamento del cliente sul gateway (simulato, esterno all'agente)
→ conferma automatica del sistema. Casi: duplicato, fallito, scaduto, importo diverso, posti esauriti, ritirata."""

import json
import sqlite3
from datetime import timedelta
from pathlib import Path

import pytest

from pw26.backend.pagamenti import GatewaySimulato
from pw26.backend.servizi import Biglietteria, ErroreDominio, RigaRichiesta
from tests.test_annullamento import _sezione_adulti, corsa_futura


@pytest.fixture
def b(db_copia: Path) -> Biglietteria:
    return Biglietteria(db_copia)


def in_attesa(b: Biglietteria, quantita: int = 2) -> int:
    return b.crea_prenotazione(corsa_futura(b), 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=quantita)]).id_prenotazione


def test_flusso_completo_conferma_automatica(b: Biglietteria) -> None:
    id_p = in_attesa(b)
    p = b.dettaglio_prenotazione(str(id_p))
    assert p.numero is None and p.stato == "in attesa di pagamento" and p.pagamento.stato == "da richiedere"
    link = b.genera_link_pagamento(id_p)
    assert link.importo == p.totale and link.link.startswith("https://pagamenti.esempio.test/")
    assert b.dettaglio_prenotazione(str(id_p)).pagamento.stato == "in attesa del cliente"
    esito = GatewaySimulato(b).paga(link.link)
    assert esito.stato_prenotazione == "confermata" and esito.numero.startswith("P26")
    d = b.dettaglio_prenotazione(esito.numero)
    assert d.pagato == d.totale and d.pagamento.stato == "ricevuto"


def test_link_idempotente_e_importo_dal_sistema(b: Biglietteria) -> None:
    id_p = in_attesa(b)
    assert b.genera_link_pagamento(id_p).link == b.genera_link_pagamento(id_p).link
    assert b.db.execute("SELECT COUNT(*) FROM prenotazioni_pagamenti WHERE id_prenotazione = ?", (id_p,)).fetchone()[0] == 1


def test_notifica_duplicata_senza_effetti(b: Biglietteria) -> None:
    link = b.genera_link_pagamento(in_attesa(b)).link
    primo = GatewaySimulato(b).paga(link)
    secondo = GatewaySimulato(b).paga(link)
    assert "duplicata" in secondo.esito and secondo.numero == primo.numero
    assert b.db.execute("SELECT COUNT(*) FROM prenotazioni WHERE numero = ?", (primo.numero,)).fetchone()[0] == 1


def test_pagamento_fallito_resta_in_attesa_e_si_puo_ripetere(b: Biglietteria) -> None:
    id_p = in_attesa(b)
    link = b.genera_link_pagamento(id_p).link
    esito = GatewaySimulato(b).paga(link, riuscito=False)
    assert esito.numero is None and esito.stato_prenotazione == "in attesa di pagamento"
    assert b.dettaglio_prenotazione(str(id_p)).pagamento.stato == "fallito"
    nuovo = b.genera_link_pagamento(id_p).link
    assert nuovo != link and GatewaySimulato(b).paga(nuovo).stato_prenotazione == "confermata"


def test_importo_diverso_non_conferma(b: Biglietteria) -> None:
    id_p = in_attesa(b)
    link = b.genera_link_pagamento(id_p)
    esito = GatewaySimulato(b).paga(link.link, importo=link.importo - 1)
    assert esito.numero is None and "non corrispondente" in esito.esito
    assert b.dettaglio_prenotazione(str(id_p)).pagamento.stato == "anomalia"


def test_link_scaduto_chiuso_dal_job(b: Biglietteria) -> None:
    id_p = in_attesa(b)
    b.genera_link_pagamento(id_p)
    adesso = b._adesso()
    b._adesso = lambda: adesso + timedelta(minutes=61)
    assert b.dettaglio_prenotazione(str(id_p)).pagamento.stato == "scaduto"
    assert b.scadi_pagamenti() >= 1
    r = b.db.execute("SELECT stato, risposta FROM prenotazioni_pagamenti WHERE id_prenotazione = ?", (id_p,)).fetchone()
    assert r[0] == 2 and json.loads(r[1])["esito"] == "scaduto"
    assert b.dettaglio_prenotazione(str(id_p)).stato == "in attesa di pagamento"  # resta in attesa: nuovo link o ritiro


def test_posti_esauriti_alla_conferma(b: Biglietteria, db_copia: Path) -> None:
    id_corsa = corsa_futura(b)
    ncs, occupati = _sezione_adulti(b, id_corsa)
    id_p = b.crea_prenotazione(id_corsa, 1, [RigaRichiesta(codice_biglietto="DCKA", quantita=3)]).id_prenotazione
    link = b.genera_link_pagamento(id_p).link
    with sqlite3.connect(db_copia) as c:  # nel frattempo i posti si esauriscono
        c.execute("UPDATE navi_configurazioni_sezioni SET capacita = ? WHERE id_ncs = ?", (int(occupati) + 1, ncs))
    esito = GatewaySimulato(b).paga(link)
    assert esito.numero is None and "esauriti" in esito.esito
    assert b.dettaglio_prenotazione(str(id_p)).stato == "pagata, in verifica dalla biglietteria"
    with pytest.raises(ErroreDominio, match="già ricevuto"):
        b.annulla_prenotazione(str(id_p))  # l'agente non può ritirare una prenotazione pagata


def test_link_rifiutato_su_confermata(b: Biglietteria) -> None:
    id_p = in_attesa(b)
    GatewaySimulato(b).paga(b.genera_link_pagamento(id_p).link)
    with pytest.raises(ErroreDominio, match="già confermata"):
        b.genera_link_pagamento(id_p)


def test_transazione_sconosciuta(b: Biglietteria) -> None:
    with pytest.raises(ErroreDominio, match="sconosciuta"):
        b.notifica_pagamento("inesistente", True, 10)


def test_riepilogo_iva_scorporato_dal_lordo(b: Biglietteria) -> None:
    p = b.preventivo(corsa_futura(b), [RigaRichiesta(codice_biglietto="DCKA", quantita=2), RigaRichiesta(codice_biglietto="AUTO", quantita=1, lunghezza_m=4.2)])
    assert sum(r.lordo for r in p.riepilogo_iva) == pytest.approx(p.totale)  # IVA inclusa: non si aggiunge
    for r in p.riepilogo_iva:
        assert r.imponibile + r.imposta == pytest.approx(r.lordo)
        assert r.imponibile == pytest.approx(round(r.lordo / (1 + r.aliquota / 100), 2))


def test_biglietti_vendibili_hanno_iva_della_tratta(b: Biglietteria) -> None:
    v = b.biglietti_vendibili(corsa_futura(b))
    assert v and all(x.prezzo > 0 and x.iva_percentuale in (0, 5, 22) for x in v)
    assert "DCKA" in {x.codice for x in v}
