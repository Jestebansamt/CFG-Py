"""Invariantes que debe cumplir el CFG de TODOS los ejemplos.

Para no comprobar el builder contra sí mismo, la estructura del código (qué bucle encierra
a cada break, qué raise está capturado...) se obtiene con `ast`, el parser de Python.
"""

import ast
import subprocess
import sys
from dataclasses import dataclass

import pytest
from ayudas import EJEMPLOS

from cfgpy.analysis.cyclomatic import complejidad, decisiones
from cfgpy.cfg.builder import construir_cfgs
from cfgpy.cfg.model import TIPOS_DECISION, TipoNodo
from cfgpy.parser import leer_codigo, parsear

FUNCIONES = (ast.FunctionDef, ast.AsyncFunctionDef)
BUCLES = (ast.While, ast.For, ast.AsyncFor)


@dataclass
class Sentencia:
    """Una sentencia según `ast`, con lo que la rodea dentro de su función."""

    nodo: ast.stmt
    bucle: ast.stmt | None  # bucle más interno
    finally_en_bucle: bool  # hay un finally entre la sentencia y ese bucle
    finally_en_funcion: bool  # hay un finally entre la sentencia y la función
    capturada: bool  # está en el cuerpo de un try con except


def _recorrer(cuerpo, estado, salida, ambito, funciones):
    """Llena `salida` con las sentencias de `cuerpo` y `funciones` con las definidas en él."""
    for s in cuerpo:
        salida.append(Sentencia(s, **estado))
        if isinstance(s, (*FUNCIONES, ast.ClassDef)):
            _recorrer_definicion(s, [*ambito, s.name], funciones)
        elif isinstance(s, BUCLES):
            dentro = {**estado, "bucle": s, "finally_en_bucle": False}
            _recorrer(s.body, dentro, salida, ambito, funciones)
            _recorrer(s.orelse, estado, salida, ambito, funciones)
        elif isinstance(s, ast.Try):
            if s.finalbody:
                protegido = {**estado, "finally_en_bucle": True, "finally_en_funcion": True}
            else:
                protegido = estado
            con_captura = {**protegido, "capturada": estado["capturada"] or bool(s.handlers)}
            _recorrer(s.body, con_captura, salida, ambito, funciones)
            for manejador in s.handlers:
                _recorrer(manejador.body, protegido, salida, ambito, funciones)
            _recorrer(s.orelse, protegido, salida, ambito, funciones)
            _recorrer(s.finalbody, estado, salida, ambito, funciones)
        elif isinstance(s, ast.Match):
            for caso in s.cases:
                _recorrer(caso.body, estado, salida, ambito, funciones)
        elif isinstance(s, (ast.If, ast.With, ast.AsyncWith)):
            _recorrer(s.body, estado, salida, ambito, funciones)
            _recorrer(getattr(s, "orelse", []), estado, salida, ambito, funciones)


def _recorrer_definicion(definicion, ambito, funciones):
    estado = dict(bucle=None, finally_en_bucle=False, finally_en_funcion=False, capturada=False)
    sentencias = []
    if not isinstance(definicion, ast.ClassDef):
        funciones[".".join(ambito) or "<module>"] = sentencias
    _recorrer(definicion.body, estado, sentencias, ambito, funciones)


def sentencias_por_funcion(codigo: str) -> dict[str, list[Sentencia]]:
    funciones: dict[str, list[Sentencia]] = {}
    _recorrer_definicion(ast.parse(codigo), [], funciones)
    return funciones


def _casos():
    for ruta in EJEMPLOS:
        codigo = leer_codigo(ruta)
        esperadas = sentencias_por_funcion(codigo)
        for cfg in construir_cfgs(parsear(codigo)):
            yield pytest.param(cfg, esperadas.get(cfg.nombre), id=f"{ruta.stem}-{cfg.nombre}")


CASOS = list(_casos())
con_cfg = pytest.mark.parametrize(("cfg", "sentencias"), CASOS)


def _nodos(cfg, tipo):
    return {n.linea: n for n in cfg.nodos.values() if n.tipo is tipo}


def _lineas(sentencia):
    return range(sentencia.lineno, sentencia.end_lineno + 1)


def _de_clase(sentencias, clase):
    return [s for s in sentencias if isinstance(s.nodo, clase)]


@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)
def test_hay_un_cfg_por_funcion(ruta):
    codigo = leer_codigo(ruta)
    nombres = [cfg.nombre for cfg in construir_cfgs(parsear(codigo))]
    assert sorted(nombres) == sorted(sentencias_por_funcion(codigo))


@con_cfg
def test_un_solo_entry_y_un_solo_exit(cfg, sentencias):
    tipos = [n.tipo for n in cfg.nodos.values()]
    assert tipos.count(TipoNodo.ENTRY) == 1
    assert tipos.count(TipoNodo.EXIT) == 1
    assert cfg.salientes(cfg.exit) == []
    assert cfg.entrantes(cfg.entry) == []


@con_cfg
def test_cada_sentencia_tiene_su_nodo(cfg, sentencias):
    lineas = {n.linea for n in cfg.nodos.values()}
    assert {s.nodo.lineno for s in sentencias} <= lineas


