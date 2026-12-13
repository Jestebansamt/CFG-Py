"""Pruebas del builder: funciones, flujo lineal y condicionales.

Cada test compara TODAS las aristas del grafo con las esperadas.
"""

import pytest
from ayudas import RAIZ, aristas, cfg_de, cfg_de_ejemplo

from cfgpy.cfg.builder import construir_cfgs
from cfgpy.cfg.model import TipoNodo
from cfgpy.parser import leer_codigo, parsear


def test_un_cfg_por_funcion_mas_el_del_modulo():
    cfgs = construir_cfgs(parsear(leer_codigo(RAIZ / "examples" / "lineal.py")))
    assert [c.nombre for c in cfgs] == [
        "<module>",
        "area",
        "Cuenta.depositar",
        "externa",
        "externa.interna",
    ]


def test_flujo_lineal():
    assert aristas(cfg_de_ejemplo("lineal", "area")) == sorted([
        ("ENTRY", "cuadrado = radio ** 2"),
        ("cuadrado = radio ** 2", "resultado = math.pi * cuadrado"),
        ("resultado = math.pi * cuadrado", "print(round(resultado, 2))"),
        ("print(round(resultado, 2))", "EXIT"),
    ])


def test_modulo_trata_funciones_y_clases_como_sentencias():
    assert aristas(cfg_de_ejemplo("lineal", "<module>")) == sorted([
        ("ENTRY", "import math"),
        ("import math", "def area(radio)"),
        ("def area(radio)", "class Cuenta"),
        ("class Cuenta", "def externa()"),
        ("def externa()", "area(2)"),
        ("area(2)", "Cuenta().depositar(50)"),
        ("Cuenta().depositar(50)", "externa()"),
        ("externa()", "EXIT"),
    ])


def test_la_funcion_anidada_no_interrumpe_a_la_externa():
    assert aristas(cfg_de_ejemplo("lineal", "externa")) == sorted([
        ("ENTRY", "def interna()"),
        ("def interna()", 'print("externa")'),
        ('print("externa")', "interna()"),
        ("interna()", "EXIT"),
    ])


def test_archivo_vacio():
    assert aristas(cfg_de("", "<module>")) == [("ENTRY", "EXIT")]


def test_varias_sentencias_en_una_linea():
    assert aristas(cfg_de("def f(): a = 1; b = 2\n")) == sorted([
        ("ENTRY", "a = 1"), ("a = 1", "b = 2"), ("b = 2", "EXIT"),
    ])


def test_if_sin_else():
    assert aristas(cfg_de_ejemplo("if_elif_else", "solo_if")) == sorted([
        ("ENTRY", "if x > 0"),
        ("if x > 0", 'print("positivo")', "True"),
        ("if x > 0", 'print("fin")', "False"),
        ('print("positivo")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_if_else():
    assert aristas(cfg_de_ejemplo("if_elif_else", "if_else")) == sorted([
        ("ENTRY", "if x % 2 == 0"),
        ("if x % 2 == 0", 'print("par")', "True"),
        ("if x % 2 == 0", 'print("impar")', "False"),
        ('print("par")', 'print("fin")'),
        ('print("impar")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_elif_encadenado():
    assert aristas(cfg_de_ejemplo("if_elif_else", "cadena")) == sorted([
        ("ENTRY", "if nota >= 4.5"),
        ("if nota >= 4.5", 'print("excelente")', "True"),
        ("if nota >= 4.5", "elif nota >= 3", "False"),
        ("elif nota >= 3", 'print("aprueba")', "True"),
        ("elif nota >= 3", "elif nota >= 2", "False"),
        ("elif nota >= 2", 'print("habilita")', "True"),
        ("elif nota >= 2", 'print("reprueba")', "False"),
        ('print("excelente")', 'print("fin")'),
        ('print("aprueba")', 'print("fin")'),
        ('print("habilita")', 'print("fin")'),
        ('print("reprueba")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_elif_sin_else_al_final_de_la_funcion():
    assert aristas(cfg_de_ejemplo("if_elif_else", "sin_else")) == sorted([
        ("ENTRY", "if x == 1"),
        ("if x == 1", 'print("uno")', "True"),
        ("if x == 1", "elif x == 2", "False"),
        ("elif x == 2", 'print("dos")', "True"),
        ("elif x == 2", "EXIT", "False"),
        ('print("uno")', "EXIT"),
        ('print("dos")', "EXIT"),
    ])


def test_match_como_cadena_de_condiciones():
    assert aristas(cfg_de_ejemplo("casos_match", "describir")) == sorted([
        ("ENTRY", "match valor"),
        ("match valor", "case 0"),
        ("case 0", 'print("cero")', "True"),
        ("case 0", "case [a, b] if a == b", "False"),
        ("case [a, b] if a == b", 'print("par de iguales")', "True"),
        ("case [a, b] if a == b", 'print("otro")', "False"),
        ('print("cero")', 'print("fin")'),
        ('print("par de iguales")', 'print("fin")'),
        ('print("otro")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_los_nodos_guardan_tipo_y_linea():
    cfg = cfg_de("x = 1\n\ndef f(a):\n    if a:\n        b = 1\n    elif c:\n        d = 1\n")
    datos = {n.texto: (n.tipo, n.linea) for n in cfg.nodos.values()}
    assert datos == {
        "ENTRY": (TipoNodo.ENTRY, 3),
        "EXIT": (TipoNodo.EXIT, None),
        "if a": (TipoNodo.CONDITION, 4),
        "b = 1": (TipoNodo.STATEMENT, 5),
        "elif c": (TipoNodo.CONDITION, 6),
        "d = 1": (TipoNodo.STATEMENT, 7),
    }


def test_el_texto_no_incluye_comentarios_ni_saltos_de_linea():
    cfg = cfg_de("def f():\n    g(\n        a,  # uno\n        b,\n    )  # dos\n    x = '  # no  '\n")
    assert [n.texto for n in cfg.nodos.values()][2:] == ["g(a, b,)", "x = '  # no  '"]


def test_decoradores_y_async():
    codigo = "@d\nasync def f():\n    async for x in y:\n        await x\n"
    assert "async def f()" in [n.texto for n in cfg_de(codigo, "<module>").nodos.values()]
    assert aristas(cfg_de(codigo)) == sorted([
        ("ENTRY", "async for x in y"),
        ("async for x in y", "await x", "True"),
        ("await x", "async for x in y"),
        ("async for x in y", "EXIT", "False"),
    ])


def test_codigo_con_errores_no_se_construye():
    with pytest.raises(ValueError, match="línea 1"):
        construir_cfgs(parsear("def f(:\n    pass\n"))
