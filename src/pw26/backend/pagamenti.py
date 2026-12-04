"""Gateway di pagamento simulato (PayByLink), esterno all'agente.

Nel gestionale di riferimento il cliente paga sulla pagina del gateway; il gateway notifica l'esito al gestionale con
una chiamata server-to-server, e il gestionale registra il pagamento e conferma la prenotazione. Qui la notifica è
simulata: questo modulo rappresenta il gateway e chiama Biglietteria.notifica_pagamento. Non è esposto dal server MCP,
quindi né il modello né l'operatore possono dichiarare pagata una prenotazione.

Uso:
  uv run python -m pw26.backend.pagamenti paga <codice>                 # pagamento riuscito dell'importo del link
  uv run python -m pw26.backend.pagamenti paga <codice> --importo 10    # importo diverso (anomalia)
  uv run python -m pw26.backend.pagamenti paga <codice> --fallito       # pagamento rifiutato
  uv run python -m pw26.backend.pagamenti scadi                         # chiude i link non pagati entro la validità
"""

from __future__ import annotations

import argparse
import secrets
from pathlib import Path

from pw26.backend.genera import RADICE
from pw26.backend.servizi import URL_PAGAMENTO, Biglietteria, ErroreDominio, EsitoNotifica


class GatewaySimulato:
    def __init__(self, biglietteria: Biglietteria) -> None:
        self.b = biglietteria

    def importo_del_link(self, codice: str) -> float:
        r = self.b.db.execute("SELECT prezzo FROM prenotazioni_pagamenti WHERE paymentId = ?", (codice,)).fetchone()
        if r is None:
            raise ValueError(f"Link {codice} sconosciuto al gateway")
        return float(r[0])

    def paga(self, link_o_codice: str, importo: float | None = None, riuscito: bool = True) -> EsitoNotifica:
        """Il cliente paga (o il pagamento è rifiutato); il gateway notifica l'esito al gestionale."""
        codice = link_o_codice.strip().removeprefix(URL_PAGAMENTO)
        if not codice:
            raise ValueError("codice del link mancante")
        importo = self.importo_del_link(codice) if importo is None else importo
        return self.b.notifica_pagamento(codice, riuscito, importo, id_banca=f"SIM{secrets.token_hex(5).upper()}" if riuscito else "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(RADICE / "data" / "golfo.db"))
    sub = ap.add_subparsers(dest="comando", required=True)
    paga = sub.add_parser("paga")
    paga.add_argument("codice", help="codice o URL del link di pagamento")
    paga.add_argument("--importo", type=float)
    paga.add_argument("--fallito", action="store_true")
    sub.add_parser("scadi")
    a = ap.parse_args()
    b = Biglietteria(Path(a.db))
    if a.comando == "paga":
        try:
            print(GatewaySimulato(b).paga(a.codice, a.importo, not a.fallito).model_dump_json(indent=2))
        except (ValueError, ErroreDominio) as e:
            raise SystemExit(f"Gateway: {e}") from None
    else:
        print(f"link scaduti chiusi: {b.scadi_pagamenti()}")


if __name__ == "__main__":
    main()
