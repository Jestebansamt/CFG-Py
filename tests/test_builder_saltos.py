"""Pruebas del builder: break, continue, return y el código muerto que dejan."""

import pytest
from ayudas import aristas, cfg_de, cfg_de_ejemplo, inalcanzables

from cfgpy.cfg.builder import ErrorSemantico
from cfgpy.cfg.model import TipoNodo


def test_break_y_continue_afectan_al_bucle_mas_interno():
    assert aristas(cfg_de_ejemplo("saltos_anidados", "buscar")) == sorted([
        ("ENTRY", "for fila in filas"),
        ("for fila in filas", "for dato in fila", "True"),
        ("for dato in fila", "if dato < 0", "True"),
        ("if dato < 0", "continue", "True"),
        ("continue", "for dato in fila", "continue"),
        ("if dato < 0", "if dato == 0", "False"),
        ("if dato == 0", "break", "True"),
        ("break", 'print("fin de fila")', "break"),
        ("if dato == 0", "print(dato)", "False"),
        ("print(dato)", "for dato in fila"),
        ("for dato in fila", 'print("fin de fila")', "False"),
        ('print("fin de fila")', "for fila in filas"),
        ("for fila in filas", 'print("fin")', "False"),
        ('print("fin")', "EXIT"),
    ])


def test_saltos_del_bucle_externo_y_del_interno():
    """Hay dos break: el del for lleva al segundo if y el del while, a la salida."""
    cfg = cfg_de_ejemplo("saltos_anidados", "externo_e_interno")
    assert aristas(cfg) == sorted([
        ("ENTRY", "while n > 0"),
        ("while n > 0", "n = n - 1", "True"),
        ("n = n - 1", "if n == 3"),
        ("if n == 3", "continue", "True"),
        ("continue", "while n > 0", "continue"),
        ("if n == 3", "for i in range(n)", "False"),
        ("for i in range(n)", "if i == 1", "True"),
        ("if i == 1", "break", "True"),
        ("break", "if n == 1", "break"),
        ("if i == 1", "for i in range(n)", "False"),
        ("for i in range(n)", "if n == 1", "False"),
        ("if n == 1", "break", "True"),
        ("break", 'print("listo", n)', "break"),
        ("if n == 1", "while n > 0", "False"),
        ("while n > 0", 'print("listo", n)', "False"),
        ('print("listo", n)', "EXIT"),
    ])
    destinos = {n.linea: cfg.sucesores(n)[0].texto for n in cfg.nodos.values() if n.tipo is TipoNodo.BREAK}
    assert destinos == {23: "if n == 1", 25: 'print("listo", n)'}


def test_break_no_pasa_por_el_else_del_for():
    assert aristas(cfg_de_ejemplo("for_else_break", "es_primo")) == sorted([
        ("ENTRY", "for d in range(2, n)"),
        ("for d in range(2, n)", "if n % d == 0", "True"),
        ("if n % d == 0", 'print("divisible por", d)', "True"),
        ('print("divisible por", d)', "break"),
        ("break", 'print("fin")', "break"),
        ("if n % d == 0", "for d in range(2, n)", "False"),
        ("for d in range(2, n)", 'print("es primo")', "False"),
        ('print("es primo")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_break_no_pasa_por_el_else_del_while():
    assert aristas(cfg_de_ejemplo("for_else_break", "buscar_divisor")) == sorted([
        ("ENTRY", "d = 2"),
        ("d = 2", "while d < n"),
        ("while d < n", "if n % d == 0", "True"),
        ("if n % d == 0", 'print("divisor", d)', "True"),
        ('print("divisor", d)', "break"),
        ("break", 'print("fin")', "break"),
        ("if n % d == 0", "d = d + 1", "False"),
        ("d = d + 1", "while d < n"),
        ("while d < n", 'print("sin divisores")', "False"),
        ('print("sin divisores")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_break_en_el_else_es_del_bucle_externo():
    codigo = (
        "def f():\n"
        "    while a:\n"
        "        while b:\n"
        "            x()\n"
        "        else:\n"
        "            break\n"
        "    y()\n"
    )
    assert ("break", "y()", "break") in aristas(cfg_de(codigo))


def test_return_a_mitad_de_funcion():
    assert aristas(cfg_de_ejemplo("return_temprano", "dividir")) == sorted([
        ("ENTRY", "if b == 0"),
        ("if b == 0", 'print("no se puede")', "True"),
        ('print("no se puede")', "return None"),
        ("return None", "EXIT", "return"),
        ("if b == 0", "cociente = a / b", "False"),
        ("cociente = a / b", "return cociente"),
        ("return cociente", "EXIT", "return"),
    ])


def test_codigo_muerto_tras_return():
    """La primera sentencia muerta no tiene predecesores; entre ellas sí se encadenan."""
    cfg = cfg_de_ejemplo("codigo_muerto", "tras_return")
    assert aristas(cfg) == sorted([
        ("ENTRY", "return x + 1"),
        ("return x + 1", "EXIT", "return"),
        ('print("nunca 1")', 'print("nunca 2")'),
        ('print("nunca 2")', "EXIT"),
    ])
    assert inalcanzables(cfg) == ['print("nunca 1")', 'print("nunca 2")']


@pytest.mark.parametrize(
    ("funcion", "primera_muerta", "muertas"),
    [
        ("tras_return", 'print("nunca 1")', 2),
        ("tras_break", 'print("nunca")', 1),
        ("tras_continue", "if d > 0", 2),
        ("ambas_ramas", 'print("nunca")', 1),
    ],
)
def test_la_sentencia_tras_un_salto_no_tiene_predecesores(funcion, primera_muerta, muertas):
    cfg = cfg_de_ejemplo("codigo_muerto", funcion)
    nodo = next(n for n in cfg.nodos.values() if n.texto == primera_muerta)
    assert cfg.predecesores(nodo) == []
    assert inalcanzables(cfg)[0] == primera_muerta
    assert len(inalcanzables(cfg)) == muertas


def test_yield_no_interrumpe_el_flujo():
    assert aristas(cfg_de("def f():\n    yield 1\n    x = 2\n")) == sorted([
        ("ENTRY", "yield 1"), ("yield 1", "x = 2"), ("x = 2", "EXIT"),
    ])


@pytest.mark.parametrize("codigo", ["x = 1\nbreak\n", "while a:\n    def g():\n        continue\n"])
def test_salto_fuera_de_un_bucle(codigo):
    with pytest.raises(ErrorSemantico, match="fuera de un bucle"):
        cfg_de(codigo, "<module>")
