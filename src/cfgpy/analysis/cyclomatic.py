"""Complejidad ciclomática de McCabe, calculada de dos maneras.

Solo se tienen en cuenta los nodos alcanzables: el código muerto no agrega caminos.
"""

from cfgpy.cfg.model import CFG


def complejidad(cfg: CFG) -> int:
    """M = E - N + 2, la fórmula de McCabe para un grafo con una entrada y una salida."""
    vivos = cfg.alcanzables_desde(cfg.entry)
    # Una arista que sale de un nodo alcanzable llega siempre a otro alcanzable.
    aristas = sum(1 for a in cfg.aristas if a.origen in vivos)
    return aristas - len(vivos) + 2


def decisiones(cfg: CFG) -> int:
    """Suma de (salidas - 1) de cada nodo alcanzable: cuántas veces se puede elegir.

    Un if aporta 1. También deciden una sentencia de un try, que puede seguir o saltar a un
    except, y el final de un finally compartido, que puede tener varios destinos.

    Verificación cruzada: complejidad(cfg) == decisiones(cfg) + 1.
    """
    vivos = cfg.alcanzables_desde(cfg.entry)
    return sum(
        len(cfg.sucesores(nodo)) - 1
        for nodo in cfg.nodos.values()
        if nodo.id in vivos and nodo != cfg.exit
    )
