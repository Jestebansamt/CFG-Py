"""Regenera las salidas esperadas (golden) de los ejemplos y muestra el diff.

Es la única forma de actualizarlas: los tests solo comparan.

Uso: python scripts/actualizar_golden.py
"""

import difflib
import sys
from pathlib import Path

from cfgpy.analysis.report import analizar, reporte_json
from cfgpy.cfg.builder import construir_cfgs
from cfgpy.export.dot import a_dot
from cfgpy.export.mermaid import a_mermaid
from cfgpy.parser import leer_codigo, parsear

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = RAIZ / "examples"
SALIDAS = EJEMPLOS / "salidas"


def generar_salidas(ruta: Path) -> dict[str, str]:
    """Devuelve {nombre de archivo: contenido} para un ejemplo."""
    cfgs = construir_cfgs(parsear(leer_codigo(ruta)))
    return {
        f"{ruta.stem}.mmd": a_mermaid(cfgs),
        f"{ruta.stem}.dot": a_dot(cfgs),
        f"{ruta.stem}_reporte.json": reporte_json(ruta.name, [analizar(c) for c in cfgs]),
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    SALIDAS.mkdir(exist_ok=True)
    cambios = 0
    for ruta in sorted(EJEMPLOS.glob("*.py")):
        for nombre, nuevo in generar_salidas(ruta).items():
            destino = SALIDAS / nombre
            anterior = destino.read_text("utf-8") if destino.exists() else None
            if anterior == nuevo:
                continue
            cambios += 1
            if anterior is None:
                print(f"NUEVO    {nombre}")
            else:
                print(f"CAMBIO   {nombre}")
                diff = difflib.unified_diff(
                    anterior.splitlines(), nuevo.splitlines(), "guardado", "actual", lineterm=""
                )
                print("\n".join(diff))
            destino.write_text(nuevo, encoding="utf-8", newline="\n")
    print(f"{cambios} archivo(s) actualizado(s) en {SALIDAS.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
