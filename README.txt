CFG-Py
======
Construye el grafo de flujo de control (CFG) de código Python 3 con ANTLR v4, lo analiza
(complejidad ciclomática, código inalcanzable, caminos sin return), elimina el código muerto
y exporta los grafos a Mermaid y Graphviz. Se usa desde la consola o desde una interfaz web.

Proyecto final de Lenguajes de Programación, Universidad Nacional de Colombia.


1. REQUISITOS
-------------
- Python 3.10 o superior.
- Java 11 o superior: solo para generar el parser con ANTLR (paso 3).
- Internet la primera vez: se descargan los paquetes y el .jar de ANTLR.
- Node.js 22.18 o superior: solo para la interfaz web (sección 5).
- Opcional: Graphviz, para convertir los .dot en imágenes (https://graphviz.org/download/).


2. INSTALACIÓN
--------------
Abra una terminal en la carpeta del proyecto.

Windows (cmd):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements-dev.txt
    pip install -e .

Linux / macOS:
    python3 -m venv .venv
    . .venv/bin/activate
    pip install -r requirements-dev.txt
    pip install -e .


3. GENERAR EL PARSER
--------------------
Crea src/cfgpy/generated/ a partir de la gramática que está en grammar/.

Windows:          .\generate.bat
Linux / macOS:    sh generate.sh

Para comprobar que funciona:
    python scripts/smoke_test.py
Debe terminar con "hola.py: sin errores de sintaxis".


4. USO
------
    python -m cfgpy ARCHIVO [--formato mermaid|dot] [--salida CARPETA] [--limpiar]

    --formato   formato del grafo. Por defecto, mermaid.
    --salida    carpeta de resultados. Por defecto, salida/.
    --limpiar   escribe también una copia del código sin las sentencias inalcanzables.

Ejemplo:
    python -m cfgpy examples/estrella.py --formato dot --salida resultados --limpiar

En la consola aparece un resumen por función: complejidad, código inalcanzable y
advertencias. En la carpeta de salida quedan:

    estrella.mmd o estrella.dot   los grafos, uno por función más el del módulo
    estrella_reporte.txt          el mismo resumen de la consola
    estrella_reporte.json         el resumen en JSON, para usarlo desde otro programa
    estrella_limpio.py            el código sin sentencias inalcanzables (con --limpiar)

Cómo ver los grafos:
- .mmd: pegue el contenido en https://mermaid.live
- .dot: dot -Tpng resultados/estrella.dot -o estrella.png

Cómo leerlos: los óvalos son ENTRY y EXIT, los rombos son decisiones (if, elif, case, while,
for) y los rectángulos, sentencias. El borde rojo punteado marca el código inalcanzable.


5. INTERFAZ WEB
---------------
Compílela una sola vez:
    cd frontend
    npm install
    npm run build
    cd ..

Ábrala con:
    python -m cfgpy serve [--puerto 8000]
y entre a http://127.0.0.1:8000. Una vez compilada, funciona sin internet.

1. El ejemplo estrella viene cargado. Elija otro en la lista o escriba su propio código.
2. Pulse "Analizar" (o Ctrl+Enter). Hay una pestaña por función, y un punto rojo en las que
   tienen código inalcanzable.
3. Pulse un nodo para ver su línea en el editor, o una línea para ver su nodo.
4. "Simular camino" recorre una ejecución posible, elegida al azar, desde ENTRY hasta EXIT.
5. "Código limpio" compara el código original con el que queda sin sentencias inalcanzables.
6. PNG, SVG y Mermaid descargan el grafo de la pestaña abierta.

Para modificar la interfaz, deje corriendo "python -m cfgpy serve" y, en otra terminal,
"npm run dev" dentro de frontend/.


6. EJEMPLOS
-----------
- examples/*.py          un archivo por caso; estrella.py los reúne.
- examples/salidas/      los grafos y reportes esperados de cada ejemplo.
- examples/png/          los grafos en imagen. Se regeneran con:
                         python scripts/generar_png.py


7. PRUEBAS
----------
    python -m pytest -q              parser, grafo, análisis, limpieza, consola y API
    python -m pytest tests/e2e -q    interfaz en un navegador; antes hay que compilarla
    npm test                         simulación de caminos; dentro de frontend/

Las pruebas en navegador usan Edge o Chrome. Si no tiene ninguno, instale uno con
"python -m playwright install chromium". Guardan las capturas en docs/capturas/.

Si un cambio modifica los grafos a propósito, actualice las salidas esperadas (muestra el
diff) con:
    python scripts/actualizar_golden.py

La comparación de la complejidad con radon está en docs/validacion_radon.md.


8. LIMITACIONES
---------------
- La gramática cubre Python 3.6 más match/case. No acepta :=, except*, parámetros solo
  posicionales (/) ni with (a as b, c as d): los reporta como errores de sintaxis.
- El modelo de excepciones es simplificado. Está descrito al inicio de
  src/cfgpy/cfg/builder.py.
- No se evalúan condiciones constantes, como while True.


9. ESTRUCTURA
-------------
    grammar/               gramática de antlr/grammars-v4 y clases base
    src/cfgpy/parser.py    entrada a ANTLR y errores de sintaxis
    src/cfgpy/cfg/         modelo del grafo y visitor que lo construye
    src/cfgpy/analysis/    complejidad, inalcanzables, caminos sin return y reportes
    src/cfgpy/transform/   eliminación de código muerto
    src/cfgpy/export/      Mermaid, DOT y JSON
    src/cfgpy/cli.py       línea de comandos
    src/cfgpy/api.py       servidor de la interfaz web
    frontend/              interfaz web (React y TypeScript)
    tests/                 pruebas; las de la interfaz, en tests/e2e/
