import os
from pathlib import Path

import pytest

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")

PILOTO = Path(__file__).resolve().parent.parent


@pytest.fixture
def ruta_datos() -> Path:
    return PILOTO / "datos" / "clientes_mercademo.csv"


@pytest.fixture
def registro_aprobado(tmp_path):
    """Registro temporal con la política de referencia v1.0.0 aprobada (no toca el registro versionado)."""
    from gobernanza.politica import PoliticaPrivacidad
    from gobernanza.registro import Registro

    reg = Registro(tmp_path / "registro")
    reg.proponer(PoliticaPrivacidad.desde_yaml(PILOTO / "politica" / "politica_mercademo_referencia.yaml"), "humano")
    reg.decidir("1.0.0", "aprobada", "revisora.demo", "DPO (ficticia)", "revisada contra politica_original.md")
    return reg
