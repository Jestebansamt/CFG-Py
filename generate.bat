@echo off
rem Genera el lexer, el parser y el visitor de Python 3 en src\cfgpy\generated\.
rem Uso (con el entorno virtual activo): generate.bat
setlocal
cd /d "%~dp0"

rem Debe coincidir con antlr4-python3-runtime en requirements.txt
set ANTLR_VERSION=4.13.2
set SALIDA=src\cfgpy\generated

if not exist "%SALIDA%" mkdir "%SALIDA%"
rem antlr4 se ejecuta desde grammar\ para que la salida no repita esa carpeta
cd grammar
antlr4 -v %ANTLR_VERSION% -Dlanguage=Python3 -visitor -no-listener -o "..\%SALIDA%" Python3Lexer.g4 Python3Parser.g4
if errorlevel 1 exit /b 1
cd ..

copy /y grammar\Python3LexerBase.py "%SALIDA%" >nul || exit /b 1
copy /y grammar\Python3ParserBase.py "%SALIDA%" >nul || exit /b 1
type nul > "%SALIDA%\__init__.py"
echo Parser generado en %SALIDA%
