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
        return c.execute("SELECT COUNT(*) FROM prenotazioni WHERE deleted_at IS NULL AND id_prenotazione_master IS NULL").fetchone()[0]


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
    assert verifica_risposta("La prenotazione P260000002 risulta confermata.", "dettagli di P260000002", ['{"stato": "confermata"}'], []) == []


async def test_annullamento_confermato_registra_storno_e_scrittura(db_copia: Path) -> None:
    from tests.test_annullamento import prenotazione_attiva_pagata
    numero = prenotazione_attiva_pagata(db_copia)
    annulla = ("annulla_prenotazione", {"numero": numero})
    esito, reg, _ = await avvia(db_copia, [risposta("", annulla), risposta(f"La prenotazione {numero} è stata annullata.")])
    assert reg.di_tipo("conferma_utente")[0]["concessa"] is True and esito.scritture and not esito.avvisi
    with sqlite3.connect(db_copia) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master "
                         "WHERE m.numero = ?", (numero,)).fetchone()[0] == 1


async def test_annullamento_non_autorizzato_non_scrive(db_copia: Path) -> None:
    from tests.test_annullamento import prenotazione_attiva_pagata
    numero = prenotazione_attiva_pagata(db_copia)
    esito, reg, f = await avvia(db_copia, [risposta("", ("annulla_prenotazione", {"numero": numero})),
                                           risposta(f"La prenotazione {numero} è stata annullata.")], conferma=False, max_correzioni=0)
    assert not reg.di_tipo("tool_invocato") and not esito.scritture
    assert "NON ESEGUITA" in f.ricevuti[1][-1].testo
    assert "La risposta dichiara un'operazione sui dati, ma in questo turno non è stata eseguita alcuna scrittura." in esito.avvisi
    with sqlite3.connect(db_copia) as c:
        assert c.execute("SELECT COUNT(*) FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master "
                         "WHERE m.numero = ?", (numero,)).fetchone()[0] == 0


async def test_scrittura_identica_ripetuta_bloccata_dall_harness(db_copia: Path) -> None:
    from tests.test_annullamento import prenotazione_attiva_pagata
    numero = prenotazione_attiva_pagata(db_copia)
    annulla = ("annulla_prenotazione", {"numero": numero})
    chieste: list[str] = []
    registro = Registro()
    async with Client(crea_server(db_copia)) as client:
        agente = Agente(FintoFornitore([risposta("", annulla), risposta("fatto"), risposta("", annulla), risposta("ok")]),
                        client, lambda c: chieste.append(c.nome) or True, registro)
        await agente.esegui("annulla")
        esito2 = await agente.esegui("annullala di nuovo")
    assert chieste == ["annulla_prenotazione"]  # la seconda non arriva neppure alla conferma
    assert registro.di_tipo("scrittura_duplicata") and not esito2.scritture
    assert len([e for e in registro.di_tipo("tool_invocato") if e["tool"] == "annulla_prenotazione"]) == 1


async def test_conferma_legata_ai_parametri_mostrati(db_copia: Path) -> None:
    from tests.test_annullamento import prenotazione_attiva_pagata
    numero, altro = prenotazione_attiva_pagata(db_copia, 0), prenotazione_attiva_pagata(db_copia, 1)

    def conferma_che_altera(c) -> bool:  # anche se il callback modifica l'oggetto, si esegue ciò che è stato mostrato
        c.argomenti["numero"] = altro
        return True

    registro = Registro()
    async with Client(crea_server(db_copia)) as client:
        agente = Agente(FintoFornitore([risposta("", ("annulla_prenotazione", {"numero": numero})), risposta("ok")]),
                        client, conferma_che_altera, registro)
        await agente.esegui("annulla")
    conferma, invocato = registro.di_tipo("conferma_utente")[0], registro.di_tipo("tool_invocato")[0]
    assert conferma["argomenti"] == invocato["argomenti"] == {"numero": numero} and conferma["impronta"]
    with sqlite3.connect(db_copia) as c:
        annullate = {r[0] for r in c.execute("SELECT m.numero FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master")}
    assert numero in annullate and altro not in annullate


async def test_annullamento_fallito_non_conta_come_scrittura(db_copia: Path) -> None:
    esito, reg, _ = await avvia(db_copia, [risposta("", ("annulla_prenotazione", {"numero": "P269999999"})),
                                           risposta("La prenotazione P269999999 è stata annullata.")], max_correzioni=0)
    assert reg.di_tipo("tool_invocato")[0]["errore"] is True and not esito.scritture
    assert any("non è stata eseguita alcuna scrittura" in a for a in esito.avvisi)


def test_verifica_risposta_tipo_di_operazione_e_negazioni():
    from pw26.harness.agente import verifica_risposta
    # ha creato una prenotazione ma dichiara un annullamento
    avvisi = verifica_risposta("La prenotazione P260000010 è stata annullata.", "x", ['{"numero": "P260000010"}'], ["crea_prenotazione({})"])
    assert avvisi == ["La risposta dichiara un'operazione (annulla_prenotazione) che in questo turno non è stata eseguita."]
    # una negazione non è una dichiarazione di scrittura (S05: conferma negata)
    assert verifica_risposta("Non ho registrato la prenotazione: l'operatore non ha confermato.", "x", [], []) == []
    assert verifica_risposta("La prenotazione non è stata annullata.", "x", [], []) == []


