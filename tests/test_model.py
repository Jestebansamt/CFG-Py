"""Pruebas del modelo del CFG."""

import ast
from pathlib import Path

import pytest

from cfgpy.cfg import model
from cfgpy.cfg.model import CFG, Edge, TipoNodo


def test_un_cfg_nuevo_tiene_entry_y_exit():
    cfg = CFG("f", 7)
    assert cfg.entry.tipo is TipoNodo.ENTRY
    assert cfg.entry.linea == 7
    assert cfg.exit.tipo is TipoNodo.EXIT
    assert list(cfg.nodos.values()) == [cfg.entry, cfg.exit]
    assert cfg.aristas == []


def test_los_nodos_guardan_tipo_texto_y_linea():
    cfg = CFG("f")
    nodo = cfg.agregar_nodo(TipoNodo.STATEMENT, "x = 1", 3)
    assert (nodo.tipo, nodo.texto, nodo.linea) == (TipoNodo.STATEMENT, "x = 1", 3)
    assert cfg.nodos[nodo.id] is nodo


def test_sucesores_y_predecesores(cfg_manual):
    condicion, retorno, imprime, final = (cfg_manual.nodos[i] for i in (2, 3, 4, 5))
    assert cfg_manual.sucesores(condicion) == [retorno, imprime]
    assert cfg_manual.predecesores(condicion) == [cfg_manual.entry]
    assert cfg_manual.sucesores(cfg_manual.exit) == []
    assert retorno in cfg_manual.predecesores(cfg_manual.exit)
    assert final in cfg_manual.predecesores(cfg_manual.exit)


def test_las_aristas_paralelas_se_fusionan_sumando_motivos():
    cfg = CFG("f")
    for etiqueta in ("return", "return", "raise", "return"):
        cfg.agregar_arista(cfg.entry, cfg.exit, etiqueta)
    assert cfg.aristas == [Edge(0, 1, ("return", "raise"))]
    assert cfg.aristas[0].etiqueta == "return / raise"
    assert cfg.sucesores(cfg.entry) == [cfg.exit]


@pytest.mark.parametrize(
    ("etiquetas", "combinada"),
    [
        ([None], None),
        ([None, None], None),
        ([None, "excepción"], "normal / excepción"),
        (["continue", None], "continue / normal"),
        (["continue", "normal", None], "continue / normal"),
    ],
)
def test_una_arista_sin_etiqueta_se_fusiona_como_flujo_normal(etiquetas, combinada):
    cfg = CFG("f")
    for etiqueta in etiquetas:
        cfg.agregar_arista(cfg.entry, cfg.exit, etiqueta)
    assert [a.etiqueta for a in cfg.aristas] == [combinada]


def test_no_se_pueden_conectar_nodos_de_otro_cfg():
    cfg, otro = CFG("f"), CFG("g")
    ajeno = otro.agregar_nodo(TipoNodo.STATEMENT, "x = 1", 1)
    with pytest.raises(ValueError):
        cfg.agregar_arista(cfg.entry, ajeno)


def test_alcanzables_desde_entry(cfg_manual):
    muerto = 6
    assert cfg_manual.alcanzables_desde(cfg_manual.entry) == set(cfg_manual.nodos) - {muerto}


def test_alcanzables_termina_aunque_haya_ciclos():
    cfg = CFG("f")
    bucle = cfg.agregar_nodo(TipoNodo.LOOP, "while x", 1)
    cfg.agregar_arista(cfg.entry, bucle)
    cfg.agregar_arista(bucle, bucle, "True")
    cfg.agregar_arista(bucle, cfg.exit, "False")
    assert cfg.alcanzables_desde(cfg.entry) == {cfg.entry.id, bucle.id, cfg.exit.id}


def test_el_modelo_no_importa_antlr():
    """Regla de arquitectura: el modelo es independiente de ANTLR."""
    arbol = ast.parse(Path(model.__file__).read_text("utf-8"))
    importados = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            importados.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            importados.add(nodo.module)
    assert not [m for m in importados if m.startswith(("antlr4", "cfgpy"))]
