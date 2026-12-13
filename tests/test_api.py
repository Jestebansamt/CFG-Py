"""Pruebas de la API con TestClient."""

import pytest
from ayudas import RAIZ, cfg_de
from fastapi.testclient import TestClient

from cfgpy.api import app
from cfgpy.parser import leer_codigo

cliente = TestClient(app)


def analizar(codigo: str):
    return cliente.post("/analyze", json={"codigo": codigo})


def test_codigo_valido_forma_completa_del_json():
    respuesta = analizar("def f(x):\n    if x:\n        return 1\n    y()\n")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["codigo_limpio"] == "def f(x):\n    if x:\n        return 1\n    y()\n"
    assert datos["sentencias_eliminadas"] == datos["sentencias_conservadas"] == 0
    assert [f["nombre"] for f in datos["funciones"]] == ["<module>", "f"]

    f = datos["funciones"][1]
    assert f.pop("mermaid").startswith("flowchart TD\n")
    assert f == {
        "nombre": "f",
        "linea": 1,
        "complejidad": 2,
        "decisiones": 1,
        "inalcanzables": [],
        "caminos_sin_return": [{"linea": 4, "texto": "y()"}],
        "cfg": {
            "entry": 0,
            "exit": 1,
            "nodos": [
                {"id": i, "tipo": t, "texto": x, "linea": n, "alcanzable": True, "cierra_finally": None}
                for i, t, x, n in [
                    (0, "ENTRY", "ENTRY", 1),
                    (1, "EXIT", "EXIT", None),
                    (2, "CONDITION", "if x", 2),
                    (3, "RETURN", "return 1", 3),
                    (4, "STATEMENT", "y()", 4),
                ]
            ],
            "aristas": [
                {"origen": 0, "destino": 2, "etiqueta": None, "motivos": []},
                {"origen": 2, "destino": 3, "etiqueta": "True", "motivos": ["True"]},
                {"origen": 3, "destino": 1, "etiqueta": "return", "motivos": ["return"]},
                {"origen": 2, "destino": 4, "etiqueta": "False", "motivos": ["False"]},
                {"origen": 4, "destino": 1, "etiqueta": None, "motivos": []},
            ],
        },
    }


def test_ejemplo_estrella():
    datos = analizar(leer_codigo(RAIZ / "examples" / "estrella.py")).json()
    funciones = {f["nombre"]: f for f in datos["funciones"]}
    assert {n: f["complejidad"] for n, f in funciones.items()} == {
        "<module>": 1, "procesar_lotes": 5, "dividir_seguro": 6, "buscar": 3, "clasificar": 3,
    }
    muertos = [n["linea"] for n in funciones["buscar"]["cfg"]["nodos"] if not n["alcanzable"]]
    assert muertos == [36, 39]
    assert [n["linea"] for n in funciones["buscar"]["inalcanzables"]] == [36, 39]
    assert [n["linea"] for n in funciones["clasificar"]["caminos_sin_return"]] == [47]
    assert datos["sentencias_eliminadas"] == 2
    assert "datos.clear()" not in datos["codigo_limpio"]


@pytest.mark.parametrize(
    ("codigo", "linea", "mensaje"),
    [
        ("x = 1\ndef f(:\n    pass\n", 2, "mismatched input"),
        ("", 1, "vacío"),
        ("  \n\n", 1, "vacío"),
        ("x = 1\nbreak\n", 2, "fuera de un bucle"),
    ],
    ids=["sintaxis", "vacio", "solo_blancos", "break_suelto"],
)
def test_codigo_invalido_responde_400_con_linea_y_mensaje(codigo, linea, mensaje):
    respuesta = analizar(codigo)
    assert respuesta.status_code == 400
    primero = respuesta.json()["errores"][0]
    assert set(primero) == {"linea", "columna", "mensaje"}
    assert primero["linea"] == linea
    assert mensaje in primero["mensaje"]


def test_solicitud_sin_codigo():
    assert cliente.post("/analyze", json={}).status_code == 422


def test_el_cfg_dice_donde_termina_cada_finally_con_saltos():
    cfg = cfg_de(
        "def f():\n"
        "    try:\n"
        "        return 1\n"
        "    finally:\n"
        "        a()\n"
        "        b()\n"
        "    try:\n"
        "        c()\n"
        "    finally:\n"
        "        d()\n"
    )
    textos = {cfg.nodos[k].texto: cfg.nodos[v].linea for k, v in cfg.finales_de_finally.items()}
    assert textos == {"b()": 4}  # el segundo finally es flujo lineal: no reanuda nada
