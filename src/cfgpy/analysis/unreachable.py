"""Detección de código inalcanzable."""

from cfgpy.cfg.model import CFG, TIPOS_ARTIFICIALES, Node


def nodos_inalcanzables(cfg: CFG) -> list[Node]:
    """Sentencias que un BFS desde ENTRY no visita, en el orden del código.

    No basta con buscar nodos sin predecesores: la segunda sentencia después de un return
    tiene como predecesora a la primera, y aun así nunca se ejecuta.
    """
    vivos = cfg.alcanzables_desde(cfg.entry)
    muertos = [
        nodo
        for nodo in cfg.nodos.values()
        if nodo.id not in vivos and nodo.tipo not in TIPOS_ARTIFICIALES
    ]
    return sorted(muertos, key=lambda nodo: nodo.linea)
