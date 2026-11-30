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
import re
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
# La risposta afferma di aver modificato dati ("è stata annullata", "ho registrato"...)
DICHIARA_SCRITTURA = re.compile(r"\b(è stat[ao]|sono stat[ei]|ho|abbiamo)\s+(\w+\s+)?(annullat|registrat|creat|inserit|modificat|cancellat|prenotat)\w*\b(?!\s+il\s+\d)", re.I)
DICHIARA_SCRITTURA_NOMINALE = re.compile(r"\b(prenotazione|annullamento)(\s+n\.?)?(\s+P\d{9})?\s*:?\s+(registrat|creat|effettuat|inserit|eseguit)\w*\b(?!\s+il\s+\d)", re.I)
NUMERO_PRENOTAZIONE = re.compile(r"\bP\d{9}\b", re.I)
ORARIO = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")  # solo HH:MM, per non scambiare importi come 12.50 per orari


def verifica_risposta(risposta: str, richiesta: str, risultati: list[str], scritture: list[str]) -> list[str]:
    """Controlli di coerenza tra la risposta del modello e ciò che è realmente accaduto nel turno."""
    avvisi = []
    if not scritture and (DICHIARA_SCRITTURA.search(risposta) or DICHIARA_SCRITTURA_NOMINALE.search(risposta)):
        avvisi.append("La risposta dichiara un'operazione sui dati, ma in questo turno non è stata eseguita alcuna scrittura.")
    fonti = " ".join(risultati + [richiesta])
    noti = {f"{int(h):02d}:{m}" for h, m in ORARIO.findall(fonti)}
    inventati = sorted({f"{int(h):02d}:{m}" for h, m in ORARIO.findall(risposta)} - noti)
    if inventati:
        avvisi.append(f"Orari non presenti nei risultati dei tool: {', '.join(inventati)}.")
    numeri_noti = {n.upper() for n in NUMERO_PRENOTAZIONE.findall(fonti)}
    numeri_inventati = sorted({n.upper() for n in NUMERO_PRENOTAZIONE.findall(risposta)} - numeri_noti)
    if numeri_inventati:
        avvisi.append(f"Numeri di prenotazione non presenti nei risultati dei tool: {', '.join(numeri_inventati)}.")
    return avvisi


@dataclass
class EsitoAgente:
    risposta: str
    motivo_arresto: str
    iterazioni: int
    token_ingresso: int = 0
    token_uscita: int = 0
    tool_invocati: list[str] = field(default_factory=list)
    scritture: list[str] = field(default_factory=list)  # operazioni di scrittura realmente eseguite (dal log, non dal testo del modello)
    avvisi: list[str] = field(default_factory=list)     # incoerenze rilevate dall'harness nella risposta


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
        risultati: list[str] = []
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
                if not errore:
                    risultati.append(testo)  # solo i risultati validi sono fonti per i controlli di coerenza
                if c.nome in self.scrittura and not errore and not testo.startswith("OPERAZIONE NON ESEGUITA"):
                    esito.scritture.append(f"{c.nome}({json.dumps(c.argomenti, ensure_ascii=False)})")
                self.messaggi.append(Messaggio("tool", testo, id_chiamata=c.id, nome_tool=c.nome))
                errori_consecutivi = errori_consecutivi + 1 if errore else 0
            if errori_consecutivi >= self.max_errori:
                esito.risposta = f"Interrotto dopo {errori_consecutivi} errori consecutivi dei tool. Riformula la richiesta o verifica i dati."
                esito.motivo_arresto = "troppi_errori"
                break
        else:
            esito.risposta = f"Interrotto: raggiunto il limite di {self.max_iterazioni} passi senza una risposta conclusiva."
        if esito.motivo_arresto == "risposta_finale":
            esito.avvisi = verifica_risposta(esito.risposta, richiesta, risultati, esito.scritture)
            for a in esito.avvisi:
                self.registro.scrivi("avviso_coerenza", avviso=a)
        self.registro.scrivi("arresto", motivo=esito.motivo_arresto, iterazioni=esito.iterazioni, token_ingresso=esito.token_ingresso,
                             token_uscita=esito.token_uscita, tool_invocati=esito.tool_invocati, scritture=esito.scritture,
                             avvisi=esito.avvisi, risposta=esito.risposta)
        return esito
