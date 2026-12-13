"""Detección de caminos que terminan una función sin pasar por un return.

En Python esos caminos devuelven None. Si en otros casos la función devuelve un valor,
suele ser un descuido.
"""

from cfgpy.cfg.model import CFG, Node, TipoNodo

# Motivos con los que se llega a EXIT de forma explícita.
_SALIDAS_EXPLICITAS = {"return", "raise"}


def caminos_sin_return(cfg: CFG) -> list[Node]:
    """Último nodo de cada camino que llega a EXIT sin return ni raise.

    Solo se analizan las funciones con algún `return <valor>`; en las demás, terminar sin
    return es lo normal.

    Se mira el motivo de la arista que entra a EXIT, no los nodos del camino. Así el
    resultado es correcto con un finally: un return que pasa por él conserva su motivo, y el
    finally solo tiene la salida "normal" si algún camino puede llegar a su final sin saltar.
    """
    devuelve_valor = any(
        nodo.tipo is TipoNodo.RETURN and nodo.texto != "return" for nodo in cfg.nodos.values()
    )
    if not devuelve_valor:
        return []

    vivos = cfg.alcanzables_desde(cfg.entry)
    return [
        cfg.nodos[arista.origen]
        for arista in cfg.entrantes(cfg.exit)
        # Sin motivos es flujo lineal hasta el final de la función.
        if arista.origen in vivos and not (arista.motivos and _SALIDAS_EXPLICITAS.issuperset(arista.motivos))
    ]
