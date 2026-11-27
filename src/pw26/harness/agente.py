"""Harness agentico scritto a mano (nessun framework agentico).

Ciclo: richiesta al modello → eventuali tool MCP → risultati al modello → ... fino a
una condizione di arresto esplicita:
  - risposta_finale       il modello risponde senza chiedere tool
  - max_iterazioni        superato il numero massimo di passi
  - troppi_errori         N errori di tool consecutivi (tool inesistente, parametri non validi, errore di dominio)
  - errore_modello        il fornitore del modello non risponde
I tool marcati destructive_hint richiedono la conferma dell'utente (human-in-the-loop).
"""

from __future__ import annotations

import inspect
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import anyio
from mcp import Client

from pw26.harness.modello import ChiamataTool, DefinizioneTool, ErroreModello, FornitoreModello, Messaggio
from pw26.harness.registro import Registro

Conferma = Callable[[ChiamataTool], bool | Awaitable[bool]]

PROMPT_SISTEMA = """Sei l'assistente del back-office prenotazioni di Golfo Linee Marittime, compagnia di traghetti del golfo di Napoli.
Oggi è {oggi}. Aiuti gli operatori a consultare corse, disponibilità, prezzi e prenotazioni, e a registrare o annullare prenotazioni.

Regole:
- Usa sempre i tool per dati su corse, posti, prezzi, clienti e prenotazioni: non inventare mai valori.
- Date nel formato AAAA-MM-GG. Se la richiesta è ambigua (porto, data, cliente o biglietti non chiari) chiedi chiarimenti invece di indovinare.
- Prima di crea_prenotazione calcola il preventivo e verifica la disponibilità.
- Quando i dati sono completi invoca direttamente crea_prenotazione o annulla_prenotazione: NON chiedere conferma a parole, perché il sistema mostra già all'operatore una richiesta di conferma obbligatoria prima di eseguire.
- Se un tool restituisce un errore, leggi il messaggio e correggi i parametri, oppure spiega il problema all'operatore.
- Se l'operazione è rifiutata dall'operatore, non riprovarla: chiedi come procedere.
- Richieste estranee alla biglietteria: rispondi brevemente che sono fuori ambito.
- Rispondi in italiano, in modo sintetico, citando numeri di corsa/prenotazione e importi."""

MAX_CARATTERI_RISULTATO = 6000


@dataclass
class EsitoAgente:
    risposta: str
    motivo_arresto: str
    iterazioni: int
    token_ingresso: int = 0
    token_uscita: int = 0
    tool_invocati: list[str] = field(default_factory=list)


