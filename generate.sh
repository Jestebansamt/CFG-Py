#!/usr/bin/env sh
# Genera el lexer, el parser y el visitor de Python 3 en src/cfgpy/generated/.
# Uso (con el entorno virtual activo): sh generate.sh
set -e
cd "$(dirname "$0")"

# Debe coincidir con antlr4-python3-runtime en requirements.txt
ANTLR_VERSION=4.13.2
SALIDA=src/cfgpy/generated

mkdir -p "$SALIDA"
# antlr4 se ejecuta desde grammar/ para que la salida no repita esa carpeta
cd grammar
antlr4 -v "$ANTLR_VERSION" -Dlanguage=Python3 -visitor -no-listener \
    -o "../$SALIDA" Python3Lexer.g4 Python3Parser.g4
cd ..

cp grammar/Python3LexerBase.py grammar/Python3ParserBase.py "$SALIDA/"
: > "$SALIDA/__init__.py"
echo "Parser generado en $SALIDA"
