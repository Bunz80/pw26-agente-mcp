"""Log strutturato JSON Lines: una riga per evento, consultabile e analizzabile (token, tempi, esiti)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


class Registro:
    def __init__(self, cartella: str | Path | None = None, id_sessione: str | None = None) -> None:
        self.id_sessione = id_sessione or datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.percorso: Path | None = None
        if cartella is not None:
            Path(cartella).mkdir(parents=True, exist_ok=True)
            self.percorso = Path(cartella) / f"{self.id_sessione}.jsonl"
        self.eventi: list[dict[str, Any]] = []

    def scrivi(self, tipo: str, **dati: Any) -> dict[str, Any]:
        evento = {"ts": datetime.now().isoformat(timespec="milliseconds"), "sessione": self.id_sessione, "tipo": tipo, **dati}
        self.eventi.append(evento)
        if self.percorso:
            with self.percorso.open("a", encoding="utf-8") as f:
                f.write(json.dumps(evento, ensure_ascii=False, default=str) + "\n")
        return evento

    def di_tipo(self, tipo: str) -> list[dict[str, Any]]:
        return [e for e in self.eventi if e["tipo"] == tipo]
