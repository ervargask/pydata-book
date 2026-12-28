import os
from pathlib import Path

import pytest

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")

PILOTO = Path(__file__).resolve().parent.parent


@pytest.fixture
def ruta_datos() -> Path:
    return PILOTO / "datos" / "clientes_mercademo.csv"
