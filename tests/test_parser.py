"""Pruebas de la capa que envuelve a ANTLR."""

import importlib.metadata
from pathlib import Path

import pytest
from antlr4.tree.Trees import Trees

from cfgpy.parser import leer_codigo, parsear

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = sorted((RAIZ / "examples").glob("*.py"))


@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)
def test_los_ejemplos_no_tienen_errores_de_sintaxis(ruta):
    assert parsear(leer_codigo(ruta)).errores == []


def test_el_arbol_contiene_las_reglas_esperadas():
    resultado = parsear(leer_codigo(RAIZ / "examples" / "hola.py"))
    arbol = Trees.toStringTree(resultado.arbol, None, resultado.parser)
    for regla in ("funcdef", "if_stmt", "for_stmt", "while_stmt", "try_stmt"):
        assert f"({regla} " in arbol


def test_un_error_de_sintaxis_se_reporta_con_su_linea():
    codigo = "x = 1\ny = 2\ndef f(:\n    pass\n"
    errores = parsear(codigo).errores
    assert errores
    assert errores[0].linea == 3
    assert errores[0].columna == 6
    assert errores[0].mensaje


@pytest.mark.parametrize(
    "codigo",
    ["", "\n\n", "# solo un comentario", "x = 1", "def f():\n    x = 1\n    "],
    ids=["vacio", "lineas_en_blanco", "comentario", "sin_salto_final", "blancos_al_final"],
)
def test_finales_de_archivo_poco_comunes(codigo):
    assert parsear(codigo).errores == []


def test_leer_codigo_acepta_bom_y_saltos_de_windows(tmp_path):
    ruta = tmp_path / "windows.py"
    ruta.write_bytes(b"\xef\xbb\xbfx = 1\r\ny = 2\r\n")
    assert leer_codigo(ruta) == "x = 1\ny = 2\n"


def test_generador_y_runtime_tienen_la_misma_version():
    """Si difieren, ANTLR imprime un aviso y el parser puede fallar."""
    version = importlib.metadata.version("antlr4-python3-runtime")
    encabezado = (RAIZ / "src/cfgpy/generated/Python3Parser.py").read_text("utf-8")[:200]
    assert f"ANTLR {version}" in encabezado
