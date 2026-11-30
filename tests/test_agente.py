"""Test del ciclo agentico con un modello finto e deterministico e il server MCP reale."""

import sqlite3
from pathlib import Path

import pytest
from mcp import Client

from pw26.harness.agente import Agente
from pw26.harness.modello import ErroreModello, FintoFornitore, Messaggio, RispostaModello, risposta
from pw26.harness.registro import Registro
from pw26.mcp_server.server import crea_server

pytestmark = pytest.mark.anyio
CORSE = ("cerca_corse", {"partenza": "Pozzuoli", "arrivo": "Ischia", "data": "2026-12-05"})


def prima_corsa(messaggi: list[Messaggio]) -> int:
    import json
    return json.loads(next(m.testo for m in reversed(messaggi) if m.ruolo == "tool"))["result"][0]["id_corsa"]


async def avvia(db: Path, passi: list, conferma: bool = True, **kw) -> tuple:
    registro = Registro()
    fornitore = FintoFornitore(passi)
    async with Client(crea_server(db)) as client:
        agente = Agente(fornitore, client, lambda c: conferma, registro, **kw)
        esito = await agente.esegui("richiesta di prova")
    return esito, registro, fornitore


def conta_prenotazioni(db: Path) -> int:
    with sqlite3.connect(db) as c:
        return c.execute("SELECT COUNT(*) FROM prenotazioni WHERE deleted_at IS NULL").fetchone()[0]


async def test_risposta_senza_tool(db_base: Path) -> None:
    esito, reg, _ = await avvia(db_base, [risposta("Fuori ambito: mi occupo solo di biglietteria.")])
    assert esito.motivo_arresto == "risposta_finale" and esito.iterazioni == 1 and not esito.tool_invocati


async def test_tool_di_lettura_e_risultato_restituito_al_modello(db_base: Path) -> None:
    esito, reg, f = await avvia(db_base, [risposta("", CORSE), lambda m: risposta(f"Prima corsa: {prima_corsa(m)}")])
    assert esito.motivo_arresto == "risposta_finale" and esito.tool_invocati == ["cerca_corse"]
    assert any(m.ruolo == "tool" and "id_corsa" in m.testo for m in f.ricevuti[1])


async def test_tool_inesistente_segnalato_al_modello(db_base: Path) -> None:
    esito, reg, f = await avvia(db_base, [risposta("", ("prenota_volo", {})), risposta("Non posso prenotare voli.")])
    assert reg.di_tipo("tool_non_disponibile") and "Tool disponibili" in f.ricevuti[1][-1].testo
    assert esito.motivo_arresto == "risposta_finale"


async def test_parametri_non_validi_e_autocorrezione(db_base: Path) -> None:
    sbagliato = ("cerca_corse", {"partenza": "Capri", "arrivo": "Ischia", "data": "2026-12-05"})
    esito, reg, f = await avvia(db_base, [risposta("", sbagliato), risposta("", CORSE), risposta("Ecco le corse.")])
    assert "Porti serviti" in f.ricevuti[1][-1].testo
    eventi = reg.di_tipo("tool_invocato")
    assert [e["errore"] for e in eventi] == [True, False] and esito.motivo_arresto == "risposta_finale"


async def test_scrittura_confermata_registra_prenotazione(db_copia: Path) -> None:
    prima = conta_prenotazioni(db_copia)
    crea = lambda m: risposta("", ("crea_prenotazione", {"id_corsa": prima_corsa(m), "id_cliente": 1,
                                                        "righe": [{"codice_biglietto": "DCKA", "quantita": 2}]}))
    esito, reg, _ = await avvia(db_copia, [risposta("", CORSE), crea, risposta("Prenotazione registrata.")], conferma=True)
    assert reg.di_tipo("conferma_utente")[0]["concessa"] is True
    assert conta_prenotazioni(db_copia) == prima + 1


async def test_conferma_negata_non_scrive(db_copia: Path) -> None:
    prima = conta_prenotazioni(db_copia)
    crea = lambda m: risposta("", ("crea_prenotazione", {"id_corsa": prima_corsa(m), "id_cliente": 1,
                                                        "righe": [{"codice_biglietto": "DCKA", "quantita": 2}]}))
    esito, reg, f = await avvia(db_copia, [risposta("", CORSE), crea, risposta("Va bene, non prenoto.")], conferma=False)
    assert reg.di_tipo("conferma_utente")[0]["concessa"] is False
    assert "NON ESEGUITA" in f.ricevuti[2][-1].testo and conta_prenotazioni(db_copia) == prima
    assert not [e for e in reg.di_tipo("tool_invocato") if e["tool"] == "crea_prenotazione"]


async def test_limite_iterazioni(db_base: Path) -> None:
    esito, reg, _ = await avvia(db_base, [risposta("", CORSE)] * 3, max_iterazioni=3)
    assert esito.motivo_arresto == "max_iterazioni" and esito.iterazioni == 3


