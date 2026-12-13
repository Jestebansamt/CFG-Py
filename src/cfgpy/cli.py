"""Interfaz de línea de comandos.

    python -m cfgpy archivo.py --formato mermaid --salida carpeta/ --limpiar
    python -m cfgpy serve
"""

import argparse
import sys
from pathlib import Path

from cfgpy.analysis.report import analizar, reporte_json, reporte_texto
from cfgpy.cfg.builder import ErrorSemantico, construir_cfgs
from cfgpy.export.dot import a_dot
from cfgpy.export.mermaid import a_mermaid
from cfgpy.parser import leer_codigo, parsear
from cfgpy.transform.dead_code import limpiar

# Formato → (función que exporta, extensión del archivo)
FORMATOS = {"mermaid": (a_mermaid, ".mmd"), "dot": (a_dot, ".dot")}


class ErrorDeUso(Exception):
    """Problema con la entrada que se le explica al usuario sin mostrar un traceback."""


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m cfgpy",
        description="Construye y analiza el grafo de flujo de control de un archivo Python.",
        epilog="Para abrir la interfaz web: python -m cfgpy serve [--puerto 8000]",
    )
    parser.add_argument("archivo", type=Path, help="archivo .py a analizar")
    parser.add_argument(
        "--formato", choices=FORMATOS, default="mermaid", help="formato del grafo (mermaid)"
    )
    parser.add_argument(
        "--salida", type=Path, default=Path("salida"), help="carpeta de resultados (salida/)"
    )
    parser.add_argument(
        "--limpiar", action="store_true", help="escribe también una copia sin código inalcanzable"
    )
    return parser


def _leer(ruta: Path) -> str:
    if ruta.is_dir():
        raise ErrorDeUso(f"'{ruta}' es una carpeta; se espera un archivo .py")
    try:
        codigo = leer_codigo(ruta)
    except FileNotFoundError:
        raise ErrorDeUso(f"no existe el archivo '{ruta}'") from None
    except UnicodeDecodeError:
        raise ErrorDeUso(f"'{ruta}' no es un archivo de texto en UTF-8") from None
    except OSError as error:
        raise ErrorDeUso(f"no se pudo leer '{ruta}': {error.strerror}") from None
    if not codigo.strip():
        raise ErrorDeUso(f"'{ruta}' está vacío: no hay nada que analizar")
    return codigo


def procesar(ruta: Path, formato: str, carpeta: Path, con_limpieza: bool) -> str:
    """Analiza un archivo, escribe los resultados y devuelve el resumen para la consola."""
    codigo = _leer(ruta)
    resultado = parsear(codigo)
    if resultado.errores:
        detalle = "\n".join(f"  {error}" for error in resultado.errores)
        raise ErrorDeUso(f"'{ruta}' tiene errores de sintaxis:\n{detalle}")
    try:
        cfgs = construir_cfgs(resultado)
    except ErrorSemantico as error:
        raise ErrorDeUso(f"'{ruta}' no es código Python válido:\n  {error}") from None

    analisis = [analizar(cfg) for cfg in cfgs]
    exportar, extension = FORMATOS[formato]
    resumen = reporte_texto(ruta.name, analisis)
    archivos = {
        f"{ruta.stem}{extension}": exportar(cfgs),
        f"{ruta.stem}_reporte.json": reporte_json(ruta.name, analisis),
        f"{ruta.stem}_reporte.txt": resumen,
    }
    notas = []
    if len(cfgs) == 1:
        notas.append("El archivo no define funciones: solo se analizó el código del módulo.")
    if con_limpieza:
        limpieza = limpiar(codigo)
        archivos[f"{ruta.stem}_limpio.py"] = limpieza.codigo
        notas.append(f"Limpieza: {len(limpieza.eliminados)} sentencia(s) eliminada(s).")
        if limpieza.conservados:
            lineas = ", ".join(str(nodo.linea) for nodo in limpieza.conservados)
            notas.append(f"Se conservó el yield inalcanzable de un generador (líneas: {lineas}).")

    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        for nombre, contenido in archivos.items():
            (carpeta / nombre).write_text(contenido, encoding="utf-8", newline="\n")
    except OSError as error:
        raise ErrorDeUso(f"no se pudo escribir en '{carpeta}': {error.strerror}") from None

    generados = ["Archivos generados:", *(f"  {carpeta / nombre}" for nombre in archivos)]
    return "\n".join([resumen, *notas, *generados])


def servir(argumentos: list[str]) -> int:
    """Subcomando `serve`: levanta la API y la interfaz web en este equipo."""
    parser = argparse.ArgumentParser(prog="python -m cfgpy serve", description=servir.__doc__)
    parser.add_argument("--puerto", type=int, default=8000, help="puerto local (8000)")
    opciones = parser.parse_args(argumentos)

    # Se importan aquí para que analizar un archivo no cargue el servidor web.
    import uvicorn

    from cfgpy.api import INTERFAZ, app

    if not INTERFAZ.is_dir():
        print("Aviso: falta compilar la interfaz (npm run build en frontend/). Solo habrá API.")
    print(f"CFG-Py en http://127.0.0.1:{opciones.puerto}   (Ctrl+C para terminar)", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=opciones.puerto, log_level="warning")
    return 0


def main(argumentos: list[str] | None = None) -> int:
    # La consola de Windows puede no tener todos los caracteres que aparecen en el código.
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")

    argumentos = sys.argv[1:] if argumentos is None else argumentos
    if argumentos[:1] == ["serve"]:
        return servir(argumentos[1:])
    opciones = _crear_parser().parse_args(argumentos)
    try:
        print(procesar(opciones.archivo, opciones.formato, opciones.salida, opciones.limpiar))
    except ErrorDeUso as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
