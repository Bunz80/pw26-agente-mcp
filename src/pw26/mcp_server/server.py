"""Server MCP "Golfo Linee Marittime": espone la biglietteria come tool.

Avvio (stdio):   uv run python -m pw26.mcp_server.server
Avvio (HTTP):    uv run python -m pw26.mcp_server.server --http --porta 8765
Base dati:       variabile PW26_DB (default data/golfo.db)

Annotazioni MCP: i tool di sola lettura hanno read_only_hint=True; quelli che
scrivono hanno destructive_hint=True e l'harness chiede conferma all'utente.
"""

from __future__ import annotations

import argparse
import functools
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from pw26.backend.servizi import Biglietteria, ErroreDominio, Cliente, Corsa, Prenotazione, Preventivo, RigaRichiesta, Sezione

RADICE = Path(__file__).resolve().parents[3]
LETTURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
SCRITTURA = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=False)
F = TypeVar("F", bound=Callable[..., Any])



def crea_server(percorso_db: str | Path | None = None, guasti: set[str] | None = None) -> MCPServer:
    """guasti: nomi dei tool da far fallire (simulazione di un guasto infrastrutturale per i test)."""
    b = Biglietteria(percorso_db or os.environ.get("PW26_DB", RADICE / "data" / "golfo.db"))
    guasti = guasti if guasti is not None else set(filter(None, os.environ.get("PW26_GUASTI", "").split(",")))

    def dominio(f: F) -> F:
        """Errori di business → ToolError (il modello legge il messaggio e può correggersi); guasti simulati → eccezione."""

        @functools.wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if f.__name__ in guasti:
                raise RuntimeError("database non raggiungibile (guasto simulato)")
            try:
                return f(*args, **kwargs)
            except ErroreDominio as e:
                raise ToolError(str(e)) from e

        return wrapper  # type: ignore[return-value]

    mcp = MCPServer(
        name="golfo-biglietteria",
        title="Golfo Linee Marittime – Biglietteria",
        version="0.2.0",
        instructions=(
            "Back-office prenotazioni di una compagnia di traghetti del golfo di Napoli (dati sintetici). "
            "Flusso tipico: cerca_corse → disponibilita_corsa → calcola_preventivo → cerca_cliente → crea_prenotazione. "
            "Date nel formato AAAA-MM-GG. Codici biglietto principali: DCKA adulto, DCKB bambino 4-12, DCKI infant 0-4, "
            "DCKV conducente veicolo. Per i veicoli usare AUTO, CAMPER o COMMERCIALE con lunghezza_m: il codice di listino lo sceglie il sistema. "
            "Tariffe: ORD ordinaria, RES residente."
        ),
    )

    @mcp.tool(annotations=LETTURA)
    @dominio
    def cerca_corse(partenza: str, arrivo: str, data: str, dalle: str | None = None) -> list[Corsa]:
        """Elenca le corse tra due porti in una data (AAAA-MM-GG), opzionalmente a partire da un orario (HH:MM)."""
        return b.cerca_corse(partenza, arrivo, data, dalle)

    @mcp.tool(annotations=LETTURA)
    @dominio
    def disponibilita_corsa(id_corsa: int) -> list[Sezione]:
        """Posti occupati e liberi per sezione della nave (passeggeri, garage auto, garage commerciali...)."""
        return b.disponibilita(id_corsa)

    @mcp.tool(annotations=LETTURA)
    @dominio
    def calcola_preventivo(id_corsa: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Preventivo:
        """Calcola prezzi unitari, IVA e totale per i biglietti richiesti sul listino della corsa. Non scrive nulla."""
        return b.preventivo(id_corsa, righe, tariffa)

    @mcp.tool(annotations=LETTURA)
    @dominio
    def cerca_cliente(testo: str) -> list[Cliente]:
        """Cerca clienti (agenzie, aziende o privati) per nome/ragione sociale, partita IVA, email o codice fiscale."""
        return b.cerca_clienti(testo)

    @mcp.tool(annotations=LETTURA)
    @dominio
    def dettaglio_prenotazione(numero: str) -> Prenotazione:
        """Restituisce una prenotazione dato il numero (es. P260000123): corse, righe, totale, pagato e stato."""
        return b.dettaglio_prenotazione(numero)

    @mcp.tool(annotations=SCRITTURA)
    @dominio
    def crea_prenotazione(id_corsa: int, id_cliente: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Prenotazione:
        """SCRITTURA. Registra una nuova prenotazione dopo aver verificato listino e capacità della nave."""
        return b.crea_prenotazione(id_corsa, id_cliente, righe, tariffa)

    @mcp.tool(annotations=SCRITTURA)
    @dominio
    def annulla_prenotazione(numero: str) -> Prenotazione:
        """SCRITTURA. Annulla una prenotazione non ancora emessa (cancellazione logica: il record resta, con data di annullamento)."""
        return b.annulla_prenotazione(numero)

    return mcp


def main() -> None:
    ap = argparse.ArgumentParser(description="Server MCP Golfo Linee Marittime")
    ap.add_argument("--http", action="store_true", help="usa il trasporto streamable-http invece di stdio")
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 per esporlo in rete (server dimostrativo)")
    ap.add_argument("--porta", type=int, default=8765)
    a = ap.parse_args()
    server = crea_server()
    if a.http:
        server.run("streamable-http", host=a.host, port=a.porta)
    else:
        server.run()


if __name__ == "__main__":
    main()