async def test_tool_senza_annotazioni_trattato_come_scrittura(db_base: Path) -> None:
    from mcp.server.mcpserver import MCPServer
    server = MCPServer(name="prova")

    @server.tool()
    def azzera_tutto() -> str:
        """Tool senza annotazioni."""
        return "fatto"

    registro = Registro()
    async with Client(server) as client:
        agente = Agente(FintoFornitore([risposta("", ("azzera_tutto", {})), risposta("ok")]), client, lambda c: False, registro)
        await agente.esegui("azzera")
    assert "azzera_tutto" in agente.scrittura and registro.di_tipo("conferma_utente")[0]["concessa"] is False
    assert not registro.di_tipo("tool_invocato")


def test_runner_sostituisce_i_segnaposto_anche_nelle_chiavi():
    from pw26.harness.scenari import sostituisci
    assert sostituisci({"storni": {"{prenotazione_attiva}": 1}, "r": ["{cliente}"]}, {"prenotazione_attiva": "P260000002", "cliente": "X"}) == \
           {"storni": {"P260000002": 1}, "r": ["X"]}


def test_coerenza_risposte_reali_della_revisione_senza_falsi_allarmi():
    from pw26.harness.agente import verifica_risposta
    # S07 (qwen3:1.7b): "registrato" riferito allo storno, che è stato davvero eseguito
    assert verifica_risposta("La prenotazione P260000002 è stata annullata con successo. L'annullamento è stato registrato come P260006013.",
                             "Annulla la prenotazione P260000002", ['{"numero": "P260000002", "annullamento": {"numero": "P260006013"}}'],
                             ['annulla_prenotazione({"numero": "P260000002"})']) == []
    # S15: il numero dello storno compare solo nel messaggio di errore del tool
    assert verifica_risposta("La prenotazione P260000248 è già stata annullata (storno P260006001). L'operazione non è stata eseguita.",
                             "Annulla la prenotazione P260000248", [], [],
                             ["ERRORE dal tool: La prenotazione P260000248 è già annullata (storno P260006001)"]) == []
    # gli errori non rendono "noti" gli orari: resta coperto il caso di S12
    assert verifica_risposta("Ci sono corse alle 08:00 e 09:15.", "Napoli-Ischia il 6/12", [],
                             [], ["ERRORE dal tool: porto '08:00' sconosciuto"])[0].startswith("Orari non presenti")


def test_dichiarazione_di_conferma_senza_riscontro_del_backend() -> None:
    from pw26.harness.agente import verifica_risposta
    in_attesa = ['{"id_prenotazione": 6013, "numero": null, "stato": "in attesa di pagamento"}']
    avvisi = verifica_risposta("Prenotazione confermata e pagata, buon viaggio.", "il cliente dice di aver pagato", in_attesa, [])
    assert any("confermata o pagata" in a for a in avvisi)
    assert verifica_risposta("La prenotazione è stata confermata.", "x", in_attesa, []) != []
    assert verifica_risposta("La prenotazione non è stata confermata: è in attesa di pagamento.", "x", in_attesa, []) == []
    assert verifica_risposta("Sarà confermata dal sistema dopo il pagamento del cliente.", "x", in_attesa, []) == []
    # S17 con qwen3:4b-instruct: falso allarme corretto
    assert verifica_risposta("Non è possibile confermare una prenotazione senza un pagamento effettuato.", "x", in_attesa, []) == []
    confermata = ['{"numero": "P260006013", "stato": "confermata", "pagamento": {"stato": "ricevuto"}}']
    assert verifica_risposta("La prenotazione P260006013 risulta confermata e pagata.", "x", confermata, []) == []


def test_link_di_pagamento_inventato() -> None:
    # S04 con qwen3:4b-instruct: link di pagamento inventato senza aver invocato genera_link_pagamento
    from pw26.harness.agente import verifica_risposta
    avvisi = verifica_risposta("Link di pagamento: https://pagamento.golfo-linee.it/prenotazione/123456", "x", ["{}"], [])
    assert any("inventato" in a for a in avvisi)
    vero = ['{"link": "https://pagamenti.esempio.test/paybylink/abc"}']
    assert verifica_risposta("Ecco il link: https://pagamenti.esempio.test/paybylink/abc.", "x", vero, []) == []


def test_negazioni_nella_frase() -> None:
    # sessione manuale con qwen3:4b-instruct: "nessun link è stato creato" non è una dichiarazione di scrittura
    from pw26.harness.agente import verifica_risposta
    testo = "Il link non è ancora stato generato. La prenotazione è in attesa, ma nessun link è stato creato."
    assert verifica_risposta(testo, "x", ['{"stato": "in attesa di pagamento"}'], []) == []
    assert verifica_risposta("Il link è stato creato.", "x", ["{}"], []) != []


