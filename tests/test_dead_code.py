"""Pruebas de la eliminación de código muerto."""

import subprocess
import sys

import pytest
from ayudas import EJEMPLOS

from cfgpy.analysis.unreachable import nodos_inalcanzables
from cfgpy.cfg.builder import construir_cfgs
from cfgpy.parser import leer_codigo, parsear
from cfgpy.transform.dead_code import limpiar

# Cada caso: código original y código limpio esperado, exacto.
CASOS = {
    "sentencia_simple": (
        "def f():\n    return 1\n    x()\n",
        "def f():\n    return 1\n",
    ),
    "sentencia_compuesta": (
        "def f():\n    return 1\n    if a:\n        x()\n    else:\n        y()\ng()\n",
        "def f():\n    return 1\ng()\n",
    ),
    "comentarios_entre_muertas": (
        "def f():\n    return 1  # vivo\n    x()  # c1\n\n    # c2\n    y()\n\n\ng()\n",
        "def f():\n    return 1  # vivo\n\n\ng()\n",
    ),
    "misma_linea": (
        "def f():\n    a(); return 1; x(); y();  # fin\n",
        "def f():\n    a(); return 1  # fin\n",
    ),
    "bloque_en_la_linea_del_if": (
        "def f():\n    if a: return 1; x()\n    y()\n",
        "def f():\n    if a: return 1\n    y()\n",
    ),
    "sentencia_de_varias_lineas": (
        "def f():\n    return 1\n    x(\n        1,  # uno\n    )\n    '''a\n  b'''\ng()\n",
        "def f():\n    return 1\ng()\n",
    ),
    "funcion_decorada_muerta": (
        "def f():\n    return 1\n    @d\n    def g():\n        return 2\n",
        "def f():\n    return 1\n",
    ),
    "muerto_dentro_de_una_funcion_muerta": (
        "def f():\n    return 1\n    def g():\n        return 2\n        x()\n",
        "def f():\n    return 1\n",
    ),
    "muerto_en_un_metodo": (
        "class C:\n    def m(self):\n        return 1\n        x()\n\n    y = 2\n",
        "class C:\n    def m(self):\n        return 1\n\n    y = 2\n",
    ),
    "else_de_try": (
        "def f():\n    try:\n        return x()\n    except E:\n        y()\n    else:\n        z()\n    finally:\n        w()\n",
        "def f():\n    try:\n        return x()\n    except E:\n        y()\n    finally:\n        w()\n",
    ),
    "else_de_try_en_una_linea": (
        "def f():\n    try: return x()\n    except E: y()\n    else: z()\n",
        "def f():\n    try: return x()\n    except E: y()\n",
    ),
    "indentacion_con_tabulador": (
        "def f():\n\tfor i in a:\n\t\tbreak\n\t\tx()\n\treturn 1\n",
        "def f():\n\tfor i in a:\n\t\tbreak\n\treturn 1\n",
    ),
}


@pytest.mark.parametrize(("original", "esperado"), CASOS.values(), ids=CASOS)
def test_codigo_limpio_exacto(original, esperado):
    assert limpiar(original).codigo == esperado


def test_informa_lo_que_elimino():
    resultado = limpiar("def f():\n    return 1\n    x()\n    if a:\n        y()\n")
    assert [(n.linea, n.texto) for n in resultado.eliminados] == [(3, "x()"), (4, "if a"), (5, "y()")]
    assert resultado.conservados == []


@pytest.mark.parametrize(
    "original",
    [
        "def f():\n    return\n    yield\n",
        "def f():\n    return; yield\n",
        "def f():\n    return\n    if a:\n        x = yield 1\n",
    ],
)
def test_no_se_borra_el_unico_yield_de_un_generador(original):
    """Sin él, la función dejaría de ser un generador aunque el yield nunca se ejecute."""
    resultado = limpiar(original)
    assert resultado.codigo == original
    assert resultado.eliminados == []
    assert resultado.conservados


def test_un_yield_muerto_se_borra_si_hay_otro_vivo():
    original = "def f():\n    yield 1\n    return\n    yield 2\n"
    assert limpiar(original).codigo == "def f():\n    yield 1\n    return\n"


def test_el_yield_de_una_funcion_interna_no_protege_a_la_externa():
    original = "def f():\n    return 1\n    def g():\n        yield 1\n"
    assert limpiar(original).codigo == "def f():\n    return 1\n"


def test_el_yield_de_una_lambda_no_hace_generador_a_la_funcion():
    original = "def f():\n    return 1\n    g = lambda: (yield)\n"
    assert limpiar(original).codigo == "def f():\n    return 1\n"


def test_codigo_con_errores():
    with pytest.raises(ValueError):
        limpiar("def f(:\n")


# ------------------------------------------------- punto de control C: todos los ejemplos

por_ejemplo = pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)


def _hay_muertos(codigo: str) -> bool:
    return any(nodos_inalcanzables(cfg) for cfg in construir_cfgs(parsear(codigo)))


@por_ejemplo
def test_si_no_hay_codigo_muerto_el_archivo_no_cambia(ruta):
    """Comprueba también que el flujo de tokens no pierde ni un carácter."""
    original = leer_codigo(ruta)
    assert (limpiar(original).codigo == original) == (not _hay_muertos(original))


@por_ejemplo
def test_el_codigo_limpio_parsea_y_no_tiene_inalcanzables(ruta):
    limpio = limpiar(leer_codigo(ruta)).codigo
    assert parsear(limpio).errores == []
    assert not _hay_muertos(limpio)


@por_ejemplo
def test_el_codigo_limpio_hace_lo_mismo_que_el_original(ruta, tmp_path):
    copia = tmp_path / f"{ruta.stem}_limpio.py"
    copia.write_text(limpiar(leer_codigo(ruta)).codigo, encoding="utf-8")
    salidas = [
        subprocess.run([sys.executable, str(p)], capture_output=True, text=True, check=True).stdout
        for p in (ruta, copia)
    ]
    assert salidas[0] == salidas[1]
    assert salidas[0], "el ejemplo debería imprimir algo para que la comparación sirva"
