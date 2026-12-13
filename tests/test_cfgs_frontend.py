"""Los CFG que usan los tests del frontend deben ser los que produce hoy el builder."""

import sys

from ayudas import RAIZ

sys.path.insert(0, str(RAIZ / "scripts"))
from cfgs_para_frontend import DESTINO, generar  # noqa: E402


def test_los_cfg_del_frontend_estan_al_dia():
    """Si falla por un cambio intencional: python scripts/cfgs_para_frontend.py"""
    assert DESTINO.read_text("utf-8") == generar()
