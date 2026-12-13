"""Funciones de apoyo para los tests del builder."""

from pathlib import Path

from cfgpy.cfg.builder import construir_cfgs
from cfgpy.cfg.model import CFG
from cfgpy.parser import leer_codigo, parsear

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = sorted((RAIZ / "examples").glob("*.py"))


def cfg_de(codigo: str, nombre: str = "f") -> CFG:
    """CFG de la función `nombre` dentro de `codigo`."""
    return {cfg.nombre: cfg for cfg in construir_cfgs(parsear(codigo))}[nombre]


def cfg_de_ejemplo(archivo: str, nombre: str) -> CFG:
    """CFG de una función de examples/<archivo>.py."""
    return cfg_de(leer_codigo(RAIZ / "examples" / f"{archivo}.py"), nombre)


def aristas(cfg: CFG) -> list[tuple]:
    """Aristas como (origen, destino) o (origen, destino, etiqueta), usando los textos.

    Es una lista ordenada y no un conjunto para que una arista repetida haga fallar el test.
    """
    return sorted(
        (cfg.nodos[a.origen].texto, cfg.nodos[a.destino].texto) + ((a.etiqueta,) if a.etiqueta else ())
        for a in cfg.aristas
    )


def inalcanzables(cfg: CFG) -> list[str]:
    """Textos de los nodos que no se alcanzan desde ENTRY."""
    vivos = cfg.alcanzables_desde(cfg.entry)
    return [n.texto for n in cfg.nodos.values() if n.id not in vivos]
