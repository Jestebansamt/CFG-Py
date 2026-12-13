"""Elimina del código fuente las sentencias inalcanzables, con TokenStreamRewriter.

El problema del texto que no es token
-------------------------------------
TokenStreamRewriter reconstruye el archivo juntando el texto de los tokens, pero la
gramática descarta los espacios, los comentarios y las líneas en blanco. Para no perderlos
se le entrega un flujo "sin pérdidas": los mismos tokens del parser más tokens ocultos que
rellenan cada hueco con el texto original. Si no se borra nada, la salida es idéntica a la
entrada.

Por qué no hace falta insertar `pass`
-------------------------------------
La primera sentencia de un bloque solo está muerta si todo su dueño lo está, y entonces se
borra el dueño completo. La única excepción es el `else` de un `try` cuyo cuerpo nunca
termina normalmente; ahí se borra la cláusula entera, que es opcional. Dejar un `pass` sería
dejar otra sentencia inalcanzable.
"""

import re
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass

from antlr4 import CommonTokenStream, ParserRuleContext
from antlr4.ListTokenSource import ListTokenSource
from antlr4.Token import CommonToken, Token
from antlr4.TokenStreamRewriter import TokenStreamRewriter

from cfgpy.analysis.unreachable import nodos_inalcanzables
from cfgpy.cfg.builder import SentenciaFuente, construir
from cfgpy.cfg.model import Node
from cfgpy.generated.Python3Parser import Python3Parser
from cfgpy.parser import parsear

# Tokens que el lexer inventa para la indentación: su posición en el texto no es exacta.
_SIN_TEXTO = {Python3Parser.NEWLINE, Python3Parser.INDENT, Python3Parser.DEDENT, Token.EOF}
# Los huecos se parten en saltos de línea, comentarios y espacios, para poder borrar por líneas.
_PARTES_DE_HUECO = re.compile(r"\n|#[^\n]*|[^\n#]+")

Rango = tuple[int, int]  # posiciones [inicio, fin) en el texto


@dataclass(frozen=True)
class ResultadoLimpieza:
    """Código sin sentencias muertas, y qué se hizo con cada una."""

    codigo: str
    eliminados: list[Node]
    conservados: list[Node]  # muertos que sostienen un generador (ver _yield_indispensables)


def limpiar(codigo: str) -> ResultadoLimpieza:
    """Devuelve el código sin las sentencias inalcanzables.

    Lanza ValueError si el código de entrada tiene errores.
    """
    limpieza = _Limpieza(codigo)
    limpio = limpieza.reescribir()
    if errores := parsear(limpio).errores:
        raise RuntimeError(f"Error interno, el código limpio no es válido: {errores[0]}")

    eliminados, conservados = [], []
    for nodo in limpieza.muertos.values():
        (conservados if limpieza.es_protegido(nodo) else eliminados).append(nodo)
    return ResultadoLimpieza(limpio, eliminados, conservados)


