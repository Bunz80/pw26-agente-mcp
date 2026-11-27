import sqlite3
from pathlib import Path

import pytest

from pw26.backend.genera import costruisci


@pytest.fixture(scope="session")
def db_base(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return costruisci(tmp_path_factory.mktemp("db") / "golfo.db", prenotazioni=400, clienti=60, seme=7)


@pytest.fixture
def db_copia(db_base: Path, tmp_path: Path) -> Path:
    """Copia isolata per i test che scrivono."""
    dest = tmp_path / "golfo.db"
    with sqlite3.connect(db_base) as src, sqlite3.connect(dest) as dst:
        src.backup(dst)
    return dest


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
