"""Datos compartidos por los tests."""

import pytest

from cfgpy.cfg.model import CFG, TipoNodo


@pytest.fixture
def cfg_manual():
    """CFG armado a mano, sin parser. Equivale a:

    1  def saluda(x):
    2      if x == "a" and x < 3:
    3          return "<b>"
    4      print(x)
    5      return 0
    6      print("nunca")
    """
    cfg = CFG("saluda", 1)
    condicion = cfg.agregar_nodo(TipoNodo.CONDITION, 'if x == "a" and x < 3', 2)
    retorno = cfg.agregar_nodo(TipoNodo.RETURN, 'return "<b>"', 3)
    imprime = cfg.agregar_nodo(TipoNodo.STATEMENT, "print(x)", 4)
    final = cfg.agregar_nodo(TipoNodo.RETURN, "return 0", 5)
    muerto = cfg.agregar_nodo(TipoNodo.STATEMENT, 'print("nunca")', 6)
    cfg.agregar_arista(cfg.entry, condicion)
    cfg.agregar_arista(condicion, retorno, "True")
    cfg.agregar_arista(condicion, imprime, "False")
    cfg.agregar_arista(retorno, cfg.exit, "return")
    cfg.agregar_arista(imprime, final)
    cfg.agregar_arista(final, cfg.exit, "return")
    cfg.agregar_arista(muerto, cfg.exit)
    return cfg
