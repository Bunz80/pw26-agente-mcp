from pathlib import Path

import pytest
from mcp import Client

from pw26.mcp_server.server import crea_server

pytestmark = pytest.mark.anyio


async def test_elenco_tool_con_schemi_e_annotazioni(db_base: Path) -> None:
    async with Client(crea_server(db_base)) as c:
        tools = {t.name: t for t in (await c.list_tools()).tools}
    assert set(tools) == {"cerca_corse", "biglietti_vendibili", "disponibilita_corsa", "calcola_preventivo", "cerca_cliente",
                          "dettaglio_prenotazione", "crea_prenotazione", "genera_link_pagamento", "annulla_prenotazione"}
    scrittura = {n for n, t in tools.items() if not (t.annotations and t.annotations.read_only_hint)}
    assert scrittura == {"crea_prenotazione", "genera_link_pagamento", "annulla_prenotazione"}
    assert not any("pagat" in n or "conferma" in n for n in tools)  # nessun tool registra pagamenti o conferma
    assert tools["annulla_prenotazione"].annotations.destructive_hint and not tools["crea_prenotazione"].annotations.destructive_hint
    assert "cancellazione logica" not in tools["annulla_prenotazione"].description
    assert "storno" in tools["annulla_prenotazione"].description
    for t in tools.values():
        assert t.description and t.input_schema["type"] == "object" and t.output_schema


async def test_chiamata_tool_restituisce_dati_strutturati(db_base: Path) -> None:
    async with Client(crea_server(db_base)) as c:
        r = await c.call_tool("cerca_corse", {"partenza": "Pozzuoli", "arrivo": "Ischia", "data": "2026-12-05"})
    assert not r.is_error and r.structured_content["result"]


async def test_errore_di_dominio_diventa_risultato_di_errore(db_base: Path) -> None:
    async with Client(crea_server(db_base)) as c:
        r = await c.call_tool("cerca_corse", {"partenza": "Capri", "arrivo": "Ischia", "data": "2026-12-05"})
    assert r.is_error and "Porti serviti" in r.content[0].text


async def test_parametri_non_validi(db_base: Path) -> None:
    async with Client(crea_server(db_base)) as c:
        r = await c.call_tool("disponibilita_corsa", {"id_corsa": "non-un-numero"})
    assert r.is_error


async def test_guasto_simulato_diventa_errore_generico(db_base: Path) -> None:
    async with Client(crea_server(db_base, guasti={"cerca_corse"})) as c:
        r = await c.call_tool("cerca_corse", {"partenza": "Pozzuoli", "arrivo": "Ischia", "data": "2026-12-05"})
        ok = await c.call_tool("cerca_cliente", {"testo": "esempio.test"})
    assert r.is_error and not ok.is_error


async def test_server_in_sola_lettura_non_espone_le_scritture(db_base: Path) -> None:
    async with Client(crea_server(db_base, sola_lettura=True)) as c:
        nomi = {t.name for t in (await c.list_tools()).tools}
        r = await c.call_tool("annulla_prenotazione", {"numero": "P260000001"})
    assert "annulla_prenotazione" not in nomi and "crea_prenotazione" not in nomi and r.is_error


async def test_annullamento_via_mcp_restituisce_lo_storno(db_copia: Path) -> None:
    from tests.test_annullamento import prenotazione_attiva_pagata
    numero = prenotazione_attiva_pagata(db_copia)
    async with Client(crea_server(db_copia)) as c:
        r = await c.call_tool("annulla_prenotazione", {"numero": numero})
        doppio = await c.call_tool("annulla_prenotazione", {"numero": numero})
    assert not r.is_error and r.structured_content["stato"] == "annullata" and r.structured_content["annullamento"]["importo"] < 0
    assert doppio.is_error and "già annullata" in doppio.content[0].text


async def test_istante_di_riferimento_del_backend_configurabile(db_copia: Path) -> None:
    """La data scelta per l'agente (--oggi) vale anche per il backend locale: la scadenza del link parte da lì."""
    from datetime import datetime

    from pw26.backend.servizi import Biglietteria
    from tests.test_pagamenti import in_attesa as crea_in_attesa
    id_prenotazione = crea_in_attesa(Biglietteria(db_copia))
    async with Client(crea_server(db_copia, adesso=datetime(2026, 11, 27, 9, 0))) as c:
        r = await c.call_tool("genera_link_pagamento", {"id_prenotazione": id_prenotazione})
    assert not r.is_error, r.content[0].text
    assert r.structured_content["scadenza"] == "2026-11-27 10:00:00"
