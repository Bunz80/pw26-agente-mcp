"""Interfaccia a riga di comando dell'agente.

Uso:
  uv run python -m pw26.harness.cli                                  # server MCP in-process, modello da PW26_MODELLO
  uv run python -m pw26.harness.cli --modello ollama:qwen3:8b
  uv run python -m pw26.harness.cli --server http://192.168.1.50:8765/mcp   # server dimostrativo in rete
  uv run python -m pw26.harness.cli --richiesta "corse Pozzuoli-Ischia domani"  # singola richiesta
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import date, datetime, time

import anyio
from mcp import Client

from pw26.harness.agente import Agente
from pw26.harness.modello import ChiamataTool, crea_fornitore
from pw26.harness.registro import Registro
from pw26.mcp_server.server import RADICE, crea_server


def conferma_da_terminale(c: ChiamataTool) -> bool:
    print("\n⚠  L'agente vuole eseguire un'operazione di SCRITTURA:")
    print(f"   {c.nome}({json.dumps(c.argomenti, ensure_ascii=False)})")
    return input("   Confermi? [s/N] ").strip().lower() in ("s", "si", "sì", "y")


async def sessione(args: argparse.Namespace) -> None:
    oggi = date.fromisoformat(args.oggi)
    # server locale: backend e agente condividono la data di riferimento (scadenze dei link, corse già partite)
    server = args.server or crea_server(adesso=datetime.combine(oggi, time(12, 0)))
    registro = Registro(RADICE / "logs")
    async with Client(server) as client:
        agente = Agente(crea_fornitore(args.modello), client, conferma_da_terminale, registro,
                        max_iterazioni=args.max_iterazioni, oggi=oggi)
        await agente.prepara()
        print(f"Golfo Linee Marittime – assistente back-office ({agente.fornitore.nome}). Log: {registro.percorso.relative_to(RADICE)}")
        richieste = [args.richiesta] if args.richiesta else None
        while True:
            testo = richieste.pop(0) if richieste else (None if args.richiesta else input("\n> ").strip())
            if not testo or testo.lower() in ("esci", "exit", "quit"):
                break
            esito = await agente.esegui(testo)
            print(f"\n{esito.risposta}")
            for a in esito.avvisi:
                print(f"\n⚠  VERIFICA: {a}")
            print("\nOperazioni sui dati eseguite: " + ("; ".join(esito.scritture) if esito.scritture else "nessuna"))
            print(f"[{esito.motivo_arresto} · {esito.iterazioni} passi · token {esito.token_ingresso}+{esito.token_uscita} · tool: {', '.join(esito.tool_invocati) or '-'}]")


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    ap = argparse.ArgumentParser(description="Agente back-office Golfo Linee Marittime")
    ap.add_argument("--modello", help="es. ollama:qwen3:8b oppure openai:<modello> (default: PW26_MODELLO)")
    ap.add_argument("--server", help="URL di un server MCP remoto (default: server locale in-process)")
    ap.add_argument("--richiesta", help="esegue una sola richiesta ed esce")
    ap.add_argument("--max-iterazioni", type=int, default=12)
    ap.add_argument("--oggi", default="2026-11-27", help="data di riferimento di agente e backend locale, ore 12:00 (i dati sintetici coprono il 2026)")
    anyio.run(sessione, ap.parse_args())


if __name__ == "__main__":
    main()
