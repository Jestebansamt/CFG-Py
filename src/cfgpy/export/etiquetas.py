"""Texto visible de los nodos, compartido por los exportadores Mermaid y DOT."""

from cfgpy.cfg.model import Node, TipoNodo

LARGO_MAXIMO = 60


def etiqueta_nodo(nodo: Node) -> str:
    """Devuelve "L12: x = 1" en una sola línea, recortada si es muy larga."""
    texto = " ".join(nodo.texto.split())
    if len(texto) > LARGO_MAXIMO:
        texto = texto[: LARGO_MAXIMO - 1] + "…"
    if nodo.linea is None or nodo.tipo is TipoNodo.ENTRY:
        return texto
    return f"L{nodo.linea}: {texto}"
