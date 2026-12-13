"""Pruebas de los exportadores Mermaid y DOT con un CFG armado a mano."""

from cfgpy.cfg.model import CFG, TipoNodo
from cfgpy.export import dot, mermaid
from cfgpy.export.dot import a_dot
from cfgpy.export.etiquetas import LARGO_MAXIMO, etiqueta_nodo
from cfgpy.export.mermaid import a_mermaid


def test_mermaid_completo(cfg_manual):
    assert a_mermaid([cfg_manual]) == """\
flowchart TD
    subgraph f0["saluda"]
        f0n0(["ENTRY"])
        f0n1(["EXIT"])
        f0n2{"L2: if x == #34;a#34; and x #60; 3"}
        f0n3["L3: return #34;#60;b#62;#34;"]
        f0n4["L4: print(x)"]
        f0n5["L5: return 0"]
        f0n6["L6: print(#34;nunca#34;)"]:::inalcanzable
        f0n0 --> f0n2
        f0n2 -->|"True"| f0n3
        f0n2 -->|"False"| f0n4
        f0n3 -->|"return"| f0n1
        f0n4 --> f0n5
        f0n5 -->|"return"| f0n1
        f0n6 --> f0n1
    end
    classDef inalcanzable stroke:#d33,stroke-width:2px,stroke-dasharray:5 5
"""


def test_dot_completo(cfg_manual):
    assert a_dot([cfg_manual]) == """\
digraph CFG {
    charset="UTF-8";
    rankdir=TB;
    node [shape=box, fontname="Consolas"];
    edge [fontname="Consolas"];
    subgraph cluster_0 {
        label="saluda";
        f0n0 [label="ENTRY", shape=oval];
        f0n1 [label="EXIT", shape=oval];
        f0n2 [label="L2: if x == \\"a\\" and x < 3", shape=diamond];
        f0n3 [label="L3: return \\"<b>\\"", shape=box];
        f0n4 [label="L4: print(x)", shape=box];
        f0n5 [label="L5: return 0", shape=box];
        f0n6 [label="L6: print(\\"nunca\\")", shape=box, style=dashed, color="#dd3333"];
        f0n0 -> f0n2;
        f0n2 -> f0n3 [label="True"];
        f0n2 -> f0n4 [label="False"];
        f0n3 -> f0n1 [label="return"];
        f0n4 -> f0n5;
        f0n5 -> f0n1 [label="return"];
        f0n6 -> f0n1;
    }
}
"""


def test_los_bucles_tambien_son_rombos():
    cfg = CFG("f")
    cfg.agregar_nodo(TipoNodo.LOOP, "while x", 1)
    assert 'f0n2{"L1: while x"}' in a_mermaid([cfg])
    assert "shape=diamond" in a_dot([cfg])


def test_varias_funciones_no_repiten_ids():
    cfgs = [CFG("f"), CFG("g")]
    assert 'f0n0(["ENTRY"])' in a_mermaid(cfgs)
    assert 'f1n0(["ENTRY"])' in a_mermaid(cfgs)
    assert "subgraph cluster_1 {" in a_dot(cfgs)


def test_escape_de_mermaid():
    assert mermaid.escapar('"') == "#34;"
    assert mermaid.escapar("a # b") == "a #35; b"
    assert mermaid.escapar("__init__") == "#95;#95;init#95;#95;"
    assert mermaid.escapar("mi_variable") == "mi_variable"
    assert mermaid.escapar(r"\n") == "#92;n"


def test_escape_de_dot():
    # La barra se escapa antes que las comillas; al revés quedaría mal formado.
    assert dot.escapar(r'"\n"') == r'\"\\n\"'


def test_las_etiquetas_van_en_una_linea_y_se_recortan():
    cfg = CFG("f")
    docstring = cfg.agregar_nodo(TipoNodo.STATEMENT, '"""Uno\n    dos"""', 2)
    largo = cfg.agregar_nodo(TipoNodo.STATEMENT, "x = " + "1" * 200, 3)
    assert etiqueta_nodo(docstring) == 'L2: """Uno dos"""'
    assert etiqueta_nodo(largo).endswith("…")
    assert len(etiqueta_nodo(largo)) == LARGO_MAXIMO + len("L3: ")
