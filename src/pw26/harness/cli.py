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
from collections.abc import Callable
from datetime import date, datetime, time

import anyio
from mcp import Client

from pw26.harness.agente import Agente
from pw26.harness.modello import ChiamataTool, crea_fornitore
from pw26.harness.registro import Registro
from pw26.mcp_server.server import RADICE, crea_server


def _euro(v: float) -> str:
    return f"{v:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _corsa_letta(id_corsa: object, letti: list[str] | None) -> dict | None:
    """La corsa come restituita da un tool di lettura in questa sessione (cerca_corse, dettaglio_prenotazione)."""
    for testo in reversed(letti or []):
        try:
            dati = json.loads(testo)
        except ValueError:
            continue
        pila = [dati]
        while pila:
            x = pila.pop()
            if isinstance(x, dict):
                if x.get("id_corsa") == id_corsa and "ora" in x and "arrivo" in x:
                    return x
                pila.extend(x.values())
            elif isinstance(x, list):
                pila.extend(x)
    return None


def _errore(r) -> str:
    return r.content[0].text.split(": ", 1)[-1] if r.content[0].text.startswith("Error executing tool") else r.content[0].text


async def anteprima(client: Client, c: ChiamataTool, letti: list[str] | None = None) -> list[str]:
    """Dati leggibili dell'operazione da confermare, letti con i tool di sola lettura (mai dal testo del modello): l'operatore
    verifica data, ora, tratta e importo invece degli identificativi. Se la lettura fallisce lo dice, e anche questo è un segnale."""
    a = c.argomenti
    try:
        if c.nome == "crea_prenotazione":
            p = await client.call_tool("calcola_preventivo", {k: a[k] for k in ("id_corsa", "righe", "tariffa") if k in a})
            if p.is_error:
                return [f"anteprima non disponibile: {_errore(p)}"]
            d = p.structured_content
            co = _corsa_letta(a.get("id_corsa"), letti)
            corsa = (f"{co['data']} ore {co['ora']}, {co['partenza']} → {co['arrivo']} ({co['nave']}, {co['stato']})" if co
                     else f"id {a.get('id_corsa')} NON presente nelle ricerche di questa sessione: verificare")
            righe = ", ".join(f"{r['quantita']} × {r['descrizione']}" for r in d["righe"])
            return [f"corsa:   {corsa}", f"biglietti: {righe}", f"totale:  {_euro(d['totale'])} IVA inclusa · cliente id {a.get('id_cliente')}"]
        if c.nome in ("genera_link_pagamento", "annulla_prenotazione"):
            rif = a.get("id_prenotazione", a.get("numero"))
            p = await client.call_tool("dettaglio_prenotazione", {"numero": str(rif)})
            if p.is_error:
                return [f"anteprima non disponibile: {_errore(p)}"]
            d = p.structured_content
            corse = "; ".join(f"{co['data']} ore {co['ora']}, {co['partenza']} → {co['arrivo']}" for co in d["corse"])
            return [f"prenotazione: {d['numero'] or 'id ' + str(d['id_prenotazione'])} di {d['cliente']} ({d['stato']})",
                    f"corsa:   {corse}", f"totale:  {_euro(d['totale'])} IVA inclusa"]
    except Exception as e:  # l'anteprima non deve mai bloccare la conferma
        return [f"anteprima non disponibile: {e}"]
    return []


def conferma_da_terminale(client: Client, letti: Callable[[], list[str]]):
    async def conferma(c: ChiamataTool) -> bool:
        print("\n⚠  L'agente vuole eseguire un'operazione di SCRITTURA:")
        print(f"   {c.nome}({json.dumps(c.argomenti, ensure_ascii=False)})")
        for riga in await anteprima(client, c, letti()):
            print(f"   {riga}")
        return input("   Confermi? [s/N] ").strip().lower() in ("s", "si", "sì", "y")
    return conferma


async def sessione(args: argparse.Namespace) -> None:
    oggi = date.fromisoformat(args.oggi)
    # server locale: backend e agente condividono la data di riferimento (scadenze dei link, corse già partite)
    server = args.server or crea_server(adesso=datetime.combine(oggi, time(12, 0)))
    registro = Registro(RADICE / "logs")
    async with Client(server) as client:
        agente = Agente(crea_fornitore(args.modello), client, conferma_da_terminale(client, lambda: agente.dati_letti()), registro,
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
