"""Serializa un CFG a datos simples, para enviarlo a la interfaz web."""

from cfgpy.cfg.model import CFG


def a_diccionario(cfg: CFG) -> dict:
    """Nodos y aristas del grafo, listos para convertirse a JSON."""
    vivos = cfg.alcanzables_desde(cfg.entry)
    return {
        "entry": cfg.entry.id,
        "exit": cfg.exit.id,
        "nodos": [
            {
                "id": nodo.id,
                "tipo": nodo.tipo.value,
                "texto": nodo.texto,
                "linea": nodo.linea,
                "alcanzable": nodo.id in vivos,
                # Si aquí termina un finally que reanuda saltos, el id de ese finally.
                "cierra_finally": cfg.finales_de_finally.get(nodo.id),
            }
            for nodo in cfg.nodos.values()
        ],
        "aristas": [
            {
                "origen": arista.origen,
                "destino": arista.destino,
                "etiqueta": arista.etiqueta,
                "motivos": list(arista.motivos),
            }
            for arista in cfg.aristas
        ],
    }