class _Limpieza:
    """Datos de una limpieza: árbol, grafos y qué sentencias están muertas."""

    def __init__(self, codigo: str):
        resultado = parsear(codigo)
        construccion = construir(resultado)
        self.arbol = resultado.arbol
        self.tokens: list[Token] = resultado.tokens.tokens
        self.texto: str = resultado.tokens.tokenSource.inputStream.strdata
        self.sentencias = construccion.sentencias
        # Un id de nodo solo es único dentro de su CFG.
        self.muertos = {
            (id(cfg), nodo.id): nodo
            for cfg in construccion.cfgs
            for nodo in nodos_inalcanzables(cfg)
        }
        self.protegidas = self._yield_indispensables()

    def esta_muerta(self, s: SentenciaFuente) -> bool:
        return (id(s.cfg), s.nodo.id) in self.muertos

    def es_protegido(self, nodo: Node) -> bool:
        return any(
            s.ctx.start.line <= nodo.linea <= self._ultimo_token(s.ctx).line
            for s in self.protegidas
        )

    def reescribir(self) -> str:
        flujo = self._flujo_sin_perdidas()
        reescritor = TokenStreamRewriter(flujo)
        inicios = [token.start for token in flujo.tokens if token.type != Token.EOF]
        for inicio, fin in self._rangos_a_borrar():
            primero, ultimo = bisect_left(inicios, inicio), bisect_left(inicios, fin) - 1
            reescritor.delete(reescritor.DEFAULT_PROGRAM_NAME, primero, ultimo)
        return reescritor.getDefaultText()

    # ------------------------------------------------------------ del texto a los tokens

    def _flujo_sin_perdidas(self) -> CommonTokenStream:
        """Tokens que, concatenados, reproducen el archivo carácter por carácter."""
        tokens, posicion = [], 0

        def rellenar_hasta(fin: int) -> None:
            for parte in _PARTES_DE_HUECO.finditer(self.texto, posicion, fin):
                relleno = CommonToken(channel=Token.HIDDEN_CHANNEL)
                relleno.start, relleno.stop = parte.start(), parte.end() - 1
                relleno.text = parte.group()
                tokens.append(relleno)

        for original in self.tokens:
            if original.type not in _SIN_TEXTO:
                rellenar_hasta(original.start)
                # Se clona porque el flujo nuevo renumera los tokens que recibe.
                tokens.append(original.clone())
                posicion = original.stop + 1
        rellenar_hasta(len(self.texto))
        tokens.append(self.tokens[-1].clone())  # EOF

        flujo = CommonTokenStream(ListTokenSource(tokens))
        flujo.fill()
        return flujo

    def _ultimo_token(self, ctx: ParserRuleContext) -> Token:
        """Último token con texto de un contexto: sin el NEWLINE ni los DEDENT del final."""
        i = ctx.stop.tokenIndex
        while self.tokens[i].type in _SIN_TEXTO:
            i -= 1
        return self.tokens[i]

    def _fin(self, ctx: ParserRuleContext) -> int:
        return self._ultimo_token(ctx).stop + 1

    def _lineas_completas(self, inicio: int, fin: int) -> Rango:
        """Amplía a líneas enteras: incluye la indentación y el comentario del final."""
        return self.texto.rfind("\n", 0, inicio) + 1, self.texto.find("\n", fin) + 1

    # ------------------------------------------------------------------- qué se borra

    def _rangos_a_borrar(self) -> list[Rango]:
        # Las sentencias hermanas se agrupan por el contexto que las contiene.
        hermanas: dict[ParserRuleContext, list[SentenciaFuente]] = defaultdict(list)
        for sentencia in self.sentencias:
            hermanas[sentencia.ctx.parentCtx].append(sentencia)

        rangos = []
        for padre, grupo in hermanas.items():
            rangos += self._rangos_de_hermanas(padre, grupo)
        return self._descartar_internos(rangos)

    def _rangos_de_hermanas(self, padre, grupo: list[SentenciaFuente]) -> list[Rango]:
        """Qué borrar entre las sentencias de un mismo bloque, o de una misma línea."""
        vivas = [not self.esta_muerta(s) or s in self.protegidas for s in grupo]
        if all(vivas):
            return []
        if not any(vivas) and (palabra_else := _else_de_try(padre)):
            return [self._lineas_completas(palabra_else.start, self._fin(padre))]

        if isinstance(padre, Python3Parser.Simple_stmtsContext):
            if not any(vivas):
                return []  # la línea entera se borra como parte de lo que la contiene
            # "return 1; x()": se borra desde el final de la última sentencia viva.
            ultima_viva = max(i for i, viva in enumerate(vivas) if viva)
            return [(self._fin(grupo[ultima_viva].ctx), self._fin(padre))]

        # Las muertas consecutivas se borran juntas, con los comentarios que haya entre ellas.
        rangos, racha = [], []
        for sentencia, viva in [*zip(grupo, vivas), (None, True)]:
            if not viva:
                racha.append(sentencia)
            elif racha:
                inicio, fin = racha[0].ctx.start.start, self._fin(racha[-1].ctx)
                rangos.append(self._lineas_completas(inicio, fin))
                racha = []
        return rangos

    def _descartar_internos(self, rangos: list[Rango]) -> list[Rango]:
        """Quita los rangos que están dentro de otro o de una sentencia protegida.

        Con las protegidas basta con que se solapen: el rango se amplió a líneas completas y
        puede sobresalir por el salto de línea final.
        """
        protegidos = [(s.ctx.start.start, self._fin(s.ctx)) for s in self.protegidas]
        resultado: list[Rango] = []
        for inicio, fin in sorted(rangos, key=lambda r: (r[0], -r[1])):
            if resultado and inicio < resultado[-1][1]:
                continue
            if not any(inicio < b and a < fin for a, b in protegidos):
                resultado.append((inicio, fin))
        return resultado

    def _yield_indispensables(self) -> list[SentenciaFuente]:
        """Sentencias muertas que hay que conservar para que un generador lo siga siendo.

        Una función es generador por contener `yield`, aunque nunca se ejecute: "return" y
        luego "yield" es la forma usual de escribir un generador vacío. Si todos los yield de
        una función están muertos, se conserva la sentencia que contiene el primero.
        """
        por_contexto = {s.ctx: s for s in self.sentencias}
        con_yield_vivo: set[int] = set()
        primera_muerta: dict[int, SentenciaFuente] = {}
        for expresion in _expresiones_yield(self.arbol):
            contenedoras = _sentencias_que_contienen(expresion, por_contexto)
            if not contenedoras:
                continue  # el yield es de una lambda
            funcion = id(contenedoras[0].cfg)
            muertas = [s for s in contenedoras if self.esta_muerta(s)]
            if muertas:
                primera_muerta.setdefault(funcion, muertas[-1])  # la más externa
            else:
                con_yield_vivo.add(funcion)
        return [s for funcion, s in primera_muerta.items() if funcion not in con_yield_vivo]


def _expresiones_yield(ctx):
    """Recorre el árbol y entrega cada `yield`, en el orden del código."""
    if isinstance(ctx, Python3Parser.Yield_exprContext):
        yield ctx
    elif isinstance(ctx, ParserRuleContext):
        for hijo in ctx.getChildren():
            yield from _expresiones_yield(hijo)


def _sentencias_que_contienen(ctx, por_contexto: dict) -> list[SentenciaFuente]:
    """Sentencias que rodean a `ctx` dentro de su función, de la más interna a la más externa."""
    contenedoras = []
    while ctx and not isinstance(ctx, (Python3Parser.FuncdefContext, Python3Parser.LambdefContext)):
        if ctx in por_contexto:
            contenedoras.append(por_contexto[ctx])
        ctx = ctx.parentCtx
    return contenedoras


def _else_de_try(contenedor: ParserRuleContext) -> Token | None:
    """El token `else` si `contenedor` es el bloque else de un try; si no, None."""
    bloque = contenedor
    if isinstance(contenedor, Python3Parser.Simple_stmtsContext):
        bloque = contenedor.parentCtx  # "else: x()" en una sola línea
    sentencia = bloque.parentCtx
    if isinstance(sentencia, Python3Parser.Try_stmtContext) and sentencia.ELSE():
        if sentencia.block(1 + len(sentencia.except_clause())) is bloque:
            return sentencia.ELSE().symbol
    return None
