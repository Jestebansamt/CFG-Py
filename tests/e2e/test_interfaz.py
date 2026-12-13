"""Prueba la interfaz completa en un navegador, servida por `python -m cfgpy serve`.

Antes hay que compilarla: cd frontend, npm install, npm run build.
Uso: python -m pytest tests/e2e -q
"""

import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import Error, expect, sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
CAPTURAS = RAIZ / "docs" / "capturas"


@pytest.fixture(scope="module")
def servidor():
    """Levanta la app como lo haría el usuario y devuelve su dirección."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    proceso = subprocess.Popen([sys.executable, "-m", "cfgpy", "serve", "--puerto", str(puerto)])
    direccion = f"http://127.0.0.1:{puerto}"
    for _ in range(60):
        try:
            urllib.request.urlopen(direccion)
            break
        except OSError:
            time.sleep(0.5)
    yield direccion
    proceso.terminate()
    proceso.wait()


@pytest.fixture(scope="module")
def navegador():
    """Usa el Edge o el Chrome del equipo; si no hay, el Chromium de Playwright."""
    with sync_playwright() as p:
        for canal in ("msedge", "chrome", None):
            try:
                instancia = p.chromium.launch(channel=canal)
                break
            except Error:
                continue
        else:
            pytest.fail("No hay navegador. Instale uno con: python -m playwright install chromium")
        yield instancia
        instancia.close()


@pytest.fixture
def pagina(servidor, navegador):
    """Página nueva. Al terminar exige que no hubo errores ni solicitudes a internet."""
    pagina = navegador.new_page(viewport={"width": 1440, "height": 860})
    errores, externas = [], []
    # El navegador anota en consola toda respuesta 400; aquí son parte del caso de error.
    pagina.on("console", lambda m: errores.append(m.text)
              if m.type == "error" and "400 (Bad Request)" not in m.text else None)
    pagina.on("pageerror", lambda e: errores.append(str(e)))
    pagina.on("request", lambda r: externas.append(r.url)
              if not r.url.startswith((servidor, "data:", "blob:")) else None)
    pagina.goto(servidor)
    yield pagina
    pagina.close()
    assert errores == []
    assert externas == []


def analizar(pagina):
    pagina.get_by_role("button", name="Analizar").click()
    expect(pagina.get_by_test_id("nodo").first).to_be_visible(timeout=20_000)


def abrir(pagina, pestana):
    pagina.get_by_role("tab", name=pestana).click()
    expect(pagina.get_by_test_id("nodo").first).to_be_visible()


def escribir(pagina, codigo):
    """Reemplaza todo el contenido del editor."""
    pagina.get_by_test_id("editor").locator(".view-lines").click()
    pagina.keyboard.press("Control+A")
    pagina.keyboard.insert_text(codigo)


def test_ejemplo_estrella(pagina):
    expect(pagina.get_by_test_id("ejemplos")).to_have_value("estrella.py")  # viene por defecto
    analizar(pagina)
    expect(pagina.get_by_test_id("nodo")).to_have_count(13)
    expect(pagina.get_by_test_id("complejidad")).to_have_text("5")
    pagina.wait_for_timeout(1500)  # deja terminar la cascada antes de la captura
    pagina.screenshot(path=CAPTURAS / "1_grafo.png")

    abrir(pagina, "buscar")
    muertos = pagina.locator("[data-testid=nodo][data-alcanzable=false]")
    expect(muertos).to_have_count(2)
    expect(pagina.get_by_test_id("complejidad")).to_have_text("3")
    expect(pagina.get_by_test_id("inalcanzables")).to_have_text("2")
    # El editor solo dibuja las líneas visibles: el clic en el nodo lo lleva hasta la suya.
    muertos.first.click()
    pagina.wait_for_timeout(1500)
    marcado = "".join(pagina.locator(".codigo-muerto").all_text_contents()).replace("\xa0", " ")
    assert marcado == 'print("esto nunca se imprime")datos.clear()'
    pagina.screenshot(path=CAPTURAS / "2_codigo_inalcanzable.png")

    abrir(pagina, "clasificar")
    expect(pagina.get_by_test_id("sin-return")).to_have_text("1")


def test_vinculo_entre_el_nodo_y_su_linea(pagina):
    analizar(pagina)
    pagina.locator("[data-testid=nodo][data-linea='13']").click()
    expect(pagina.locator(".linea-elegida")).to_have_count(1)

    # Una línea de otra función cambia de pestaña y elige su nodo.
    pagina.get_by_test_id("editor").get_by_text("resultado = a / b").click()
    expect(pagina.get_by_role("tab", name="dividir_seguro")).to_have_attribute("aria-selected", "true")
    expect(pagina.locator("[data-testid=nodo][data-linea='20']")).to_have_attribute("data-elegido", "true")


def test_simular_camino(pagina):
    analizar(pagina)
    abrir(pagina, "dividir_seguro")
    pagina.wait_for_timeout(1200)
    pagina.get_by_role("button", name="Simular camino").click()
    expect(pagina.get_by_test_id("punto")).to_be_visible()
    pagina.wait_for_timeout(1900)
    pagina.screenshot(path=CAPTURAS / "3_simulacion.png")
    expect(pagina.get_by_test_id("paso")).to_contain_text("Camino completo", timeout=20_000)
    expect(pagina.get_by_test_id("punto")).to_have_count(0)


def test_codigo_limpio(pagina):
    analizar(pagina)
    pagina.get_by_role("tab", name="Código limpio").click()
    expect(pagina.get_by_test_id("diff").locator(".line-delete").first).to_be_visible()
    expect(pagina.get_by_test_id("eliminadas")).to_have_text("2")
    expect(pagina.get_by_test_id("lineas-despues")).to_have_text("55")
    pagina.wait_for_timeout(600)
    pagina.screenshot(path=CAPTURAS / "4_codigo_limpio.png")


def test_error_de_sintaxis(pagina):
    escribir(pagina, "x = 1\ny = (2 +\n")
    pagina.get_by_role("button", name="Analizar").click()
    expect(pagina.get_by_test_id("mensaje-error")).to_be_visible()
    expect(pagina.locator(".linea-error")).to_have_count(1)
    expect(pagina.locator(".squiggly-error")).not_to_have_count(0)
    pagina.wait_for_timeout(500)
    pagina.screenshot(path=CAPTURAS / "5_error.png")

    # Al corregirlo se puede volver a analizar.
    escribir(pagina, "x = 1\n")
    expect(pagina.locator(".linea-error")).to_have_count(0)
    analizar(pagina)
    expect(pagina.get_by_test_id("nodo")).to_have_count(3)


def test_avisa_si_el_codigo_cambio_despues_del_analisis(pagina):
    analizar(pagina)
    expect(pagina.get_by_test_id("desactualizado")).to_have_count(0)
    escribir(pagina, "x = 1\n")
    expect(pagina.get_by_test_id("desactualizado")).to_be_visible()
    expect(pagina.locator(".codigo-muerto")).to_have_count(0)


def test_exportar(pagina, tmp_path):
    analizar(pagina)
    contenido = {}
    for formato, extension in (("PNG", "png"), ("SVG", "svg"), ("Mermaid", "mmd")):
        with pagina.expect_download() as descarga:
            pagina.get_by_role("button", name=formato, exact=True).click()
        assert descarga.value.suggested_filename == f"procesar_lotes.{extension}"
        destino = tmp_path / descarga.value.suggested_filename
        descarga.value.save_as(destino)
        contenido[extension] = destino.read_bytes()
    assert contenido["png"].startswith(b"\x89PNG")
    assert contenido["svg"].count(b"<polygon") == 4  # dos bucles y dos if
    assert contenido["mmd"].startswith(b"flowchart TD")


def test_todos_los_ejemplos_se_dibujan(pagina):
    nombres = pagina.get_by_test_id("ejemplos").locator("option").all_text_contents()
    assert len(nombres) == len(list((RAIZ / "examples").glob("*.py")))
    for nombre in nombres:
        pagina.get_by_test_id("ejemplos").select_option(nombre)
        analizar(pagina)
        for pestana in pagina.get_by_role("tab").all():
            if "Código limpio" in pestana.inner_text():
                continue
            pestana.click()
            expect(pagina.locator("[data-tipo=EXIT]")).to_be_visible()
            total = int(pagina.get_by_test_id("nodo").count())
            expect(pagina.get_by_test_id("nodos")).to_have_text(re.compile(rf"^{total}$"))
