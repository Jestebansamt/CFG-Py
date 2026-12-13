"""Dibuja en PNG el CFG de todos los ejemplos, con Graphviz.

Uso: python scripts/generar_png.py   (escribe en examples/png/)
"""

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "examples" / "salidas"
DESTINO = RAIZ / "examples" / "png"
# El instalador de Windows no siempre agrega Graphviz al PATH.
RUTA_WINDOWS = Path(r"C:\Program Files\Graphviz\bin\dot.exe")


def buscar_dot() -> str | None:
    return shutil.which("dot") or (str(RUTA_WINDOWS) if RUTA_WINDOWS.exists() else None)


def main() -> int:
    dot = buscar_dot()
    if not dot:
        print("No se encontró Graphviz (dot). Instálelo desde https://graphviz.org/download/")
        return 1
    DESTINO.mkdir(exist_ok=True)
    grafos = sorted(ORIGEN.glob("*.dot"))
    for grafo in grafos:
        imagen = DESTINO / f"{grafo.stem}.png"
        subprocess.run([dot, "-Tpng", "-Gdpi=110", str(grafo), "-o", str(imagen)], check=True)
    print(f"{len(grafos)} imágenes en {DESTINO.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
