"""Server MCP "Golfo Linee Marittime": espone la biglietteria come tool.

Avvio (stdio):   uv run python -m pw26.mcp_server.server
Avvio (HTTP):    uv run python -m pw26.mcp_server.server --http --porta 8765
Base dati:       variabile PW26_DB (default data/golfo.db)

Annotazioni MCP: i tool di sola lettura hanno read_only_hint=True; quelli che scrivono read_only_hint=False
(crea_prenotazione e genera_link_pagamento aggiungono dati, annulla_prenotazione registra uno storno o ritira una
prenotazione non pagata: destructive_hint=True). L'harness chiede conferma per ogni tool non di sola lettura.

Pagamenti: nessun tool registra un pagamento o conferma una prenotazione. La conferma la esegue il backend quando il
gateway (simulato in pw26.backend.pagamenti, esterno all'agente) notifica il pagamento del cliente.

Sicurezza: il server non ha autenticazione. In stdio è un processo figlio del client; in HTTP ascolta di
default solo su 127.0.0.1. Esporlo in rete (--host 0.0.0.0) è ammesso solo come dimostrazione su dati
sintetici, preferibilmente con --sola-lettura: la conferma umana è nell'harness, non nel server, quindi
un client MCP qualsiasi potrebbe invocare i tool di scrittura senza conferma.
"""

from __future__ import annotations

import argparse
import functools
import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, TypeVar

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from pw26.backend.servizi import (Biglietteria, BigliettoVendibile, Cliente, Corsa, ErroreDominio, LinkPagamento, Prenotazione, Preventivo,
                                  RigaRichiesta, Sezione)

RADICE = Path(__file__).resolve().parents[3]
LETTURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
# crea: aggiunge una prenotazione (non modifica dati esistenti); ripeterla ne crea un'altra
CREAZIONE = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)
# link di pagamento: aggiunge un pagamento in attesa; ripeterlo restituisce lo stesso link finché è valido
LINK = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
# annulla: cambia lo stato contabile di una prenotazione esistente; ripeterla non ha altri effetti (doppio storno impedito)
ANNULLAMENTO = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=False)
F = TypeVar("F", bound=Callable[..., Any])



def crea_server(percorso_db: str | Path | None = None, guasti: set[str] | None = None, sola_lettura: bool = False,
                adesso: datetime | None = None) -> MCPServer:
    """guasti: nomi dei tool da far fallire (simulazione di un guasto infrastrutturale per i test).
    sola_lettura: non registra i tool di scrittura (esposizione in rete del server dimostrativo).
    adesso: istante di riferimento del backend (default: quello dei dati sintetici), allineato alla data dell'agente."""
    b = Biglietteria(percorso_db or os.environ.get("PW26_DB", RADICE / "data" / "golfo.db"),
                     adesso=(lambda: adesso) if adesso else None)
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
            "Flusso: cerca_corse → biglietti_vendibili → disponibilita_corsa → calcola_preventivo → cerca_cliente → crea_prenotazione "
            "(in attesa di pagamento) → genera_link_pagamento (link da inviare al cliente). Il cliente paga sul link e il sistema "
            "conferma la prenotazione e assegna il numero: nessun tool registra pagamenti. Prezzi IVA inclusa. "
            "Date nel formato AAAA-MM-GG. Codici biglietto principali: DCKA adulto, DCKB bambino 4-12, DCKI infant 0-4, "
            "DCKV conducente veicolo. Per i veicoli usare AUTO, CAMPER o COMMERCIALE con lunghezza_m: il codice di listino lo sceglie il sistema. "
            "Tariffe: ORD ordinaria, RES residente. L'annullamento di una prenotazione confermata registra uno storno contabile "
            "con la penale calcolata dal sistema; quella non pagata viene ritirata. Il rimborso è un'operazione della biglietteria."
        ),
    )

    @mcp.tool(annotations=LETTURA)
    @dominio
    def cerca_corse(partenza: str, *, arrivo: str | None = None, data: str, dalle: str | None = None) -> list[Corsa]:
        """Elenca le corse tra due porti in una data (AAAA-MM-GG), opzionalmente a partire da un orario (HH:MM).
        Senza arrivo: tutte le destinazioni."""
        return b.cerca_corse(partenza, arrivo, data, dalle)

    @mcp.tool(annotations=LETTURA)
    @dominio
    def biglietti_vendibili(id_corsa: int, tariffa: str = "ORD") -> list[BigliettoVendibile]:
        """Biglietti vendibili sulla corsa con prezzo (IVA inclusa) e aliquota IVA."""
        return b.biglietti_vendibili(id_corsa, tariffa)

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
        """Restituisce una prenotazione dato il numero (es. P260000123) o, se in attesa di pagamento, l'id: stato, righe, totale, pagamento."""
        return b.dettaglio_prenotazione(numero)

    if sola_lettura:
        return mcp

    @mcp.tool(annotations=CREAZIONE)
    @dominio
    def crea_prenotazione(id_corsa: int, id_cliente: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Prenotazione:
        """Registra una nuova prenotazione in attesa di pagamento dopo aver verificato listino e capacità della nave."""
        return b.crea_prenotazione(id_corsa, id_cliente, righe, tariffa)

    @mcp.tool(annotations=ANNULLAMENTO)
    @dominio
    def annulla_prenotazione(numero: str) -> Prenotazione:
        """Annulla una prenotazione non ancora emessa (storno contabile con penale calcolata dal sistema, nessun rimborso automatico)."""
        return b.annulla_prenotazione(numero)

    @mcp.tool(annotations=LINK)
    @dominio
    def genera_link_pagamento(id_prenotazione: int) -> LinkPagamento:
        """Genera il link di pagamento da inviare al cliente; l'importo lo calcola il sistema."""
        return b.genera_link_pagamento(id_prenotazione)

    return mcp


def main() -> None:
    ap = argparse.ArgumentParser(description="Server MCP Golfo Linee Marittime")
    ap.add_argument("--http", action="store_true", help="usa il trasporto streamable-http invece di stdio")
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 per esporlo in rete (server dimostrativo)")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--sola-lettura", action="store_true", help="espone solo i tool di lettura")
    a = ap.parse_args()
    server = crea_server(sola_lettura=a.sola_lettura)
    if a.http and a.host not in ("127.0.0.1", "localhost", "::1") and not a.sola_lettura:
        print("ATTENZIONE: server senza autenticazione esposto in rete con i tool di scrittura attivi. "
              "Usare solo con dati sintetici in una rete di prova (oppure --sola-lettura).")
    if a.http:
        server.run("streamable-http", host=a.host, port=a.porta)
    else:
        server.run()


if __name__ == "__main__":
    main()
