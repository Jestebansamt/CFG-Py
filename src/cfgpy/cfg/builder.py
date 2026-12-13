"""Construye un CFG por función recorriendo el árbol de ANTLR con un Visitor.

Idea central
------------
Cada `visit` de una sentencia recibe las salidas *anteriores* (aristas que todavía no
tienen destino) y devuelve las salidas *siguientes*. Así las piezas se encadenan: lo que
devuelve una sentencia es lo que recibe la próxima.

El `visit` de ANTLR solo acepta el contexto como parámetro, por eso las salidas anteriores
viajan en el atributo `self._anteriores`. El método `_procesar` es el único que lo escribe.

Modelo simplificado de excepciones
----------------------------------
- Cada sentencia simple dentro de un `try` con manejadores puede saltar a cada `except`
  del `try` más cercano que los tenga. No se comparan los tipos de excepción.
- `if`, `while` y `for` no lanzan por sí mismos (sí las sentencias de adentro), para que
  una condición tenga siempre dos salidas. `break` y `continue` tampoco lanzan.
- Un manejador siempre se considera alcanzable si su `try` lo es.
- `raise` dentro de un `try` con manejadores va a ellos; si no, va a EXIT.
- Una excepción implícita que nadie captura no se dibuja, ni dentro ni fuera de un `try`.
- `finally` es un único nodo compartido por todas las salidas del `try`. Desde su última
  sentencia sale una arista por cada destino original, con el motivo como etiqueta.
- `with` es flujo lineal: no se modela que pueda silenciar excepciones.
"""

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import NamedTuple

from antlr4 import ParserRuleContext

from cfgpy.cfg.model import CFG, Node, TipoNodo
from cfgpy.generated.Python3Parser import Python3Parser
from cfgpy.generated.Python3ParserVisitor import Python3ParserVisitor
from cfgpy.parser import ResultadoParseo

NOMBRE_MODULO = "<module>"


class ErrorSemantico(ValueError):
    """Código que la gramática acepta pero Python no, como un break fuera de un bucle."""

    def __init__(self, linea: int, mensaje: str):
        super().__init__(f"línea {linea}: {mensaje}")
        self.linea = linea
        self.mensaje = mensaje


class Salida(NamedTuple):
    """Arista pendiente: se conoce el origen y la etiqueta, pero aún no el destino."""

    nodo: Node
    etiqueta: str | None = None


Salidas = list[Salida]


class SentenciaFuente(NamedTuple):
    """Relaciona una sentencia del árbol de ANTLR con el primer nodo que generó.

    El modelo no puede guardar el contexto de ANTLR (es independiente de él), pero la
    eliminación de código muerto necesita volver del grafo al código fuente.
    """

    ctx: ParserRuleContext
    cfg: CFG
    nodo: Node


@dataclass
class Construccion:
    """Todo lo que produce el builder para un archivo."""

    cfgs: list[CFG]
    sentencias: list[SentenciaFuente]


@dataclass(eq=False)
class ContextoBucle:
    """Destinos de break y continue mientras se recorre el cuerpo de un bucle."""

    cabecera: Node  # destino de continue
    nivel_try: int  # cuántos try rodean al bucle: un salto solo pasa por los de adentro
    salidas_break: Salidas = field(default_factory=list)  # se conectan después del bucle


@dataclass(eq=False)
class ContextoTry:
    """Estado de un try mientras se recorren su cuerpo, sus except y su else."""

    tiene_finally: bool
    captura: bool  # True solo mientras se recorre el cuerpo, si hay algún except
    lanzan: list[Node] = field(default_factory=list)  # nodos que saltan a los except
    # Saltos detenidos en el finally, agrupados por destino original.
    pendientes: "dict[Salto, Salidas]" = field(default_factory=dict)


@dataclass(frozen=True)
class Salto:
    """Destino de un salto: un bucle, los except de un try, o EXIT si `contexto` es None."""

    etiqueta: str
    contexto: ContextoBucle | ContextoTry | None = None