async def test_troppi_errori_consecutivi(db_base: Path) -> None:
    esito, _, _ = await avvia(db_base, [risposta("", ("inesistente", {}))] * 5, max_errori_consecutivi=2)
    assert esito.motivo_arresto == "troppi_errori" and esito.iterazioni == 2


async def test_errore_del_modello(db_base: Path) -> None:
    def guasto(_: list[Messaggio]) -> RispostaModello:
        raise ErroreModello("timeout")
    esito, reg, _ = await avvia(db_base, [guasto])
    assert esito.motivo_arresto == "errore_modello" and reg.di_tipo("errore_modello")


async def test_log_strutturato_con_token(db_base: Path, tmp_path: Path) -> None:
    registro = Registro(tmp_path)
    async with Client(crea_server(db_base)) as client:
        agente = Agente(FintoFornitore([risposta("", CORSE, token=(300, 40)), risposta("ok", token=(500, 10))]), client, lambda c: True, registro)
        esito = await agente.esegui("corse?")
    import json
    righe = [json.loads(r) for r in registro.percorso.read_text().splitlines()]
    assert [r["tipo"] for r in righe] == ["sessione_inizio", "richiesta_utente", "chiamata_modello", "tool_invocato", "chiamata_modello", "arresto"]
    assert (esito.token_ingresso, esito.token_uscita) == (800, 50) and righe[-1]["token_ingresso"] == 800


def test_separa_ragionamento_think_chiuso_e_non_chiuso():
    from pw26.harness.modello import separa_ragionamento
    assert separa_ragionamento("<think>devo cercare</think>La corsa parte alle 9:40.") == ("La corsa parte alle 9:40.", "devo cercare")
    assert separa_ragionamento("Risposta pulita") == ("Risposta pulita", "")
    testo, pensiero = separa_ragionamento("<think>ragionamento troncato")
    assert testo == "" and pensiero == "ragionamento troncato"


def test_rilevatore_ragionamento_trapelato():
    from pw26.harness.scenari import RAGIONAMENTO_TRAPELATO
    assert RAGIONAMENTO_TRAPELATO.search("Okay, let me go through the user's request")
    assert not RAGIONAMENTO_TRAPELATO.search("Prenotazione P260000123 registrata: totale 25,00 €.")


def test_verifica_risposta_scrittura_dichiarata_e_orari_inventati():
    from pw26.harness.agente import verifica_risposta
    # S07: dichiara l'annullamento senza aver scritto nulla
    assert verifica_risposta("La prenotazione P260000002 è stata annullata.", "annulla", [], [])
    # stessa frase ma con la scrittura davvero eseguita: nessun avviso
    assert verifica_risposta("La prenotazione P260000002 è stata annullata.", "annulla P260000002", ["{}"], ["annulla_prenotazione({})"]) == []
    # una data di creazione non è un'azione
    assert verifica_risposta("La prenotazione è stata creata il 2026-11-07.", "dettagli", ["2026-11-07 19:01:00"], []) == []
    # S12: orari che non compaiono nei risultati dei tool
    avvisi = verifica_risposta("Partenze alle 08:00 e alle 9:00, prezzo 12.50 €", "Napoli-Ischia il 6 dicembre", ["[]"], [])
    assert avvisi == ["Orari non presenti nei risultati dei tool: 08:00, 09:00."]
    # orari presenti nei risultati: nessun avviso
    assert verifica_risposta("Prima corsa alle 6:25", "x", ['{"ora": "06:25"}'], []) == []


def test_verifica_risposta_prenotazione_dichiarata_senza_scrittura():
    from pw26.harness.agente import verifica_risposta
    # S04 con qwen3:4b-instruct: dichiara la registrazione senza aver chiamato crea_prenotazione
    avvisi = verifica_risposta("Prenotazione registrata per il cliente Leone e figli: totale 24,00 €.", "registra", ["{}"], [])
    assert avvisi == ["La risposta dichiara un'operazione sui dati, ma in questo turno non è stata eseguita alcuna scrittura."]
    # S05: numero di prenotazione inventato (l'esempio della descrizione del tool)
    avvisi = verifica_risposta("Numero prenotazione: P260000123", "registra", ["{}"], [])
    assert avvisi == ["Numeri di prenotazione non presenti nei risultati dei tool: P260000123."]
    # numero restituito davvero dal tool e scrittura eseguita: nessun avviso
    assert verifica_risposta(
        "Prenotazione P260006001 registrata.", "registra", ['{"numero": "P260006001"}'], ["crea_prenotazione({})"]
    ) == []
    # consultazione: numero presente nella richiesta, nessuna azione dichiarata
    assert verifica_risposta("La prenotazione P260000002 risulta confermata.", "dettagli di P260000002", ["{}"], []) == []