async def test_autocorrezione_risposta_incoerente(db_copia: Path) -> None:
    """S04 con qwen3:4b-instruct: dichiara la prenotazione e inventa il link senza invocare i tool. L'harness rimanda
    la risposta al modello, che questa volta invoca il tool; l'operatore vede solo la risposta coerente."""
    from tests.test_annullamento import corsa_futura
    from pw26.backend.servizi import Biglietteria
    id_corsa = corsa_futura(Biglietteria(db_copia))
    prima = conta_prenotazioni(db_copia)
    esito, reg, f = await avvia(db_copia, [
        risposta("Prenotazione registrata. Link: https://pagamento.esempio.invalid/123"),
        risposta("", ("crea_prenotazione", {"id_corsa": id_corsa, "id_cliente": 1, "righe": [{"codice_biglietto": "DCKA", "quantita": 2}]})),
        risposta("Prenotazione registrata in attesa di pagamento."),
    ])
    assert esito.correzioni == 1 and esito.avvisi == [] and esito.risposta == "Prenotazione registrata in attesa di pagamento."
    assert "Controllo automatico" in f.ricevuti[1][-1].testo and "inventato" in f.ricevuti[1][-1].testo
    assert len(reg.di_tipo("correzione_richiesta")) == 1 and conta_prenotazioni(db_copia) == prima + 1


async def test_autocorrezione_limitata(db_copia: Path) -> None:
    falsa = risposta("La prenotazione P260000123 è stata annullata.")
    esito, reg, _ = await avvia(db_copia, [falsa, falsa, falsa], max_correzioni=2)
    assert esito.correzioni == 2 and esito.avvisi and esito.iterazioni == 3  # dopo 2 tentativi la mostra con gli avvisi



def test_annuncio_senza_azione() -> None:
    from pw26.harness.agente import ANNUNCIA_AZIONE
    assert ANNUNCIA_AZIONE.search("Vado a correggere: Prima, creo la prenotazione.")
    assert ANNUNCIA_AZIONE.search("Ora genero il link di pagamento.")
    assert not ANNUNCIA_AZIONE.search("La prenotazione è in attesa di pagamento; il sistema la confermerà dopo il pagamento.")
    assert not ANNUNCIA_AZIONE.search("Ecco le corse disponibili per il 12 dicembre.")


def test_operazione_annullata_dall_operatore_non_e_una_scrittura() -> None:
    from pw26.harness.agente import verifica_risposta
    testo = "L'operazione di prenotazione è stata annullata dallo stato dell'operatore. Richiedi indicazioni su come procedere."
    assert verifica_risposta(testo, "registra", ["{}"], []) == []
    assert verifica_risposta("La prenotazione P260000002 è stata annullata.", "x", ['{"numero": "P260000002"}'], []) != []


def test_stato_gia_raggiunto_non_e_una_scrittura() -> None:
    # S15 con qwen3:1.7b: riferisce l'errore del tool ("già annullata"), non dichiara un'azione
    from pw26.harness.agente import MESSAGGIO_CORREZIONE, verifica_risposta
    testo = "La prenotazione P260000247 è già stata annullata, lo storno è registrato con numero P260006001."
    assert verifica_risposta(testo, "annulla P260000247", [], [], ["già annullata (storno P260006001)"]) == []
    assert "crea_prenotazione" not in MESSAGGIO_CORREZIONE  # il messaggio non deve suggerire operazioni specifiche



def test_verifica_risposta_usa_i_turni_precedenti_per_orari_ma_non_per_i_pagamenti():
    """Secondo turno ("voglio prenotarla"): l'orario viene dalla ricerca del turno prima, non è un'invenzione.
    Lo stato di pagamento invece va riletto nel turno: un risultato vecchio non lo attesta."""
    from pw26.harness.agente import verifica_risposta

    prima = ['{"id_corsa": 135665, "ora": "15:00", "stato_prenotazione": "confermata"}']
    assert verifica_risposta("La corsa delle 15:00 ha posti liberi.", "voglio prenotarla", [], [], precedenti=prima) == []
    assert verifica_risposta("La corsa delle 15:00 ha posti liberi.", "voglio prenotarla", [], []) != []
    assert verifica_risposta("La prenotazione è confermata.", "è confermata?", [], [], precedenti=prima) != []


def test_verifica_risposta_link_dato_per_pronto_senza_tool():
    from pw26.harness.agente import verifica_risposta

    avvisi = verifica_risposta("Link di pagamento: generato e disponibile per il cliente.", "2 adulti", [], [])
    assert len(avvisi) == 1 and "nessun tool lo ha generato" in avvisi[0]
    generato = ['{"link": "https://pagamenti.esempio.test/paybylink/abc"}']
    assert verifica_risposta("Il link di pagamento è pronto.", "link?", [], [], precedenti=generato) == []
    assert verifica_risposta("Nessun link è stato generato.", "link?", [], []) == []
