"""Genera frontend/tests/cfgs.json: los grafos que usan las pruebas de la simulación.

Incluye todos los ejemplos y algunos casos difíciles de finally.

Uso: python scripts/cfgs_para_frontend.py
"""

import json
from pathlib import Path

from cfgpy.cfg.builder import construir_cfgs
from cfgpy.export.json import a_diccionario
from cfgpy.parser import leer_codigo, parsear

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "frontend" / "tests" / "cfgs.json"

CASOS_DE_FINALLY = '''
def excepcion_externa():
    try:
        try:
            x()
        finally:
            z()
    except E:
        y()


def finally_con_if(a):
    for i in a:
        try:
            if i:
                break
            continue
        finally:
            if a:
                z()
    return 1


def finally_con_return(a):
    try:
        try:
            return 1
        finally:
            if a:
                return 2
            z()
    finally:
        w()
'''


def generar() -> str:
    codigos = {ruta.name: leer_codigo(ruta) for ruta in sorted((RAIZ / "examples").glob("*.py"))}
    codigos["finally"] = CASOS_DE_FINALLY
    cfgs = {
        f"{archivo}:{cfg.nombre}": a_diccionario(cfg)
        for archivo, codigo in codigos.items()
        for cfg in construir_cfgs(parsear(codigo))
    }
    return json.dumps(cfgs, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    DESTINO.write_text(generar(), encoding="utf-8", newline="\n")
    print(f"Escrito {DESTINO.relative_to(RAIZ)}")
