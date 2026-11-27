"""Livello di astrazione dal fornitore del modello linguistico.

L'harness conosce solo `FornitoreModello.genera()`: cambiare modello o fornitore
(Ollama in locale, un servizio OpenAI-compatibile con piano gratuito, un finto
modello per i test) non richiede modifiche al resto del codice.
"""

from __future__ import annotations

import json
import os
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class ChiamataTool:
    id: str
    nome: str
    argomenti: dict[str, Any]


@dataclass
class Messaggio:
    ruolo: str  # system | user | assistant | tool
    testo: str = ""
    chiamate: list[ChiamataTool] = field(default_factory=list)
    id_chiamata: str | None = None  # per ruolo == "tool"
    nome_tool: str | None = None


@dataclass
class DefinizioneTool:
    nome: str
    descrizione: str
    schema: dict[str, Any]


@dataclass
class RispostaModello:
    testo: str
    chiamate: list[ChiamataTool]
    token_ingresso: int
    token_uscita: int
    durata_ms: int
    modello: str
    ragionamento: str = ""  # catena di ragionamento separata dal fornitore: va nel log, mai all'operatore


class ErroreModello(Exception):
    """Il fornitore non ha risposto o ha risposto in modo non interpretabile."""


class FornitoreModello(ABC):
    nome: str

    @abstractmethod
    def genera(self, messaggi: list[Messaggio], tools: list[DefinizioneTool]) -> RispostaModello: ...


def _tools_formato_openai(tools: list[DefinizioneTool]) -> list[dict[str, Any]]:
    return [{"type": "function", "function": {"name": t.nome, "description": t.descrizione, "parameters": t.schema}} for t in tools]


_THINK = re.compile(r"<think>.*?(</think>|$)", re.S | re.I)


def separa_ragionamento(testo: str) -> tuple[str, str]:
    """Toglie dal testo i blocchi <think>...</think> (anche non chiusi) e li restituisce a parte."""
    blocchi = [m.group(0) for m in _THINK.finditer(testo or "")]
    pulito = _THINK.sub("", testo or "").strip()
    return pulito, "\n".join(re.sub(r"</?think>", "", b, flags=re.I).strip() for b in blocchi)


def _argomenti(valore: Any) -> dict[str, Any]:
    if isinstance(valore, dict):
        return valore
    try:
        dati = json.loads(valore or "{}")
    except json.JSONDecodeError as e:
        raise ErroreModello(f"Argomenti del tool non in formato JSON: {valore!r}") from e
    return dati if isinstance(dati, dict) else {}


class OllamaFornitore(FornitoreModello):
    """Modello eseguito in locale tramite l'API /api/chat di Ollama."""

    def __init__(self, modello: str = "qwen3:8b", url: str = "http://127.0.0.1:11434", timeout: float = 300, temperatura: float = 0.0,
                 contesto: int = 8192, mantieni: str = "2m", pensa: bool = False) -> None:
        """contesto: finestra in token (limita la RAM); mantieni: per quanto il modello resta in memoria dopo l'uso;
        pensa: abilita il ragionamento dei modelli 'thinking' (Ollama lo restituisce separato dal testo)."""
        self.modello, self.url, self.temperatura, self.contesto, self.mantieni = modello, url.rstrip("/"), temperatura, contesto, mantieni
        self.pensa = pensa
        self.nome = f"ollama:{modello}"
        self.http = httpx.Client(timeout=timeout)

    def _messaggio(self, m: Messaggio) -> dict[str, Any]:
        d: dict[str, Any] = {"role": m.ruolo, "content": m.testo}
        if m.chiamate:
            d["tool_calls"] = [{"function": {"name": c.nome, "arguments": c.argomenti}} for c in m.chiamate]
        if m.ruolo == "tool":
            d["tool_name"] = m.nome_tool
        return d

    def genera(self, messaggi: list[Messaggio], tools: list[DefinizioneTool]) -> RispostaModello:
        inizio = time.monotonic()
        corpo = {"model": self.modello, "messages": [self._messaggio(m) for m in messaggi], "tools": _tools_formato_openai(tools),
                 "stream": False, "think": self.pensa, "keep_alive": self.mantieni,
                 "options": {"temperature": self.temperatura, "num_ctx": self.contesto}}
        try:
            r = self.http.post(f"{self.url}/api/chat", json=corpo)
            r.raise_for_status()
            dati = r.json()
        except (httpx.HTTPError, ValueError) as e:
            raise ErroreModello(f"Ollama non raggiungibile o risposta non valida: {e}") from e
        msg = dati.get("message", {})
        chiamate = [ChiamataTool(id=f"c{i}", nome=c["function"]["name"], argomenti=_argomenti(c["function"].get("arguments")))
                    for i, c in enumerate(msg.get("tool_calls") or [])]
        testo, pensiero = separa_ragionamento(msg.get("content", ""))
        pensiero = "\n".join(x for x in (msg.get("thinking") or "", pensiero) if x)
        return RispostaModello(testo=testo, chiamate=chiamate, token_ingresso=dati.get("prompt_eval_count", 0),
                               token_uscita=dati.get("eval_count", 0), durata_ms=int((time.monotonic() - inizio) * 1000), modello=self.nome,
                               ragionamento=pensiero)


