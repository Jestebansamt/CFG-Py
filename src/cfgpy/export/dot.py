"""Exporta uno o varios CFG al formato DOT de Graphviz."""

from cfgpy.cfg.model import CFG, TipoNodo
from cfgpy.export.etiquetas import etiqueta_nodo

_FORMAS = {
    TipoNodo.ENTRY: "oval",
    TipoNodo.EXIT: "oval",
    TipoNodo.CONDITION: "diamond",
    TipoNodo.LOOP: "diamond",
}


def escapar(texto: str) -> str:
    """Escapa un texto para usarlo entre comillas en DOT."""
    return texto.replace("\\", "\\\\").replace('"', '\\"')


def a_dot(cfgs: list[CFG]) -> str:
    """Genera un grafo dirigido con un cluster por función."""
    lineas = [
        "digraph CFG {",
        '    charset="UTF-8";',
        "    rankdir=TB;",
        '    node [shape=box, fontname="Consolas"];',
        '    edge [fontname="Consolas"];',
    ]
    for i, cfg in enumerate(cfgs):
        prefijo = f"f{i}n"
        alcanzables = cfg.alcanzables_desde(cfg.entry)
        lineas.append(f"    subgraph cluster_{i} {{")
        lineas.append(f'        label="{escapar(cfg.nombre)}";')
        for nodo in cfg.nodos.values():
            atributos = [
                f'label="{escapar(etiqueta_nodo(nodo))}"',
                f"shape={_FORMAS.get(nodo.tipo, 'box')}",
            ]
            if nodo.id not in alcanzables:
                atributos.append('style=dashed, color="#dd3333"')
            lineas.append(f"        {prefijo}{nodo.id} [{', '.join(atributos)}];")
        for a in cfg.aristas:
            etiqueta = f' [label="{escapar(a.etiqueta)}"]' if a.etiqueta else ""
            lineas.append(f"        {prefijo}{a.origen} -> {prefijo}{a.destino}{etiqueta};")
        lineas.append("    }")
    lineas.append("}")
    return "\n".join(lineas) + "\n"
