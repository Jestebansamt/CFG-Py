"""Prueba rápida: parsea un archivo, imprime su árbol e informa los errores.

Uso: python scripts/smoke_test.py [archivo.py]
"""

import sys
from pathlib import Path

from antlr4.tree.Trees import Trees

from cfgpy.parser import leer_codigo, parsear

RAIZ = Path(__file__).resolve().parent.parent


def main() -> int:
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "examples" / "hola.py"
    resultado = parsear(leer_codigo(ruta))

    print(Trees.toStringTree(resultado.arbol, None, resultado.parser))
    print()
    if resultado.errores:
        print(f"{ruta.name}: {len(resultado.errores)} error(es) de sintaxis")
        for error in resultado.errores:
            print(f"  {error}")
        return 1
    print(f"{ruta.name}: sin errores de sintaxis")
    return 0


if __name__ == "__main__":
    sys.exit(main())
