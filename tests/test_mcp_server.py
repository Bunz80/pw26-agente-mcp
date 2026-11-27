from pathlib import Path

import pytest
from mcp import Client

from pw26.mcp_server.server import crea_server

pytestmark = pytest.mark.anyio


async def test_elenco_tool_con_schemi_e_annotazioni(db_base: Path) -> None:
    async with Client(crea_server(db_base)) as c:
        tools = {t.name: t for t in (await c.list_tools()).tools}
    assert set(tools) == {"cerca_corse", "disponibilita_corsa", "calcola_preventivo", "cerca_cliente",
                          "dettaglio_prenotazione", "crea_prenotazione", "annulla_prenotazione"}
    scrittura = {n for n, t in tools.items() if t.annotations and t.annotations.destructive_hint}
    assert scrittura == {"crea_prenotazione", "annulla_prenotazione"}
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
