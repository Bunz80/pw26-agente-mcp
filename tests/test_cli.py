"""Anteprima della conferma: l'operatore vede data, ora, tratta e importo letti dal backend, non solo identificativi."""
from pathlib import Path

import pytest
from mcp import Client

from pw26.backend.servizi import Biglietteria
from pw26.harness.cli import anteprima
from pw26.harness.modello import ChiamataTool
from pw26.mcp_server.server import crea_server
from tests.test_servizi import corsa_prenotabile

pytestmark = pytest.mark.anyio


async def test_anteprima_creazione_mostra_corsa_e_totale(db_base: Path) -> None:
    b = Biglietteria(db_base)
    id_corsa = corsa_prenotabile(b)
    giorno = b._corsa(id_corsa)["partenza_data"]
    c = ChiamataTool("1", "crea_prenotazione", {"id_corsa": id_corsa, "id_cliente": 1,
                                                "righe": [{"codice_biglietto": "DCKA", "quantita": 2}]})
    async with Client(crea_server(db_base)) as client:
        ricerca = await client.call_tool("cerca_corse", {"partenza": "Pozzuoli", "arrivo": "Ischia", "data": giorno})
        letti = [c.text for c in ricerca.content]
        vista = await anteprima(client, c, letti)
        non_vista = await anteprima(client, c, [])
    assert vista[0].startswith("corsa:") and " ore " in vista[0] and "Pozzuoli → Ischia" in vista[0]
    assert "2 ×" in vista[1] and "€ IVA inclusa" in vista[2]
    # id di corsa mai restituito da una ricerca: probabile invenzione del modello, l'operatore deve verificare
    assert "NON presente nelle ricerche" in non_vista[0]


async def test_anteprima_segnala_corsa_inesistente(db_base: Path) -> None:
    c = ChiamataTool("1", "crea_prenotazione", {"id_corsa": 1, "id_cliente": 1, "righe": [{"codice_biglietto": "DCKA", "quantita": 1}]})
    async with Client(crea_server(db_base)) as client:
        righe = await anteprima(client, c)
    assert righe == ["anteprima non disponibile: Corsa 1 inesistente"]


async def test_anteprima_annullamento_mostra_prenotazione(db_base: Path) -> None:
    from tests.test_annullamento import prenotazione_attiva_pagata
    numero = prenotazione_attiva_pagata(db_base)
    async with Client(crea_server(db_base)) as client:
        righe = await anteprima(client, ChiamataTool("1", "annulla_prenotazione", {"numero": numero}))
    assert righe[0].startswith(f"prenotazione: {numero} di ") and righe[1].startswith("corsa:")
