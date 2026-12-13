"""Compara las salidas actuales de cada ejemplo con las guardadas en examples/salidas/.

Si un cambio es intencional: python scripts/actualizar_golden.py (muestra el diff).
"""

import sys

import pytest
from ayudas import EJEMPLOS, RAIZ

sys.path.insert(0, str(RAIZ / "scripts"))
from actualizar_golden import SALIDAS, generar_salidas  # noqa: E402


@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)
def test_las_salidas_coinciden_con_las_guardadas(ruta):
    for nombre, actual in generar_salidas(ruta).items():
        assert actual == (SALIDAS / nombre).read_text("utf-8"), nombre


def test_no_sobran_salidas_de_ejemplos_borrados():
    esperados = {nombre for ruta in EJEMPLOS for nombre in generar_salidas(ruta)}
    assert {archivo.name for archivo in SALIDAS.iterdir()} == esperados
