"""Tests propios del pipeline legado: deben seguir pasando sin cambios durante todo el piloto."""
from legado import pipeline_legado as legado


def test_carga_10_filas(ruta_datos):
    assert len(legado.cargar_clientes(ruta_datos)) == 10


def test_preparar_normaliza_y_segmenta(ruta_datos):
    df = legado.preparar_clientes(legado.cargar_clientes(ruta_datos))
    fila = df.set_index("cliente_id").loc[103]
    assert fila["email"] == "valentina@demo.cl" and fila["pais"] == "CL" and fila["segmento"] == "alto"


def test_exportaciones_columnas(ruta_datos):
    out = legado.ejecutar(ruta_datos)
    assert list(out["marketing"].columns) == ["cliente_id", "nombre", "email", "telefono", "comuna", "pais", "segmento"]
    assert "rut" in out["analitica"].columns
    assert len(out["marketing"]) == 10 and len(out["analitica"]) == 10
