"""API web: recibe código y devuelve los grafos, los análisis y el código limpio.

También sirve la interfaz ya compilada (frontend/dist), si existe.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from cfgpy.analysis import report
from cfgpy.cfg.builder import ErrorSemantico, construir_cfgs
from cfgpy.export import json as export_json
from cfgpy.export.mermaid import a_mermaid
from cfgpy.parser import parsear
from cfgpy.transform.dead_code import limpiar

INTERFAZ = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(title="CFG-Py")


class Solicitud(BaseModel):
    codigo: str


def _respuesta_de_error(errores: list[dict]) -> JSONResponse:
    return JSONResponse({"errores": errores}, status_code=400)


@app.post("/analyze")
def analyze(solicitud: Solicitud):
    """Analiza el código. Si no es válido, responde 400 con la línea y el mensaje."""
    codigo = solicitud.codigo
    if not codigo.strip():
        return _respuesta_de_error(
            [{"linea": 1, "columna": 0, "mensaje": "El código está vacío: no hay nada que analizar."}]
        )
    resultado = parsear(codigo)
    if resultado.errores:
        return _respuesta_de_error(
            [{"linea": e.linea, "columna": e.columna, "mensaje": e.mensaje} for e in resultado.errores]
        )
    try:
        cfgs = construir_cfgs(resultado)
    except ErrorSemantico as error:
        return _respuesta_de_error([{"linea": error.linea, "columna": 0, "mensaje": error.mensaje}])

    limpieza = limpiar(codigo)
    return {
        "funciones": [
            {
                **report.a_diccionario(report.analizar(cfg)),
                "cfg": export_json.a_diccionario(cfg),
                "mermaid": a_mermaid([cfg]),
            }
            for cfg in cfgs
        ],
        "codigo_limpio": limpieza.codigo,
        "sentencias_eliminadas": len(limpieza.eliminados),
        "sentencias_conservadas": len(limpieza.conservados),
    }


# Va al final: "/" captura cualquier ruta que no sea de la API.
if INTERFAZ.is_dir():
    app.mount("/", StaticFiles(directory=INTERFAZ, html=True), name="interfaz")
