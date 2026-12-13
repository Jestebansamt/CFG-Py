"""Pruebas del builder: try/except/else/finally, raise y with."""

import pytest
from ayudas import aristas, cfg_de, cfg_de_ejemplo, inalcanzables

from cfgpy.cfg.builder import ErrorSemantico


def test_try_except_else_finally():
    div, dividio = "r = a / b", 'print("dividio")'
    cero, tipos = "except ZeroDivisionError", "except TypeError as e"
    m_cero, m_tipos = 'print("division por cero")', 'print("tipos", type(e).__name__)'
    otro, limpieza = 'print("sin errores", r)', 'print("limpieza")'
    assert aristas(cfg_de_ejemplo("excepciones", "completo")) == sorted([
        ("ENTRY", "try"),
        ("try", div),
        (div, dividio),
        # Cada sentencia del try puede saltar a cada except.
        (div, cero, "except ZeroDivisionError"),
        (div, tipos, "except TypeError"),
        (dividio, cero, "except ZeroDivisionError"),
        (dividio, tipos, "except TypeError"),
        (cero, m_cero),
        (tipos, m_tipos),
        # El else solo se alcanza desde el final normal del try.
        (dividio, otro),
        (otro, "finally"),
        (m_cero, "finally"),
        (m_tipos, "finally"),
        ("finally", limpieza),
        (limpieza, 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_raise_capturado():
    error = 'raise ValueError("negativo")'
    assert aristas(cfg_de_ejemplo("excepciones", "raise_capturado")) == sorted([
        ("ENTRY", "try"),
        ("try", "if x < 0"),
        ("if x < 0", error, "True"),
        (error, "except ValueError", "except ValueError"),
        ("if x < 0", 'print("valido")', "False"),
        ('print("valido")', "except ValueError", "except ValueError"),
        ("except ValueError", 'print("capturado")'),
        ('print("capturado")', "EXIT"),
        ('print("valido")', "EXIT"),
    ])


def test_raise_sin_capturar_va_a_exit():
    error = 'raise ValueError("negativo")'
    assert aristas(cfg_de_ejemplo("excepciones", "raise_sin_capturar")) == sorted([
        ("ENTRY", "if x < 0"),
        ("if x < 0", error, "True"),
        (error, "EXIT", "raise"),
        ("if x < 0", "return x", "False"),
        ("return x", "EXIT", "return"),
    ])


def test_with_es_flujo_lineal():
    abre = "with io.StringIO(texto) as archivo"
    assert aristas(cfg_de_ejemplo("excepciones", "leer")) == sorted([
        ("ENTRY", abre),
        (abre, "contenido = archivo.read()"),
        ("contenido = archivo.read()", "print(contenido)"),
        ("print(contenido)", "EXIT"),
    ])


def test_return_dentro_de_try_con_finally():
    """El return pasa por el finally y desde su final sigue hacia EXIT."""
    limpieza = 'print("limpieza")'
    assert aristas(cfg_de_ejemplo("try_finally", "return_en_try")) == sorted([
        ("ENTRY", "try"),
        ("try", "if x > 0"),
        ("if x > 0", 'return "positivo"', "True"),
        ("if x > 0", 'print("sigue")', "False"),
        ('return "positivo"', "finally", "return"),
        ('print("sigue")', "finally"),
        ("finally", limpieza),
        (limpieza, "EXIT", "return"),
        (limpieza, 'return "fin"', "normal"),
        ('return "fin"', "EXIT", "return"),
    ])


def test_break_y_continue_dentro_de_try_con_finally():
    bucle, revisado = "for d in datos", 'print("revisado", d)'
    assert aristas(cfg_de_ejemplo("try_finally", "saltos_en_bucle")) == sorted([
        ("ENTRY", bucle),
        (bucle, "try", "True"),
        ("try", "if d == 0"),
        ("if d == 0", "break", "True"),
        ("break", "finally", "break"),
        ("if d == 0", "if d < 0", "False"),
        ("if d < 0", "continue", "True"),
        ("continue", "finally", "continue"),
        ("if d < 0", "print(d)", "False"),
        ("print(d)", "finally"),
        ("finally", revisado),
        (revisado, 'print("fin")', "break"),
        (revisado, bucle, "continue / normal"),
        (bucle, 'print("fin")', "False"),
        ('print("fin")', "EXIT"),
    ])


def test_return_atraviesa_dos_finally():
    cfg = cfg_de_ejemplo("try_finally", "anidados")
    datos = [(cfg.nodos[a.origen].linea, cfg.nodos[a.destino].linea, a.etiqueta) for a in cfg.aristas]
    # 27 def, 28 try, 29 try, 30 return, 31 finally, 32 print, 33 finally, 34 print
    assert sorted(datos, key=str) == sorted([
        (27, 28, None),
        (28, 29, None),
        (29, 30, None),
        (30, 31, "return"),
        (31, 32, None),
        (32, 33, "return"),
        (33, 34, None),
        (34, None, "return"),
    ], key=str)


def test_break_no_pasa_por_un_finally_externo_al_bucle():
    codigo = (
        "def f():\n"
        "    try:\n"
        "        while a:\n"
        "            break\n"
        "        x()\n"
        "    finally:\n"
        "        z()\n"
    )
    assert ("break", "x()", "break") in aristas(cfg_de(codigo))


def test_un_salto_muerto_no_se_reanuda_desde_el_finally():
    """El break nunca se ejecuta: y() no debe parecer alcanzable por culpa del finally."""
    codigo = (
        "def f():\n"
        "    while a:\n"
        "        try:\n"
        "            return 1\n"
        "            break\n"
        "        finally:\n"
        "            z()\n"
        "        y()\n"
    )
    cfg = cfg_de(codigo)
    assert inalcanzables(cfg) == ["break", "y()"]
    assert [a for a in aristas(cfg) if a[0] == "z()"] == [("z()", "EXIT", "return")]


def test_codigo_despues_de_un_try_que_siempre_retorna():
    """El finally solo se reanuda hacia EXIT: lo que sigue al try queda inalcanzable."""
    cfg = cfg_de_ejemplo("finally_muerto", "f")
    limpieza, muerto = 'print("limpieza")', 'print("muerto")'
    assert aristas(cfg) == sorted([
        ("ENTRY", "try"),
        ("try", "return 1"),
        ("return 1", "finally", "return"),
        ("finally", limpieza),
        (limpieza, "EXIT", "return"),
        (muerto, "EXIT"),
    ])
    assert inalcanzables(cfg) == [muerto]


def test_return_en_el_finally_descarta_los_saltos_pendientes():
    codigo = "def f():\n    try:\n        raise E\n    finally:\n        return 2\n"
    assert aristas(cfg_de(codigo)) == sorted([
        ("ENTRY", "try"),
        ("try", "raise E"),
        ("raise E", "finally", "raise"),
        ("finally", "return 2"),
        ("return 2", "EXIT", "return"),
    ])


def test_finally_que_termina_en_un_if_usa_un_nodo_de_union():
    """Así la condición conserva exactamente sus dos salidas."""
    codigo = (
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    finally:\n"
        "        if a:\n"
        "            z()\n"
    )
    assert aristas(cfg_de(codigo)) == sorted([
        ("ENTRY", "try"),
        ("try", "return 1"),
        ("return 1", "finally", "return"),
        ("finally", "if a"),
        ("if a", "z()", "True"),
        ("if a", "fin de finally", "False"),
        ("z()", "fin de finally"),
        ("fin de finally", "EXIT", "return"),
    ])


def test_except_sin_tipo_y_raise_desde_un_manejador():
    codigo = (
        "def f():\n"
        "    try:\n"
        "        x()\n"
        "    except:\n"
        "        raise\n"
        "    finally:\n"
        "        z()\n"
    )
    assert aristas(cfg_de(codigo)) == sorted([
        ("ENTRY", "try"),
        ("try", "x()"),
        ("x()", "except", "except"),
        ("except", "raise"),
        ("raise", "finally", "raise"),
        ("x()", "finally"),
        ("finally", "z()"),
        ("z()", "EXIT", "raise / normal"),
    ])


def test_excepcion_interna_pasa_por_el_finally_hacia_el_except_externo():
    codigo = (
        "def f():\n"
        "    try:\n"
        "        try:\n"
        "            x()\n"
        "        finally:\n"
        "            z()\n"
        "    except E:\n"
        "        y()\n"
    )
    cfg = cfg_de(codigo)
    assert ("x()", "finally", "normal / excepción") in aristas(cfg)
    assert ("z()", "except E", "except E") in aristas(cfg)
    # x() no llega al except directamente: antes debe ejecutarse el finally interno.
    assert ("x()", "except E", "except E") not in aristas(cfg)


def test_un_except_es_alcanzable_aunque_el_try_no_tenga_que_lanzar():
    codigo = "def f():\n    while a:\n        try:\n            break\n        except E:\n            y()\n"
    cfg = cfg_de(codigo)
    assert ("try", "except E", "except E") in aristas(cfg)
    assert inalcanzables(cfg) == []


def test_una_funcion_dentro_de_un_try_no_usa_sus_except():
    codigo = "def f():\n    try:\n        def g():\n            raise E\n    except E:\n        pass\n"
    assert aristas(cfg_de(codigo, "f.g")) == [("ENTRY", "raise E"), ("raise E", "EXIT", "raise")]


def test_return_fuera_de_una_funcion():
    with pytest.raises(ErrorSemantico, match="fuera de una función"):
        cfg_de("x = 1\nreturn x\n", "<module>")