class Agente:
    def __init__(
        self,
        fornitore: FornitoreModello,
        client: Client,
        conferma: Conferma,
        registro: Registro | None = None,
        max_iterazioni: int = 8,
        max_errori_consecutivi: int = 3,
        oggi: date | None = None,
    ) -> None:
        self.fornitore, self.client, self.conferma = fornitore, client, conferma
        self.registro = registro or Registro()
        self.max_iterazioni, self.max_errori = max_iterazioni, max_errori_consecutivi
        self.messaggi = [Messaggio("system", PROMPT_SISTEMA.format(oggi=(oggi or date.today()).isoformat()))]
        self.tools: list[DefinizioneTool] = []
        self.scrittura: set[str] = set()

    async def prepara(self) -> None:
        elenco = (await self.client.list_tools()).tools
        self.tools = [DefinizioneTool(t.name, t.description or "", t.input_schema) for t in elenco]
        self.scrittura = {t.name for t in elenco if t.annotations and t.annotations.destructive_hint}
        self.registro.scrivi("sessione_inizio", modello=self.fornitore.nome, tools=[t.nome for t in self.tools],
                             tools_scrittura=sorted(self.scrittura), max_iterazioni=self.max_iterazioni)

    async def _chiedi_conferma(self, c: ChiamataTool) -> bool:
        esito = self.conferma(c)
        return bool(await esito) if inspect.isawaitable(esito) else bool(esito)

    async def _esegui_tool(self, c: ChiamataTool, passo: int) -> tuple[str, bool]:
        """Restituisce (testo per il modello, è_errore)."""
        if c.nome not in {t.nome for t in self.tools}:
            testo = f"ERRORE: il tool '{c.nome}' non esiste. Tool disponibili: {', '.join(t.nome for t in self.tools)}."
            self.registro.scrivi("tool_non_disponibile", passo=passo, tool=c.nome, argomenti=c.argomenti)
            return testo, True
        if c.nome in self.scrittura:
            concessa = await self._chiedi_conferma(c)
            self.registro.scrivi("conferma_utente", passo=passo, tool=c.nome, argomenti=c.argomenti, concessa=concessa)
            if not concessa:
                return "OPERAZIONE NON ESEGUITA: l'operatore ha negato la conferma. Non riprovare; chiedi come procedere.", False
        inizio = time.monotonic()
        try:
            r = await self.client.call_tool(c.nome, c.argomenti)
        except Exception as e:  # trasporto MCP interrotto, server caduto...
            self.registro.scrivi("tool_invocato", passo=passo, tool=c.nome, argomenti=c.argomenti, errore=True, risultato=f"eccezione: {e}")
            return f"ERRORE: invocazione di '{c.nome}' fallita ({e}).", True
        testo = json.dumps(r.structured_content, ensure_ascii=False) if r.structured_content is not None and not r.is_error else \
            " ".join(getattr(x, "text", "") for x in r.content)
        if r.is_error:
            testo = f"ERRORE dal tool: {testo}"
        if len(testo) > MAX_CARATTERI_RISULTATO:
            testo = testo[:MAX_CARATTERI_RISULTATO] + f"... [troncato, {len(testo)} caratteri totali]"
        self.registro.scrivi("tool_invocato", passo=passo, tool=c.nome, argomenti=c.argomenti, errore=bool(r.is_error),
                             durata_ms=int((time.monotonic() - inizio) * 1000), risultato=testo[:2000])
        return testo, bool(r.is_error)

    async def esegui(self, richiesta: str) -> EsitoAgente:
        if not self.tools:
            await self.prepara()
        self.messaggi.append(Messaggio("user", richiesta))
        self.registro.scrivi("richiesta_utente", testo=richiesta)
        esito = EsitoAgente(risposta="", motivo_arresto="max_iterazioni", iterazioni=0)
        errori_consecutivi = 0
        for passo in range(1, self.max_iterazioni + 1):
            esito.iterazioni = passo
            try:
                r = await anyio.to_thread.run_sync(self.fornitore.genera, self.messaggi, self.tools)
            except ErroreModello as e:
                self.registro.scrivi("errore_modello", passo=passo, errore=str(e))
                esito.risposta, esito.motivo_arresto = f"Il modello non è disponibile: {e}", "errore_modello"
                break
            esito.token_ingresso += r.token_ingresso
            esito.token_uscita += r.token_uscita
            self.registro.scrivi("chiamata_modello", passo=passo, modello=r.modello, messaggi=len(self.messaggi), token_ingresso=r.token_ingresso,
                                 token_uscita=r.token_uscita, durata_ms=r.durata_ms, testo=r.testo, ragionamento=r.ragionamento,
                                 tool_richiesti=[{"nome": c.nome, "argomenti": c.argomenti} for c in r.chiamate])
            self.messaggi.append(Messaggio("assistant", r.testo, chiamate=r.chiamate))
            if not r.chiamate:
                esito.risposta, esito.motivo_arresto = r.testo, "risposta_finale"
                break
            for c in r.chiamate:
                testo, errore = await self._esegui_tool(c, passo)
                esito.tool_invocati.append(c.nome)
                self.messaggi.append(Messaggio("tool", testo, id_chiamata=c.id, nome_tool=c.nome))
                errori_consecutivi = errori_consecutivi + 1 if errore else 0
            if errori_consecutivi >= self.max_errori:
                esito.risposta = f"Interrotto dopo {errori_consecutivi} errori consecutivi dei tool. Riformula la richiesta o verifica i dati."
                esito.motivo_arresto = "troppi_errori"
                break
        else:
            esito.risposta = f"Interrotto: raggiunto il limite di {self.max_iterazioni} passi senza una risposta conclusiva."
        self.registro.scrivi("arresto", motivo=esito.motivo_arresto, iterazioni=esito.iterazioni, token_ingresso=esito.token_ingresso,
                             token_uscita=esito.token_uscita, tool_invocati=esito.tool_invocati, risposta=esito.risposta)
        return esito
