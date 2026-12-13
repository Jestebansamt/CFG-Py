"""Reúne los análisis de cada función en un reporte, en texto o en JSON."""

import json
from dataclasses import dataclass

from cfgpy.analysis.cyclomatic import complejidad, decisiones
from cfgpy.analysis.missing_return import caminos_sin_return
from cfgpy.analysis.unreachable import nodos_inalcanzables
from cfgpy.cfg.model import CFG, Node


@dataclass(frozen=True)
class AnalisisFuncion:
    """Resultado de todos los análisis sobre el CFG de una función."""

    cfg: CFG
    complejidad: int
    decisiones: int
    inalcanzables: list[Node]
    sin_return: list[Node]


def analizar(cfg: CFG) -> AnalisisFuncion:
    return AnalisisFuncion(
        cfg=cfg,
        complejidad=complejidad(cfg),
        decisiones=decisiones(cfg),
        inalcanzables=nodos_inalcanzables(cfg),
        sin_return=caminos_sin_return(cfg),
    )


def _ubicacion(nodo: Node) -> dict:
    return {"linea": nodo.linea, "texto": nodo.texto}


def a_diccionario(analisis: AnalisisFuncion) -> dict:
    """Datos de una función listos para convertirse a JSON."""
    return {
        "nombre": analisis.cfg.nombre,
        "linea": analisis.cfg.entry.linea,
        "complejidad": analisis.complejidad,
        "decisiones": analisis.decisiones,
        "inalcanzables": [_ubicacion(n) for n in analisis.inalcanzables],
        "caminos_sin_return": [_ubicacion(n) for n in analisis.sin_return],
    }


def reporte_json(archivo: str, analisis: list[AnalisisFuncion]) -> str:
    datos = {"archivo": archivo, "funciones": [a_diccionario(a) for a in analisis]}
    return json.dumps(datos, ensure_ascii=False, indent=2) + "\n"


def reporte_texto(archivo: str, analisis: list[AnalisisFuncion]) -> str:
    """Resumen legible, con una sección por función."""
    lineas = [f"Archivo: {archivo}"]
    for a in analisis:
        inicio = f" (línea {a.cfg.entry.linea})" if a.cfg.entry.linea else ""
        lineas += ["", f"{a.cfg.nombre}{inicio}", f"  Complejidad ciclomática: {a.complejidad}"]
        if a.inalcanzables:
            lineas.append(f"  Código inalcanzable: {len(a.inalcanzables)} sentencia(s)")
            lineas += [f"    línea {n.linea}: {_en_una_linea(n)}" for n in a.inalcanzables]
        for n in a.sin_return:
            lineas.append(
                f"  Advertencia: un camino termina sin return, después de la línea {n.linea}: "
                f"{_en_una_linea(n)}"
            )
    return "\n".join(lineas) + "\n"


def _en_una_linea(nodo: Node) -> str:
    return " ".join(nodo.texto.split())
