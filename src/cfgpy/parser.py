"""Puerta de entrada a ANTLR: convierte código fuente en un árbol sintáctico.

El resto del proyecto llama a `parsear` y no necesita saber cómo se arman el
lexer, el flujo de tokens y el parser.
"""

from dataclasses import dataclass, field
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

from cfgpy.generated.Python3Lexer import Python3Lexer
from cfgpy.generated.Python3Parser import Python3Parser


@dataclass(frozen=True)
class ErrorSintaxis:
    """Un error de sintaxis reportado por el lexer o el parser."""

    linea: int
    columna: int
    mensaje: str

    def __str__(self) -> str:
        return f"línea {self.linea}, columna {self.columna}: {self.mensaje}"


@dataclass
class ResultadoParseo:
    """Lo que produce ANTLR: árbol, tokens y errores encontrados."""

    arbol: Python3Parser.File_inputContext
    tokens: CommonTokenStream
    parser: Python3Parser
    errores: list[ErrorSintaxis] = field(default_factory=list)


class _RecolectorErrores(ErrorListener):
    """Guarda los errores en una lista en vez de imprimirlos en consola."""

    def __init__(self):
        super().__init__()
        self.errores: list[ErrorSintaxis] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        self.errores.append(ErrorSintaxis(line, column, msg))


def parsear(codigo: str) -> ResultadoParseo:
    """Parsea código Python 3. Los errores quedan en `errores`; no lanza excepción."""
    # La gramática exige que toda sentencia simple termine en NEWLINE, y el lexer
    # falla si la última línea solo tiene espacios. Los blancos del final no
    # significan nada en Python, así que se reemplazan por un único salto.
    codigo = codigo.rstrip() + "\n"

    recolector = _RecolectorErrores()
    lexer = Python3Lexer(InputStream(codigo))
    lexer.removeErrorListeners()
    lexer.addErrorListener(recolector)

    tokens = CommonTokenStream(lexer)
    parser = Python3Parser(tokens)
    parser.removeErrorListeners()
    parser.addErrorListener(recolector)

    arbol = parser.file_input()
    return ResultadoParseo(arbol, tokens, parser, recolector.errores)


def leer_codigo(ruta: str | Path) -> str:
    """Lee un archivo .py en UTF-8 (con o sin BOM) y normaliza los saltos de línea."""
    return Path(ruta).read_text(encoding="utf-8-sig")
