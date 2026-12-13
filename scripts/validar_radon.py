"""Compara la complejidad ciclomática de CFG-Py con la de radon en todos los ejemplos.

Cada diferencia se descompone en causas. Si la suma de las causas no da la diferencia, el
script falla: ninguna queda sin explicar.

Uso: python scripts/validar_radon.py   (escribe docs/validacion_radon.md)
"""

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

from radon.visitors import ComplexityVisitor

from cfgpy.analysis.cyclomatic import complejidad
from cfgpy.cfg.builder import NOMBRE_MODULO, construir_cfgs
from cfgpy.cfg.model import CFG, TIPOS_DECISION, TipoNodo
from cfgpy.parser import leer_codigo, parsear

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "docs" / "validacion_radon.md"
FUNCIONES = (ast.FunctionDef, ast.AsyncFunctionDef)
BUCLES = (ast.For, ast.While, ast.AsyncFor)


@dataclass(frozen=True)
class Comparacion:
    archivo: str
    funcion: str
    propia: int
    radon: int
    causas: dict[str, int]  # causa -> cuánto aporta a (propia - radon)

    @property
    def diferencia(self) -> int:
        return self.propia - self.radon


def _complejidad_radon(codigo: str) -> dict[str, int]:
    """Complejidad de cada función según radon, con los nombres que usa CFG-Py."""
    resultado = {}

    def agregar(funcion, prefijo):
        nombre = f"{prefijo}{funcion.name}"
        resultado[nombre] = funcion.complexity
        for interna in funcion.closures:
            agregar(interna, f"{nombre}.")

    visitante = ComplexityVisitor.from_code(codigo)
    for funcion in visitante.functions:
        agregar(funcion, "")
    for clase in visitante.classes:
        for metodo in clase.methods:
            agregar(metodo, f"{clase.name}.")
    return resultado


def _funciones_ast(nodo, prefijo="") -> dict[str, ast.AST]:
    """Nodo `ast` de cada función, con su nombre calificado."""
    resultado = {}
    for hijo in ast.iter_child_nodes(nodo):
        if isinstance(hijo, (*FUNCIONES, ast.ClassDef)):
            nombre = f"{prefijo}{hijo.name}"
            if isinstance(hijo, FUNCIONES):
                resultado[nombre] = hijo
            resultado |= _funciones_ast(hijo, f"{nombre}.")
        else:
            resultado |= _funciones_ast(hijo, prefijo)
    return resultado


def _nodos_propios(funcion):
    """Nodos `ast` de una función, sin entrar en las funciones anidadas."""
    for hijo in ast.iter_child_nodes(funcion):
        if not isinstance(hijo, FUNCIONES):
            yield hijo
            yield from _nodos_propios(hijo)


def _causas(cfg: CFG, funcion) -> dict[str, int]:
    """Descompone (propia - radon). Los if, elif, case y bucles alcanzables se cancelan."""
    vivos = cfg.alcanzables_desde(cfg.entry)
    saltos_a_except = salidas_de_finally = condiciones_muertas = 0
    for nodo in cfg.nodos.values():
        if nodo.id not in vivos:
            condiciones_muertas += nodo.tipo in TIPOS_DECISION
        elif nodo.tipo not in (*TIPOS_DECISION, TipoNodo.EXIT):
            sucesores = cfg.sucesores(nodo)
            a_except = sum(s.tipo is TipoNodo.EXCEPT for s in sucesores)
            # Si solo puede ir a except (un raise), la primera de esas salidas no es decisión.
            extra_except = a_except if a_except < len(sucesores) else a_except - 1
            extra_except = max(extra_except, 0)
            saltos_a_except += extra_except
            salidas_de_finally += len(sucesores) - 1 - extra_except

    propios = list(_nodos_propios(funcion))

    def cuantos(clase) -> int:
        return sum(isinstance(n, clase) for n in propios)

    manejadores = cuantos(ast.ExceptHandler)
    causas = {
        "excepciones": saltos_a_except - manejadores,
        "finally compartido": salidas_de_finally,
        "else de try": -sum(bool(n.orelse) for n in propios if isinstance(n, ast.Try)),
        "else de bucle": -sum(bool(n.orelse) for n in propios if isinstance(n, BUCLES)),
        "and/or": -sum(len(n.values) - 1 for n in propios if isinstance(n, ast.BoolOp)),
        "expresión condicional": -cuantos(ast.IfExp),
        "comprensión": -sum(1 + len(n.ifs) for n in propios if isinstance(n, ast.comprehension)),
        "assert": -cuantos(ast.Assert),
        "código muerto": -condiciones_muertas,
    }
    return {causa: valor for causa, valor in causas.items() if valor}


