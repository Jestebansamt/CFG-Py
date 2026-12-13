"""Exporta uno o varios CFG a un diagrama de flujo de Mermaid."""

import re

from cfgpy.cfg.model import CFG, Node, TipoNodo
from cfgpy.export.etiquetas import etiqueta_nodo

# Delimitadores de cada forma en Mermaid: rombo, óvalo y rectángulo.
_ROMBO = ('{"', '"}')
_OVALO = ('(["', '"])')
_RECTANGULO = ('["', '"]')
_FORMAS = {
    TipoNodo.ENTRY: _OVALO,
    TipoNodo.EXIT: _OVALO,
    TipoNodo.CONDITION: _ROMBO,
    TipoNodo.LOOP: _ROMBO,
}

# Mermaid usa #codigo; para los caracteres que tienen significado propio. Además de las
# comillas y los de HTML se escapan los de Markdown, porque Mermaid lo interpreta dentro
# de las etiquetas (sin esto, __init__ saldría como "init" en negrita).
_ESCAPES = str.maketrans({c: f"#{ord(c)};" for c in '"#&<>*`~\\'})
# Un guion bajo entre letras (mi_variable) no es Markdown y se deja legible.
_GUION_BAJO_SUELTO = re.compile(r"(?<![^\W_])_|_(?![^\W_])")


def escapar(texto: str) -> str:
    """Escapa un texto para usarlo entre comillas en Mermaid."""
    return _GUION_BAJO_SUELTO.sub("#95;", texto.translate(_ESCAPES))


def _linea_nodo(prefijo: str, nodo: Node, alcanzable: bool) -> str:
    abre, cierra = _FORMAS.get(nodo.tipo, _RECTANGULO)
    clase = "" if alcanzable else ":::inalcanzable"
    return f"{prefijo}{nodo.id}{abre}{escapar(etiqueta_nodo(nodo))}{cierra}{clase}"


def a_mermaid(cfgs: list[CFG]) -> str:
    """Genera un diagrama con un subgrafo por función."""
    lineas = ["flowchart TD"]
    for i, cfg in enumerate(cfgs):
        # El prefijo evita que se repitan ids entre funciones.
        prefijo = f"f{i}n"
        alcanzables = cfg.alcanzables_desde(cfg.entry)
        lineas.append(f'    subgraph f{i}["{escapar(cfg.nombre)}"]')
        for nodo in cfg.nodos.values():
            lineas.append(f"        {_linea_nodo(prefijo, nodo, nodo.id in alcanzables)}")
        for a in cfg.aristas:
            flecha = f'-->|"{escapar(a.etiqueta)}"|' if a.etiqueta else "-->"
            lineas.append(f"        {prefijo}{a.origen} {flecha} {prefijo}{a.destino}")
        lineas.append("    end")
    lineas.append("    classDef inalcanzable stroke:#d33,stroke-width:2px,stroke-dasharray:5 5")
    return "\n".join(lineas) + "\n"
