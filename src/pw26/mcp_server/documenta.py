"""Genera docs/tool.md dagli schemi reali dei tool (nome, descrizione, I/O, effetti, esempio).

Uso:  uv run python -m pw26.mcp_server.documenta
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from mcp import Client

from pw26.mcp_server.server import RADICE, crea_server

ESEMPI = {
    "cerca_corse": {"partenza": "Pozzuoli", "arrivo": "Ischia", "data": "2026-12-05", "dalle": "08:00"},
    "disponibilita_corsa": None,
    "calcola_preventivo": None,
    "cerca_cliente": {"testo": "esempio.test"},
    "dettaglio_prenotazione": {"numero": "P260000001"},
    "crea_prenotazione": None,
    "annulla_prenotazione": None,
}
EFFETTI = {
    "crea_prenotazione": "Inserisce una riga in `prenotazioni` e una per biglietto in `prenotazioni_dettaglio`; riduce i posti liberi della corsa.",
    "annulla_prenotazione": ("Annullamento contabile (storno), in un'unica transazione: la prenotazione e le sue righe restano invariate; "
                             "si inserisce una prenotazione di storno collegata (`id_prenotazione_master`) con le stesse righe a quantità negativa, "
                             "causale di annullamento (`id_causale` = 2) e importi/IVA originari (stessi `id_log`, `prezzo`, `id_iva`); ogni riga originale "
                             "riceve `id_dettaglio_slave`. Se era pagata, lo storno ha un pagamento negativo (stessa modalità) pari alla quota da restituire; "
                             "`importo_rimborsato` resta 0 perché il rimborso è un'operazione separata. I posti tornano disponibili. Rifiutata se già "
                             "annullata, se i biglietti sono emessi o se la prenotazione è in attesa di pagamento."),
}


def _prenotazione_attiva(db: Path) -> str:
    import sqlite3
    with sqlite3.connect(db) as c:
        return c.execute("""SELECT p.numero FROM prenotazioni p WHERE p.stato = 0 AND p.id_movimento IS NULL AND p.deleted_at IS NULL
                            AND p.id_prenotazione_master IS NULL AND NOT EXISTS (SELECT 1 FROM prenotazioni s WHERE s.id_prenotazione_master = p.id_prenotazione)
                            ORDER BY p.id_prenotazione DESC LIMIT 1""").fetchone()[0]


def _accorcia(testo: str, righe: int = 40) -> str:
    r = testo.splitlines()
    return "\n".join(r[:righe] + (["…"] if len(r) > righe else []))


async def genera() -> str:
    db = RADICE / "data" / "golfo.db"
    out = ["# Documentazione dei tool MCP", "", "Generata da `pw26.mcp_server.documenta` sugli schemi effettivi del server.", ""]
    async with Client(crea_server(db)) as c:
        tools = (await c.list_tools()).tools
        corse = (await c.call_tool("cerca_corse", ESEMPI["cerca_corse"])).structured_content["result"]
        id_corsa = corse[0]["id_corsa"] if corse else 1
        ESEMPI["disponibilita_corsa"] = {"id_corsa": id_corsa}
        ESEMPI["calcola_preventivo"] = {"id_corsa": id_corsa, "righe": [{"codice_biglietto": "DCKA", "quantita": 2}, {"codice_biglietto": "AA", "quantita": 1}], "tariffa": "ORD"}
        ESEMPI["crea_prenotazione"] = {"id_corsa": id_corsa, "id_cliente": 1, "righe": [{"codice_biglietto": "DCKA", "quantita": 2}], "tariffa": "ORD"}
        ESEMPI["annulla_prenotazione"] = {"numero": _prenotazione_attiva(db)}
        out += ["| Tool | Tipo | Descrizione |", "|---|---|---|"]
        for t in tools:
            tipo = "lettura" if t.annotations and t.annotations.read_only_hint else "scrittura"
            out.append(f"| `{t.name}` | {tipo} | {t.description.splitlines()[0]} |")
        for t in tools:
            scrive = not (t.annotations and t.annotations.read_only_hint)
            out += ["", f"## `{t.name}`", "", t.description, "",
                    f"**Effetti sui dati:** {EFFETTI.get(t.name, 'Nessuno (sola lettura).')}", "",
                    "**Schema di ingresso**", "", "```json", json.dumps(t.input_schema, indent=2, ensure_ascii=False), "```", "",
                    "**Schema di uscita**", "", "```json", _accorcia(json.dumps(t.output_schema, indent=2, ensure_ascii=False)), "```", "",
                    "**Esempio di invocazione**", "", "```json", json.dumps(ESEMPI[t.name], ensure_ascii=False), "```"]
            if not scrive:
                r = await c.call_tool(t.name, ESEMPI[t.name])
                esito = r.structured_content if not r.is_error else {"errore": r.content[0].text}
                out += ["", "**Risposta (estratto)**", "", "```json", _accorcia(json.dumps(esito, indent=2, ensure_ascii=False), 25), "```"]
            else:
                out += ["", "_Tool di scrittura: nell'harness viene eseguito solo dopo conferma esplicita dell'utente (human-in-the-loop)._"]
    return "\n".join(out) + "\n"


def main() -> None:
    dest = RADICE / "docs" / "tool.md"
    dest.write_text(asyncio.run(genera()), encoding="utf-8")
    print(f"scritto {dest}")


if __name__ == "__main__":
    main()