def comparar(ruta: Path) -> list[Comparacion]:
    codigo = leer_codigo(ruta)
    segun_radon = _complejidad_radon(codigo)
    funciones = _funciones_ast(ast.parse(codigo))
    return [
        Comparacion(
            ruta.name, cfg.nombre, complejidad(cfg), segun_radon[cfg.nombre],
            _causas(cfg, funciones[cfg.nombre]),
        )
        for cfg in construir_cfgs(parsear(codigo))
        if cfg.nombre != NOMBRE_MODULO  # radon no mide el código suelto del módulo
    ]


EXPLICACION = """\
# Validación de la complejidad ciclomática contra radon

Generado con `python scripts/validar_radon.py`. No editar a mano.

CFG-Py calcula M = E - N + 2 sobre el grafo alcanzable, que equivale a 1 más la suma de
(salidas - 1) de cada nodo. Radon no construye un grafo: recorre el árbol sintáctico y suma
puntos por cada estructura. Coinciden en if, elif, case, while y for.

## Por qué difieren

| Causa | Efecto | Explicación |
|---|---|---|
| excepciones | + o - | Radon suma 1 por cada `except`. En el CFG, cada sentencia del `try` puede saltar a cada `except`, y cada uno de esos saltos es una decisión. Un `raise` capturado es un salto directo y no decide nada. |
| finally compartido | + | El CFG tiene un solo nodo `finally` que recibe todas las salidas del `try`. Al terminar se abre hacia cada destino original (seguir, return, break...), y esas ramas cuentan como decisiones. Radon no cuenta el `finally`. |
| else de try, else de bucle | - | Radon suma 1 por el `else`. En el CFG el `else` cuelga de una rama que ya existía y no agrega decisiones. |
| and/or | - | Radon suma 1 por cada operador. En el CFG la condición completa es un solo nodo. |
| expresión condicional, comprensión, assert | - | Radon las cuenta. En el CFG quedan dentro de una sentencia simple. |
| código muerto | - | Radon cuenta condiciones que nunca se ejecutan. CFG-Py solo mide lo alcanzable. |

La columna "Causas" descompone cada diferencia, y la suma siempre es exacta (lo comprueban el
script y `tests/test_radon.py`).
"""


def informe(comparaciones: list[Comparacion]) -> str:
    iguales = sum(c.diferencia == 0 for c in comparaciones)
    lineas = [
        EXPLICACION,
        "## Resultados",
        "",
        f"{len(comparaciones)} funciones: {iguales} iguales y {len(comparaciones) - iguales} "
        "con diferencia.",
        "",
        "| Archivo | Función | CFG-Py | radon | Diferencia | Causas |",
        "|---|---|---:|---:|---:|---|",
    ]
    for c in comparaciones:
        causas = ", ".join(f"{causa} {valor:+d}" for causa, valor in c.causas.items())
        diferencia = f"{c.diferencia:+d}" if c.diferencia else "0"
        lineas.append(
            f"| {c.archivo} | `{c.funcion}` | {c.propia} | {c.radon} | {diferencia} | {causas} |"
        )
    return "\n".join(lineas) + "\n"


def comparar_todos() -> list[Comparacion]:
    return [c for ruta in sorted((RAIZ / "examples").glob("*.py")) for c in comparar(ruta)]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    comparaciones = comparar_todos()
    DESTINO.write_text(informe(comparaciones), encoding="utf-8", newline="\n")
    sin_explicar = [c for c in comparaciones if sum(c.causas.values()) != c.diferencia]
    for c in sin_explicar:
        print(f"SIN EXPLICAR: {c}")
    print(f"{len(comparaciones)} funciones comparadas. Tabla en {DESTINO.relative_to(RAIZ)}")
    return 1 if sin_explicar else 0


if __name__ == "__main__":
    sys.exit(main())
