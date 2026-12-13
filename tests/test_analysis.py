"""Pruebas de los análisis: complejidad, código inalcanzable y caminos sin return."""

import json

import pytest
from ayudas import RAIZ, cfg_de, cfg_de_ejemplo

from cfgpy.analysis.cyclomatic import complejidad, decisiones
from cfgpy.analysis.missing_return import caminos_sin_return
from cfgpy.analysis.report import analizar, reporte_json, reporte_texto
from cfgpy.analysis.unreachable import nodos_inalcanzables
from cfgpy.cfg.builder import construir_cfgs
from cfgpy.parser import leer_codigo, parsear


@pytest.mark.parametrize(
    ("archivo", "funcion", "esperada"),
    [
        ("lineal", "area", 1),
        ("if_elif_else", "solo_if", 2),
        ("if_elif_else", "if_else", 2),
        ("if_elif_else", "cadena", 4),
        ("bucles", "tabla", 3),
        ("saltos_anidados", "buscar", 5),
        ("casos_match", "describir", 3),
        # r = a / b y print("dividio") pueden ir además a 2 except cada una: 1 + 2 + 2.
        ("excepciones", "completo", 5),
        # 1 + el if + el final del finally, que sale por "return" o por "normal".
        ("try_finally", "return_en_try", 3),
    ],
)
def test_complejidad_calculada_a_mano(archivo, funcion, esperada):
    assert complejidad(cfg_de_ejemplo(archivo, funcion)) == esperada


def test_el_codigo_muerto_no_suma_complejidad():
    """tras_continue tiene un for y un if, pero el if nunca se ejecuta."""
    cfg = cfg_de_ejemplo("codigo_muerto", "tras_continue")
    assert complejidad(cfg) == 2
    assert decisiones(cfg) == 1


def test_inalcanzables_con_linea_y_texto():
    muertos = nodos_inalcanzables(cfg_de_ejemplo("estrella", "buscar"))
    assert [(n.linea, n.texto) for n in muertos] == [
        (36, 'print("esto nunca se imprime")'),
        (39, "datos.clear()"),
    ]


def test_inalcanzables_en_codigo_sin_problemas():
    assert nodos_inalcanzables(cfg_de_ejemplo("estrella", "procesar_lotes")) == []


def test_el_nodo_de_union_no_se_reporta():
    """"fin de finally" lo agrega el grafo: no es una sentencia del código."""
    codigo = (
        "def f():\n"
        "    return 0\n"
        "    try:\n"
        "        return 1\n"
        "    finally:\n"
        "        if a:\n"
        "            z()\n"
    )
    textos = [n.texto for n in nodos_inalcanzables(cfg_de(codigo))]
    assert textos == ["try", "return 1", "finally", "if a", "z()"]


# Cada caso: código y líneas donde termina un camino sin return.
SIN_RETURN = {
    "siempre_retorna": ("def f(x):\n    return x\n", []),
    "if_sin_else": ("def f(x):\n    if x:\n        return 1\n", [2]),
    "if_sin_else_con_mas_codigo": ("def f(x):\n    if x:\n        return 1\n    print(x)\n", [4]),
    "ambas_ramas_retornan": (
        "def f(x):\n    if x:\n        return 1\n    else:\n        return 2\n", []),
    "termina_con_raise": ("def f(x):\n    if x:\n        return 1\n    raise ValueError\n", []),
    "nunca_devuelve_valor": ("def f(x):\n    if x:\n        return\n    print(x)\n", []),
    "break_al_final": (
        "def f(x):\n    for i in x:\n        if i:\n            return i\n        break\n", [2, 5]),
    "varios_caminos": (
        "def f(x):\n    if x == 1:\n        return 1\n    elif x == 2:\n        print(x)\n", [4, 5]),
    "return_por_finally": (
        "def f(x):\n    try:\n        return x\n    finally:\n        print(x)\n", []),
    "finally_con_salida_normal": (
        "def f(x):\n    try:\n        if x:\n            return x\n    finally:\n        print(x)\n", [6]),
    "except_sin_return": (
        "def f(x):\n    try:\n        return x()\n    except E:\n        print(x)\n", [5]),
    "codigo_muerto_al_final": ("def f(x):\n    return x\n    print(x)\n", []),
}


@pytest.mark.parametrize(("codigo", "lineas"), SIN_RETURN.values(), ids=SIN_RETURN)
def test_caminos_sin_return(codigo, lineas):
    assert sorted(n.linea for n in caminos_sin_return(cfg_de(codigo))) == lineas


def _analisis_estrella():
    codigo = leer_codigo(RAIZ / "examples" / "estrella.py")
    return [analizar(cfg) for cfg in construir_cfgs(parsear(codigo))]


def test_reporte_json():
    datos = json.loads(reporte_json("estrella.py", _analisis_estrella()))
    assert datos["archivo"] == "estrella.py"
    funciones = {f["nombre"]: f for f in datos["funciones"]}
    assert funciones["clasificar"] == {
        "nombre": "clasificar",
        "linea": 42,
        "complejidad": 3,
        "decisiones": 2,
        "inalcanzables": [],
        "caminos_sin_return": [{"linea": 47, "texto": 'print("nota baja, sin clasificar")'}],
    }
    assert [n["linea"] for n in funciones["buscar"]["inalcanzables"]] == [36, 39]


def test_reporte_de_texto():
    texto = reporte_texto("estrella.py", _analisis_estrella())
    assert texto.startswith("Archivo: estrella.py\n\n<module>\n  Complejidad ciclomática: 1\n")
    assert "buscar (línea 32)\n  Complejidad ciclomática: 3\n" in texto
    assert '    línea 36: print("esto nunca se imprime")\n' in texto
    assert "un camino termina sin return, después de la línea 47" in texto