class ConstructorCFG(Python3ParserVisitor):
    """Visitor que llena `self.cfgs`: primero el del módulo y luego uno por función."""

    def __init__(self, tokens):
        self._tokens = tokens
        self.cfgs: list[CFG] = []
        self.sentencias: list[SentenciaFuente] = []
        # Estado de la función que se está construyendo (ver _construir).
        self._cfg: CFG | None = None
        self._anteriores: Salidas = []
        self._pila_bucles: list[ContextoBucle] = []
        self._pila_try: list[ContextoTry] = []
        # Clases y funciones que rodean la posición actual: da nombres como "Clase.metodo".
        self._ambito: list[str] = []

    # ------------------------------------------------------------------ utilidades

    def _procesar(self, ctx: ParserRuleContext, anteriores: Salidas) -> Salidas:
        """Visita una sentencia a partir de `anteriores` y devuelve sus salidas."""
        self._anteriores = anteriores
        return self.visit(ctx)

    def _conectar(self, salidas: Salidas, destino: Node) -> None:
        for salida in salidas:
            self._cfg.agregar_arista(salida.nodo, destino, salida.etiqueta)

    def _nuevo_nodo(self, tipo: TipoNodo, texto: str, linea: int, anteriores: Salidas) -> Node:
        """Crea un nodo y le conecta las salidas anteriores.

        Si `anteriores` está vacío, el nodo queda sin aristas de entrada: es código muerto.
        """
        nodo = self._cfg.agregar_nodo(tipo, texto, linea)
        self._conectar(anteriores, nodo)
        if tipo in (TipoNodo.STATEMENT, TipoNodo.RETURN) and (captura := self._try_que_captura()):
            self._saltar(nodo, Salto("excepción", captura))
        return nodo

    def _texto(self, inicio, fin) -> str:
        """Texto fuente entre dos tokens, sin comentarios y en una sola línea.

        Se respeta si había o no espacio entre cada par de tokens. Los comentarios y los
        saltos de línea dentro de paréntesis no llegan como tokens, así que se pierden aquí.
        """
        partes, anterior = [], None
        for token in self._tokens.tokens[inicio.tokenIndex : fin.tokenIndex + 1]:
            if anterior is not None and token.start > anterior.stop + 1:
                # "f(\n    a,\n)" se escribe "f(a,)": sin espacio junto al paréntesis.
                junto_a_parentesis = anterior.text in "([{" or token.text in ")]}"
                if not (junto_a_parentesis and token.line != anterior.line):
                    partes.append(" ")
            partes.append(token.text)
            anterior = token
        return "".join(partes)

    def _cabecera(self, ctx: ParserRuleContext, ultimo: ParserRuleContext) -> str:
        """Texto de una sentencia compuesta sin su bloque: desde `ctx` hasta `ultimo`."""
        inicio = ctx.start
        # En "async for" y "async with" la palabra async pertenece a la regla padre.
        if isinstance(ctx.parentCtx, Python3Parser.Async_stmtContext):
            inicio = ctx.parentCtx.start
        return self._texto(inicio, ultimo.stop)

    # ------------------------------------------------------------ módulo y funciones

    @contextmanager
    def _estado_nuevo(self, cfg: CFG):
        """Trabaja sobre otro CFG, con las pilas vacías, y al salir restaura lo anterior.

        Hace falta porque puede haber funciones anidadas: los bucles y los try de la
        función externa no son destino de los saltos de la interna.
        """
        externo = (self._cfg, self._anteriores, self._pila_bucles, self._pila_try)
        self._cfg, self._anteriores, self._pila_bucles, self._pila_try = cfg, [], [], []
        yield
        self._cfg, self._anteriores, self._pila_bucles, self._pila_try = externo

    def _construir(self, nombre: str, linea: int | None, cuerpo) -> None:
        """Construye el CFG de un cuerpo (función o módulo) y lo agrega a `cfgs`.

        `cuerpo` recibe las salidas de ENTRY y devuelve las del final.
        """
        cfg = CFG(nombre, linea)
        self.cfgs.append(cfg)
        with self._estado_nuevo(cfg):
            finales = cuerpo([Salida(cfg.entry)])
            # Lo que llega al final del cuerpo sin return también termina en EXIT.
            self._conectar(finales, cfg.exit)

    def visitFile_input(self, ctx: Python3Parser.File_inputContext):
        self._construir(NOMBRE_MODULO, None, lambda a: self._secuencia(ctx.stmt(), a))

    def _secuencia(self, sentencias, anteriores: Salidas) -> Salidas:
        """Encadena una lista de sentencias."""
        for sentencia in sentencias:
            id_siguiente = len(self._cfg.nodos)
            anteriores = self._procesar(sentencia, anteriores)
            primero = self._cfg.nodos[id_siguiente]
            self.sentencias.append(SentenciaFuente(sentencia, self._cfg, primero))
        return anteriores

    def visitBlock(self, ctx: Python3Parser.BlockContext) -> Salidas:
        # Un bloque es "a; b" en la misma línea, o varias sentencias con indentación.
        if ctx.simple_stmts():
            return self._procesar(ctx.simple_stmts(), self._anteriores)
        return self._secuencia(ctx.stmt(), self._anteriores)

    def visitSimple_stmts(self, ctx: Python3Parser.Simple_stmtsContext) -> Salidas:
        return self._secuencia(ctx.simple_stmt(), self._anteriores)

    def visitFuncdef(self, ctx: Python3Parser.FuncdefContext) -> Salidas:
        """Para quien la contiene, una función es una sentencia más; su cuerpo va aparte."""
        fin = ctx.test() or ctx.parameters()
        inicio = ctx.start
        if isinstance(ctx.parentCtx, (Python3Parser.Async_funcdefContext, Python3Parser.Async_stmtContext)):
            inicio = ctx.parentCtx.start
        nodo = self._nuevo_nodo(
            TipoNodo.STATEMENT, self._texto(inicio, fin.stop), ctx.start.line, self._anteriores
        )

        self._ambito.append(ctx.name().getText())
        self._construir(
            ".".join(self._ambito), ctx.start.line, lambda a: self._procesar(ctx.block(), a)
        )
        self._ambito.pop()
        return [Salida(nodo)]

    def visitClassdef(self, ctx: Python3Parser.ClassdefContext) -> Salidas:
        """Una clase es una sentencia lineal; de su cuerpo solo interesan los métodos."""
        paren = ctx.CLOSE_PAREN()
        fin = paren.symbol if paren else ctx.name().stop
        nodo = self._nuevo_nodo(
            TipoNodo.STATEMENT, self._texto(ctx.start, fin), ctx.start.line, self._anteriores
        )

        self._ambito.append(ctx.name().getText())
        # El cuerpo se recorre sobre un CFG auxiliar que se descarta: sirve para
        # encontrar los métodos (cada uno agrega su propio CFG a self.cfgs).
        with self._estado_nuevo(CFG("cuerpo de clase")):
            self._procesar(ctx.block(), [])
        self._ambito.pop()
        return [Salida(nodo)]

    def visitDecorated(self, ctx: Python3Parser.DecoratedContext) -> Salidas:
        # Los decoradores no cambian el flujo: se visita directamente lo decorado.
        definicion = ctx.classdef() or ctx.funcdef() or ctx.async_funcdef()
        return self._procesar(definicion, self._anteriores)

    def visitAsync_funcdef(self, ctx: Python3Parser.Async_funcdefContext) -> Salidas:
        return self._procesar(ctx.funcdef(), self._anteriores)

    def visitAsync_stmt(self, ctx: Python3Parser.Async_stmtContext) -> Salidas:
        return self._procesar(ctx.funcdef() or ctx.with_stmt() or ctx.for_stmt(), self._anteriores)

    # ------------------------------------------------------------ sentencias simples

    def visitSimple_stmt(self, ctx: Python3Parser.Simple_stmtContext) -> Salidas:
        """Asignaciones, llamadas, import, pass...: un nodo y se sigue de largo."""
        flujo = ctx.flow_stmt()
        if flujo and not flujo.yield_stmt():  # yield no interrumpe el flujo
            return self._procesar(flujo.getChild(0), self._anteriores)
        nodo = self._nuevo_nodo(
            TipoNodo.STATEMENT, self._texto(ctx.start, ctx.stop), ctx.start.line, self._anteriores
        )
        return [Salida(nodo)]

    # ---------------------------------------------------------------------- saltos
    #
    # Todos devuelven []: la sentencia que sigue a un salto no recibe aristas.

    def _try_que_captura(self) -> ContextoTry | None:
        """El try más cercano que puede capturar una excepción lanzada aquí."""
        return next((t for t in reversed(self._pila_try) if t.captura), None)

    def _saltar(self, origen: Node, salto: Salto) -> None:
        """Lleva `origen` a su destino, o al primer finally que haya en el camino.

        El finally guarda el salto y lo reanuda cuando termina (ver _finally). Como lo
        reanuda con este mismo método, los finally anidados se recorren uno por uno.
        """
        destino = salto.contexto
        if destino is None:
            nivel = 0
        elif isinstance(destino, ContextoBucle):
            nivel = destino.nivel_try
        else:
            nivel = self._pila_try.index(destino) + 1

        for contexto in reversed(self._pila_try[nivel:]):
            if contexto.tiene_finally:
                salidas = contexto.pendientes.setdefault(salto, [])
                salidas.append(Salida(origen, salto.etiqueta))
                return

        if destino is None:
            self._cfg.agregar_arista(origen, self._cfg.exit, salto.etiqueta)
        elif isinstance(destino, ContextoTry):
            destino.lanzan.append(origen)
        elif salto.etiqueta == "break":
            destino.salidas_break.append(Salida(origen, salto.etiqueta))
        else:
            self._cfg.agregar_arista(origen, destino.cabecera, salto.etiqueta)

    def _nodo_salto(self, tipo: TipoNodo, ctx: ParserRuleContext) -> Node:
        return self._nuevo_nodo(
            tipo, self._texto(ctx.start, ctx.stop), ctx.start.line, self._anteriores
        )

    def _bucle_actual(self, ctx: ParserRuleContext) -> ContextoBucle:
        # La gramática acepta un break suelto; Python lo rechaza al compilar.
        if not self._pila_bucles:
            raise ErrorSemantico(ctx.start.line, f"'{ctx.getText()}' fuera de un bucle")
        return self._pila_bucles[-1]

    def visitBreak_stmt(self, ctx: Python3Parser.Break_stmtContext) -> Salidas:
        bucle = self._bucle_actual(ctx)
        nodo = self._nodo_salto(TipoNodo.BREAK, ctx)
        self._saltar(nodo, Salto("break", bucle))
        return []

    def visitContinue_stmt(self, ctx: Python3Parser.Continue_stmtContext) -> Salidas:
        bucle = self._bucle_actual(ctx)
        nodo = self._nodo_salto(TipoNodo.CONTINUE, ctx)
        self._saltar(nodo, Salto("continue", bucle))
        return []

    def visitReturn_stmt(self, ctx: Python3Parser.Return_stmtContext) -> Salidas:
        if self._cfg.nombre == NOMBRE_MODULO:
            raise ErrorSemantico(ctx.start.line, "'return' fuera de una función")
        nodo = self._nodo_salto(TipoNodo.RETURN, ctx)
        self._saltar(nodo, Salto("return"))
        return []

    def visitRaise_stmt(self, ctx: Python3Parser.Raise_stmtContext) -> Salidas:
        nodo = self._nodo_salto(TipoNodo.RAISE, ctx)
        captura = self._try_que_captura()
        self._saltar(nodo, Salto("excepción", captura) if captura else Salto("raise"))
        return []

    # ----------------------------------------------------------------- if y bucles

    def visitIf_stmt(self, ctx: Python3Parser.If_stmtContext) -> Salidas:
        """Cada elif es una condición nueva en la rama False de la anterior."""
        bloques = ctx.block()
        palabras = [ctx.IF(), *ctx.ELIF()]
        entrada, salidas = self._anteriores, []

        for palabra, condicion, bloque in zip(palabras, ctx.test(), bloques):
            nodo = self._nuevo_nodo(
                TipoNodo.CONDITION,
                self._texto(palabra.symbol, condicion.stop),
                palabra.symbol.line,
                entrada,
            )
            salidas += self._procesar(bloque, [Salida(nodo, "True")])
            entrada = [Salida(nodo, "False")]

        if ctx.ELSE():
            return salidas + self._procesar(bloques[-1], entrada)
        return salidas + entrada

    def visitMatch_stmt(self, ctx: Python3Parser.Match_stmtContext) -> Salidas:
        """match se trata como una cadena de if/elif: un case por condición.

        `case _:` sin guarda acepta cualquier valor, así que equivale a un else.
        """
        sujeto = self._nuevo_nodo(
            TipoNodo.STATEMENT,
            self._cabecera(ctx, ctx.subject_expr()),
            ctx.start.line,
            self._anteriores,
        )
        entrada, salidas = [Salida(sujeto)], []

        for caso in ctx.case_block():
            if caso.patterns().getText() == "_" and not caso.guard():
                salidas += self._procesar(caso.block(), entrada)
                entrada = []
                continue
            fin = caso.guard() or caso.patterns()
            nodo = self._nuevo_nodo(
                TipoNodo.CONDITION, self._texto(caso.start, fin.stop), caso.start.line, entrada
            )
            salidas += self._procesar(caso.block(), [Salida(nodo, "True")])
            entrada = [Salida(nodo, "False")]
        return salidas + entrada

    def visitWhile_stmt(self, ctx: Python3Parser.While_stmtContext) -> Salidas:
        return self._bucle(ctx, ctx.test())

    def visitFor_stmt(self, ctx: Python3Parser.For_stmtContext) -> Salidas:
        return self._bucle(ctx, ctx.testlist())

    def _bucle(self, ctx, fin_cabecera: ParserRuleContext) -> Salidas:
        """Estructura común de while y for.

        La cabecera decide: True entra al cuerpo y False termina el bucle. En un for,
        True significa "queda otro elemento". El else cuelga de la rama False, por eso
        un break, que sale directo, no pasa por él.
        """
        cabecera = self._nuevo_nodo(
            TipoNodo.LOOP, self._cabecera(ctx, fin_cabecera), ctx.start.line, self._anteriores
        )
        bloques = ctx.block()

        bucle = ContextoBucle(cabecera, nivel_try=len(self._pila_try))
        self._pila_bucles.append(bucle)
        fin_cuerpo = self._procesar(bloques[0], [Salida(cabecera, "True")])
        self._conectar(fin_cuerpo, cabecera)  # arista de regreso
        # El else se visita con el bucle ya cerrado: un break ahí es del bucle externo.
        self._pila_bucles.pop()

        salidas = [Salida(cabecera, "False")]
        if ctx.ELSE():
            salidas = self._procesar(bloques[1], salidas)
        return salidas + bucle.salidas_break

    # ------------------------------------------------------------- try, finally y with

    def visitTry_stmt(self, ctx: Python3Parser.Try_stmtContext) -> Salidas:
        nodo_try = self._nuevo_nodo(TipoNodo.TRY, "try", ctx.start.line, self._anteriores)
        # Orden de los bloques en la gramática: cuerpo, uno por except, [else], [finally].
        bloques = ctx.block()
        clausulas = ctx.except_clause()
        contexto = ContextoTry(tiene_finally=bool(ctx.FINALLY()), captura=bool(clausulas))
        self._pila_try.append(contexto)

        salidas = self._procesar(bloques[0], [Salida(nodo_try)])
        # Desde aquí una excepción ya no la atrapan estos except, pero sí pasa por el finally.
        contexto.captura = False

        salidas_except = []
        lanzan = self._origenes_de_excepcion(nodo_try, contexto)
        for clausula, bloque in zip(clausulas, bloques[1:]):
            salidas_except += self._except(clausula, bloque, lanzan)

        if ctx.ELSE():  # solo si el cuerpo terminó normalmente
            salidas = self._procesar(bloques[1 + len(clausulas)], salidas)
        salidas = salidas + salidas_except

        self._pila_try.pop()
        if ctx.FINALLY():
            linea = ctx.FINALLY().symbol.line
            salidas = self._finally(nodo_try, contexto, bloques[-1], linea, salidas)
        return salidas

    def _origenes_de_excepcion(self, nodo_try: Node, contexto: ContextoTry) -> list[Node]:
        """Nodos desde los que se llega a los except.

        Si ninguna sentencia alcanzable del cuerpo puede lanzar (por ejemplo, si solo hay
        un break), se usa el propio try, para no declarar muertos sus manejadores.
        """
        vivos = self._cfg.alcanzables_desde(nodo_try)
        if any(nodo.id in vivos for nodo in contexto.lanzan):
            return contexto.lanzan
        return [nodo_try, *contexto.lanzan]

    def _except(self, clausula, bloque, lanzan: list[Node]) -> Salidas:
        """Un manejador: lo alcanza cada nodo que lanza. Devuelve las salidas del bloque."""
        tipo = clausula.test()
        etiqueta = self._texto(clausula.start, tipo.stop) if tipo else "except"
        nodo = self._nuevo_nodo(
            TipoNodo.EXCEPT,
            self._texto(clausula.start, clausula.stop),
            clausula.start.line,
            [Salida(origen, etiqueta) for origen in lanzan],
        )
        return self._procesar(bloque, [Salida(nodo)])

    def _finally(
        self, nodo_try: Node, contexto: ContextoTry, bloque, linea: int, normales: Salidas
    ) -> Salidas:
        """Recibe todas las salidas del try y las reanuda hacia su destino original."""
        # Un salto que está en código muerto no debe reanudarse: haría parecer alcanzable
        # su destino. Todo el cuerpo se alcanza a través del nodo try, así que basta un
        # recorrido desde él.
        vivos = self._cfg.alcanzables_desde(nodo_try)

        def ocurre(salidas: Salidas) -> bool:
            return any(s.nodo.id in vivos for s in salidas)

        saltos = [salto for salto, salidas in contexto.pendientes.items() if ocurre(salidas)]
        termina_normal = ocurre(normales)

        entradas = normales + [s for salidas in contexto.pendientes.values() for s in salidas]
        nodo = self._nuevo_nodo(TipoNodo.FINALLY, "finally", linea, entradas)
        finales = self._procesar(bloque, [Salida(nodo)])

        # Sin saltos es flujo normal. Sin finales, el propio finally salta (por ejemplo, con
        # un return) y, como en Python, eso descarta los saltos pendientes.
        if not saltos or not finales:
            return finales

        # Las continuaciones deben salir de un solo nodo sin otras ramas. Si el finally
        # termina en un if o un bucle, se agrega un nodo de unión.
        if len(finales) > 1 or finales[0].etiqueta:
            finales = [Salida(self._nuevo_nodo(TipoNodo.UNION, "fin de finally", linea, finales))]
        ultimo = finales[0].nodo
        self._cfg.finales_de_finally[ultimo.id] = nodo.id
        for salto in saltos:
            self._saltar(ultimo, salto)
        return [Salida(ultimo, "normal")] if termina_normal else []

    def visitWith_stmt(self, ctx: Python3Parser.With_stmtContext) -> Salidas:
        texto = self._cabecera(ctx, ctx.with_item()[-1])
        nodo = self._nuevo_nodo(TipoNodo.STATEMENT, texto, ctx.start.line, self._anteriores)
        return self._procesar(ctx.block(), [Salida(nodo)])


def construir(resultado: ResultadoParseo) -> Construccion:
    """Construye los CFG de un código ya parseado.

    Con errores de sintaxis el árbol está incompleto y el grafo no sería confiable.
    """
    if resultado.errores:
        raise ValueError(f"El código tiene errores de sintaxis: {resultado.errores[0]}")
    constructor = ConstructorCFG(resultado.tokens)
    constructor.visit(resultado.arbol)
    return Construccion(constructor.cfgs, constructor.sentencias)


def construir_cfgs(resultado: ResultadoParseo) -> list[CFG]:
    """Solo los CFG, empezando por el del módulo."""
    return construir(resultado).cfgs