@con_cfg
def test_los_nodos_sin_predecesores_son_inalcanzables(cfg, sentencias):
    """Y ningún nodo, salvo EXIT, se queda sin salida."""
    vivos = cfg.alcanzables_desde(cfg.entry)
    for nodo in cfg.nodos.values():
        if nodo != cfg.entry:
            assert cfg.predecesores(nodo) or nodo.id not in vivos, nodo
        if nodo != cfg.exit:
            assert cfg.sucesores(nodo), nodo


@con_cfg
def test_no_hay_aristas_paralelas(cfg, sentencias):
    """Contarían de más en E - N + 2. Los motivos se combinan en una sola arista."""
    pares = [(a.origen, a.destino) for a in cfg.aristas]
    assert len(pares) == len(set(pares))


@con_cfg
def test_las_dos_formulas_de_complejidad_coinciden(cfg, sentencias):
    assert complejidad(cfg) == decisiones(cfg) + 1


@con_cfg
def test_las_condiciones_tienen_una_salida_true_y_una_false(cfg, sentencias):
    for nodo in cfg.nodos.values():
        if nodo.tipo in TIPOS_DECISION:
            assert sorted(a.etiqueta for a in cfg.salientes(nodo)) == ["False", "True"], nodo


@con_cfg
def test_todo_break_sale_de_su_bucle_mas_interno(cfg, sentencias):
    breaks = _nodos(cfg, TipoNodo.BREAK)
    esperados = _de_clase(sentencias, ast.Break)
    assert set(breaks) == {s.nodo.lineno for s in esperados}
    for s in esperados:
        (destino,) = cfg.sucesores(breaks[s.nodo.lineno])
        if s.finally_en_bucle:
            assert destino.tipo is TipoNodo.FINALLY
        else:
            # Fuera de todo el bucle, incluido su else...
            assert destino.linea not in _lineas(s.bucle)
            # ...pero sin salirse del bucle externo, si lo hay.
            externo = next(e.bucle for e in sentencias if e.nodo is s.bucle)
            if externo:
                assert destino.linea in _lineas(externo)


@con_cfg
def test_todo_continue_vuelve_a_la_cabecera_de_su_bucle(cfg, sentencias):
    continues = _nodos(cfg, TipoNodo.CONTINUE)
    esperados = _de_clase(sentencias, ast.Continue)
    assert set(continues) == {s.nodo.lineno for s in esperados}
    for s in esperados:
        (destino,) = cfg.sucesores(continues[s.nodo.lineno])
        if s.finally_en_bucle:
            assert destino.tipo is TipoNodo.FINALLY
        else:
            assert (destino.tipo, destino.linea) == (TipoNodo.LOOP, s.bucle.lineno)


@con_cfg
def test_return_y_raise_llegan_a_exit(cfg, sentencias):
    """Directamente o pasando antes por un finally. Un raise capturado va a un except."""
    saltos = _nodos(cfg, TipoNodo.RETURN) | _nodos(cfg, TipoNodo.RAISE)
    esperados = _de_clase(sentencias, (ast.Return, ast.Raise))
    assert set(saltos) == {s.nodo.lineno for s in esperados}
    for s in esperados:
        destinos = cfg.sucesores(saltos[s.nodo.lineno])
        tipos = {d.tipo for d in destinos}
        if isinstance(s.nodo, ast.Raise) and s.capturada:
            assert tipos <= {TipoNodo.EXCEPT, TipoNodo.FINALLY}
        elif s.finally_en_funcion:
            assert TipoNodo.FINALLY in tipos and TipoNodo.EXIT not in tipos
        else:
            assert TipoNodo.EXIT in tipos


# Ejecuta un archivo e imprime el número de cada línea que Python recorre de verdad.
_TRAZADOR = """
import io, sys
ruta = sys.argv[1]
codigo = compile(open(ruta, encoding="utf-8").read(), ruta, "exec")
vistas = set()
def traza(marco, evento, arg):
    if marco.f_code.co_filename != ruta:
        return None
    if evento == "line":
        vistas.add(marco.f_lineno)
    return traza
salida, sys.stdout = sys.stdout, io.StringIO()
sys.settrace(traza)
exec(codigo, {"__name__": "__main__"})
sys.settrace(None)
sys.stdout = salida
print(*sorted(vistas))
"""


@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)
def test_nada_de_lo_que_se_ejecuta_figura_como_inalcanzable(ruta):
    """Corre el ejemplo de verdad: marcar como muerto código vivo haría que se borrara."""
    proceso = subprocess.run(
        [sys.executable, "-c", _TRAZADOR, str(ruta)], capture_output=True, text=True, check=True
    )
    ejecutadas = {int(linea) for linea in proceso.stdout.split()}
    assert ejecutadas

    muertas = set()
    for cfg in construir_cfgs(parsear(leer_codigo(ruta))):
        vivos = cfg.alcanzables_desde(cfg.entry)
        muertas |= {n.linea for n in cfg.nodos.values() if n.id not in vivos}
    assert not ejecutadas & muertas
