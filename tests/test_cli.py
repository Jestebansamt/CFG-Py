"""Pruebas de la línea de comandos."""

import subprocess
import sys

import pytest
from ayudas import EJEMPLOS, RAIZ

from cfgpy.cli import main

SALIDAS = RAIZ / "examples" / "salidas"
ESTRELLA = str(RAIZ / "examples" / "estrella.py")


@pytest.mark.parametrize(("formato", "extension"), [("mermaid", ".mmd"), ("dot", ".dot")])
@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)
def test_las_salidas_coinciden_con_los_golden(ruta, formato, extension, tmp_path):
    opciones = [str(ruta), "--formato", formato, "--salida", str(tmp_path), "--limpiar"]
    assert main(opciones) == 0
    for nombre in (f"{ruta.stem}{extension}", f"{ruta.stem}_reporte.json"):
        assert (tmp_path / nombre).read_text("utf-8") == (SALIDAS / nombre).read_text("utf-8")
    generados = {archivo.name for archivo in tmp_path.iterdir()}
    assert generados == {
        f"{ruta.stem}{extension}",
        f"{ruta.stem}_reporte.json",
        f"{ruta.stem}_reporte.txt",
        f"{ruta.stem}_limpio.py",
    }


def test_resumen_en_consola(tmp_path, capsys):
    assert main([ESTRELLA, "--salida", str(tmp_path), "--limpiar"]) == 0
    consola = capsys.readouterr().out
    assert "procesar_lotes (línea 4)\n  Complejidad ciclomática: 5" in consola
    assert "línea 39: datos.clear()" in consola
    assert "un camino termina sin return, después de la línea 47" in consola
    assert "Limpieza: 2 sentencia(s) eliminada(s)." in consola
    assert str(tmp_path / "estrella_limpio.py") in consola


def test_sin_limpiar_no_escribe_la_copia(tmp_path):
    assert main([ESTRELLA, "--salida", str(tmp_path)]) == 0
    assert not (tmp_path / "estrella_limpio.py").exists()


def test_avisa_si_conserva_un_yield(tmp_path, capsys):
    ruta = tmp_path / "gen.py"
    ruta.write_text("def f():\n    return\n    yield\n", "utf-8")
    assert main([str(ruta), "--salida", str(tmp_path / "s"), "--limpiar"]) == 0
    assert "Se conservó el yield inalcanzable de un generador (líneas: 3)" in capsys.readouterr().out


def test_archivo_sin_funciones(tmp_path, capsys):
    ruta = tmp_path / "suelto.py"
    ruta.write_text("x = 1\nprint(x)\n", "utf-8")
    assert main([str(ruta), "--salida", str(tmp_path / "s")]) == 0
    assert "no define funciones" in capsys.readouterr().out


ENTRADAS_MALAS = {
    "vacio": (b"", "está vacío"),
    "solo_blancos": (b"\n  \n", "está vacío"),
    "sintaxis": (b"x = 1\ndef f(:\n    pass\n", "línea 2, columna 6"),
    "break_suelto": (b"x = 1\nbreak\n", "línea 2: 'break' fuera de un bucle"),
    "return_suelto": (b"return 1\n", "línea 1: 'return' fuera de una función"),
    "binario": (b"\xff\xfe\x00\x81", "no es un archivo de texto en UTF-8"),
}


@pytest.mark.parametrize(("contenido", "mensaje"), ENTRADAS_MALAS.values(), ids=ENTRADAS_MALAS)
def test_entradas_malas_dan_un_mensaje_claro(contenido, mensaje, tmp_path, capsys):
    ruta = tmp_path / "malo.py"
    ruta.write_bytes(contenido)
    carpeta = tmp_path / "s"
    assert main([str(ruta), "--salida", str(carpeta)]) == 1
    error = capsys.readouterr().err
    assert error.startswith("Error: ")
    assert mensaje in error
    assert not carpeta.exists()


def test_archivo_inexistente_y_carpeta(tmp_path, capsys):
    assert main([str(tmp_path / "nada.py")]) == 1
    assert "no existe el archivo" in capsys.readouterr().err
    assert main([str(tmp_path)]) == 1
    assert "es una carpeta" in capsys.readouterr().err


def test_la_salida_no_se_puede_escribir(tmp_path, capsys):
    ocupado = tmp_path / "ocupado"
    ocupado.write_text("soy un archivo", "utf-8")
    assert main([ESTRELLA, "--salida", str(ocupado)]) == 1
    assert "no se pudo escribir" in capsys.readouterr().err


def test_python_m_cfgpy():
    """Como lo ejecuta el usuario, en un proceso aparte y sin traceback."""
    proceso = subprocess.run(
        [sys.executable, "-m", "cfgpy", "no_existe.py"], capture_output=True, text=True
    )
    assert proceso.returncode == 1
    assert "no existe el archivo" in proceso.stderr
    assert "Traceback" not in proceso.stderr
