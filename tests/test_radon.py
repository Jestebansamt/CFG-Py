"""Validación cruzada de la complejidad con radon."""

import sys

import pytest
from ayudas import RAIZ

sys.path.insert(0, str(RAIZ / "scripts"))
from validar_radon import DESTINO, comparar_todos, informe  # noqa: E402

COMPARACIONES = comparar_todos()


@pytest.mark.parametrize("c", COMPARACIONES, ids=lambda c: f"{c.archivo}-{c.funcion}")
def test_toda_diferencia_con_radon_esta_explicada(c):
    assert sum(c.causas.values()) == c.diferencia


def test_la_tabla_publicada_esta_al_dia():
    """Si falla por un cambio intencional: python scripts/validar_radon.py"""
    assert DESTINO.read_text("utf-8") == informe(COMPARACIONES)