class OpenAICompatibileFornitore(FornitoreModello):
    """Qualsiasi servizio con API /v1/chat/completions (Groq, OpenRouter, Gemini, vLLM, LM Studio...)."""

    def __init__(self, modello: str, url: str, chiave: str | None = None, timeout: float = 120, temperatura: float = 0.0) -> None:
        self.modello, self.url, self.temperatura = modello, url.rstrip("/"), temperatura
        self.nome = f"openai-compat:{modello}"
        self.http = httpx.Client(timeout=timeout, headers={"Authorization": f"Bearer {chiave}"} if chiave else {})

    def _messaggio(self, m: Messaggio) -> dict[str, Any]:
        if m.ruolo == "tool":
            return {"role": "tool", "tool_call_id": m.id_chiamata, "content": m.testo}
        d: dict[str, Any] = {"role": m.ruolo, "content": m.testo}
        if m.chiamate:
            d["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.nome, "arguments": json.dumps(c.argomenti)}} for c in m.chiamate]
        return d

    def genera(self, messaggi: list[Messaggio], tools: list[DefinizioneTool]) -> RispostaModello:
        inizio = time.monotonic()
        corpo = {"model": self.modello, "messages": [self._messaggio(m) for m in messaggi], "tools": _tools_formato_openai(tools), "temperature": self.temperatura}
        try:
            r = self.http.post(f"{self.url}/chat/completions", json=corpo)
            r.raise_for_status()
            dati = r.json()
            msg = dati["choices"][0]["message"]
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as e:
            raise ErroreModello(f"Servizio {self.url} non raggiungibile o risposta non valida: {e}") from e
        chiamate = [ChiamataTool(id=c.get("id", f"c{i}"), nome=c["function"]["name"], argomenti=_argomenti(c["function"].get("arguments")))
                    for i, c in enumerate(msg.get("tool_calls") or [])]
        uso = dati.get("usage") or {}
        testo, pensiero = separa_ragionamento(msg.get("content") or "")
        pensiero = "\n".join(x for x in (msg.get("reasoning") or msg.get("reasoning_content") or "", pensiero) if x)
        return RispostaModello(testo=testo, chiamate=chiamate, token_ingresso=uso.get("prompt_tokens", 0),
                               token_uscita=uso.get("completion_tokens", 0), durata_ms=int((time.monotonic() - inizio) * 1000), modello=self.nome,
                               ragionamento=pensiero)


class FintoFornitore(FornitoreModello):
    """Modello scriptato e deterministico per i test: ogni passo è una funzione dei messaggi ricevuti."""

    nome = "finto"

    def __init__(self, passi: list[RispostaModello | Callable[[list[Messaggio]], RispostaModello]]) -> None:
        self.passi = list(passi)
        self.ricevuti: list[list[Messaggio]] = []

    def genera(self, messaggi: list[Messaggio], tools: list[DefinizioneTool]) -> RispostaModello:
        self.ricevuti.append(list(messaggi))
        if not self.passi:
            raise ErroreModello("Il finto modello ha esaurito le risposte previste")
        p = self.passi.pop(0)
        return p(messaggi) if callable(p) else p


def risposta(testo: str = "", *chiamate: tuple[str, dict[str, Any]], token: tuple[int, int] = (100, 20)) -> RispostaModello:
    """Scorciatoia per costruire risposte del FintoFornitore."""
    return RispostaModello(testo=testo, chiamate=[ChiamataTool(id=f"c{i}", nome=n, argomenti=a) for i, (n, a) in enumerate(chiamate)],
                           token_ingresso=token[0], token_uscita=token[1], durata_ms=1, modello="finto")


def crea_fornitore(spec: str | None = None) -> FornitoreModello:
    """Crea il fornitore da una stringa 'tipo:modello' o dalla variabile PW26_MODELLO.

    Esempi: 'ollama:qwen3:8b', 'openai:llama-3.3-70b-versatile' (con PW26_OPENAI_URL e PW26_OPENAI_KEY).
    """
    spec = spec or os.environ.get("PW26_MODELLO", "ollama:qwen3:8b")
    tipo, _, modello = spec.partition(":")
    if tipo == "ollama":
        return OllamaFornitore(modello or "qwen3:8b", os.environ.get("PW26_OLLAMA_URL", "http://127.0.0.1:11434"),
                               contesto=int(os.environ.get("PW26_CONTESTO", "8192")), pensa=os.environ.get("PW26_PENSA", "0") == "1")
    if tipo == "openai":
        url = os.environ.get("PW26_OPENAI_URL")
        if not url:
            raise ValueError("Impostare PW26_OPENAI_URL (es. https://api.groq.com/openai/v1)")
        return OpenAICompatibileFornitore(modello, url, os.environ.get("PW26_OPENAI_KEY"))
    raise ValueError(f"Fornitore '{tipo}' non supportato (usare ollama:... oppure openai:...)")
