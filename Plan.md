# PLAN.md — CFG-Py

Plan completo del proyecto. Se ejecuta en orden, fase por fase, incluyendo los puntos de
control en el lugar donde aparecen. Las reglas generales (arquitectura, pruebas, dirección
visual, requisitos del curso) están en CLAUDE.md. El avance se registra en PROGRESO.md.

Orden:
Fase 1 → Fase 2 → Punto de control A → Fase 3 → Fase 4 → Fase 5 → Punto de control B
(PAUSA OBLIGATORIA) → Fase 6 → Fase 7 → Punto de control C → Fase 8 → Punto de control D
→ Fases 9 a 13 → Punto de control E

Al terminar cada fase: correr la suite completa (`python -m pytest -q`), registrar en
PROGRESO.md qué se hizo, el resultado de pytest y las decisiones o simplificaciones tomadas.

---

## Bloque 1 — Núcleo: parser y CFG

### Fase 1: Entorno y parser

1. Revisar el entorno: versión de Python (se necesita 3.10+) y si Java está instalado.
   Crear un entorno virtual `.venv`. Informar qué falta antes de instalarlo.
2. Crear la estructura de carpetas definida en CLAUDE.md, con `__init__.py` donde haga
   falta, un `.gitignore` (`.venv`, `__pycache__`, `node_modules`, `dist`),
   `requirements.txt` con `antlr4-tools` y `antlr4-python3-runtime`, y
   `requirements-dev.txt` con `pytest` y `pytest-cov`.
3. Descargar la gramática Python3 del repositorio antlr/grammars-v4 (carpeta
   `python/python3`): `Python3Lexer.g4`, `Python3Parser.g4` y los archivos del target
   Python (las clases base `Python3LexerBase` / `Python3ParserBase` y, si existe, el
   script que adapta la gramática al target Python). Revisar el README de esa carpeta y
   aplicar lo que indique para el target Python. Poner los `.g4` en `grammar/`.
   Si la descarga no es posible, detenerse y pedir que se pongan los archivos a mano en
   `grammar/`.
4. Crear `generate.sh` (y `generate.bat` si el sistema es Windows) que ejecute antlr4 con
   `-Dlanguage=Python3 -visitor -no-listener`, deje la salida en `src/cfgpy/generated/`
   y copie ahí las clases base. Fijar la versión de ANTLR para que la del generador sea
   la misma que la del runtime en `requirements.txt`.
5. Crear `examples/hola.py` con una función que tenga if/elif/else, un for con break, un
   while y un try/except. Crear `scripts/smoke_test.py` que lo parsee, imprima el árbol
   con `toStringTree` e informe si hubo errores de sintaxis.
6. Ejecutar el smoke test y registrar la salida en PROGRESO.md, junto con los comandos
   exactos para repetir todo desde cero.

Criterio de éxito: el árbol muestra reglas como `funcdef`, `if_stmt`, `for_stmt`,
`try_stmt`, sin errores de sintaxis, y no aparece el aviso de versiones de ANTLR
distintas.

### Fase 2: Modelo del CFG y exportadores

1. Implementar `src/cfgpy/cfg/model.py` (sin importar nada de ANTLR):
   - `Node`: id, tipo (ENTRY, EXIT, STATEMENT, CONDITION, LOOP, RETURN, BREAK, CONTINUE,
     RAISE, TRY, EXCEPT, FINALLY…), texto de la sentencia, línea de origen.
   - `Edge`: origen, destino, etiqueta opcional ("True", "False", "break", "continue",
     "except ValueError", "finally"…).
   - `CFG`: nombre de la función, nodos, aristas, entry, exit, y métodos útiles
     (sucesores, predecesores, agregar nodo/arista).
2. Implementar `export/mermaid.py` y `export/dot.py`. Las condiciones se dibujan como
   rombo, ENTRY/EXIT como óvalo y las sentencias como rectángulo. Las aristas llevan su
   etiqueta. Escapar correctamente comillas y caracteres especiales del código.
3. Tests: construir un CFG a mano (sin parser) y verificar la salida de ambos
   exportadores.

### Punto de control A — Base

No agregar funcionalidades nuevas, solo verificar:
1. Que todos los archivos de `examples/` se parseen sin errores de sintaxis, y que un
   archivo con un error a propósito sí se reporte con su línea.
2. Que los exportadores Mermaid y DOT generen texto válido para un CFG armado a mano. Si
   Graphviz está instalado, validar el DOT con `dot -Tsvg`; si no, anotarlo en
   PROGRESO.md.
3. Que borrar `src/cfgpy/generated/` y regenerar deje todo funcionando.

Correr la suite completa y reportar según la sección "Pruebas" de CLAUDE.md.

### Fase 3: Visitor básico

Implementar `cfg/builder.py` como subclase del Visitor generado. Soporta en esta fase:
- Funciones: un CFG por `funcdef`, más uno para el código a nivel de módulo.
- Sentencias simples (flujo lineal).
- if / elif / else encadenados (cada elif es una nueva condición en la rama False).
- while y for, incluida su cláusula else (el else solo se ejecuta si el bucle termina
  SIN break).

Patrón: cada visit de una sentencia compuesta recibe los nodos "anteriores" y devuelve la
lista de nodos "salientes" pendientes de conectar.

Crear un ejemplo en `examples/` para cada caso, con su `.mmd` generado, y tests en
`tests/test_builder_if.py` y `tests/test_builder_loops.py`.

### Fase 4: Saltos (break, continue, return)

Agregar break, continue y return usando la pila de contextos de bucle. Casos que deben
funcionar, cada uno con su ejemplo en `examples/` y su test con las aristas esperadas:
- break y continue en bucles anidados (afectan solo al bucle más interno).
- break dentro de un for con else (no debe pasar por el else).
- return a mitad de función dentro de un if.
- Sentencias después de return/break/continue: se crean como nodos SIN predecesores.

### Fase 5: Excepciones

Agregar try/except/else/finally, raise y with. Modelo simplificado, documentado en
comentarios y en PROGRESO.md:
- Cada sentencia del bloque try puede saltar a cada except.
- else se ejecuta si el try termina normalmente.
- finally recibe todas las salidas (normal, desde except, y también return/break/continue
  ocurridos dentro del try), y desde finally se continúa hacia el destino original.
- raise fuera de un try que lo capture va a EXIT.
- with se trata como flujo lineal.

Crear el **ejemplo estrella** `examples/estrella.py`: bucles anidados con break y
continue, un try/except/finally, un return a mitad de función, código muerto después de
un return, y una función con un camino que termina sin return.

### Punto de control B — El CFG (PAUSA OBLIGATORIA al final)

No agregar funcionalidades.
1. Crear `tests/test_invariantes.py`, que construya el CFG de TODOS los ejemplos y
   compruebe:
   - Cada función tiene exactamente un ENTRY y un EXIT; EXIT no tiene aristas de salida.
   - Todo nodo, salvo ENTRY, tiene predecesores, o está marcado como inalcanzable.
   - Todo break apunta a la salida de su bucle más interno, y todo continue a su cabecera
     (o al finally correspondiente, si lo hay).
   - Todo return y todo raise sin try que lo capture llega a EXIT (o pasa antes por
     finally).
   - Los nodos de condición tienen exactamente dos salidas (True/False).
2. Comprobar que cada caso difícil tiene su test con las aristas exactas esperadas: elif
   encadenado, break/continue en bucles anidados, for-else con break, return a mitad de
   función, try/except/else/finally, return dentro de try con finally.
3. Crear `scripts/actualizar_golden.py` y generar los golden de todos los ejemplos en
   `examples/salidas/`.

**PAUSA OBLIGATORIA:** aunque todo esté en verde, detenerse. Mostrar el resumen de pytest
y los diagramas Mermaid de: el ejemplo estrella, el caso de break/continue anidados y el
caso de try/finally. Esperar la revisión antes de seguir con la Fase 6.

---

## Bloque 2 — Análisis, manipulación y CLI

### Fase 6: Análisis

Implementar en `analysis/`:
- `cyclomatic.py`: M = E − N + 2 por función (solo sobre nodos alcanzables) y, como
  verificación cruzada, M = número de decisiones + 1.
- `unreachable.py`: BFS desde ENTRY; reportar los nodos no visitados con línea y texto.
- `missing_return.py`: si la función tiene algún `return <valor>` y existe un camino que
  llega a EXIT sin pasar por un return (ni por un raise), reportar advertencia con la
  línea del último nodo de ese camino.

Generar un reporte por archivo analizado en texto legible y en JSON.

### Fase 7: Manipulación — eliminación de código muerto

Implementar `transform/dead_code.py`: usando `TokenStreamRewriter` de ANTLR, eliminar del
código fuente las sentencias que `unreachable.py` marcó y escribir el resultado en
`<archivo>_limpio.py`. Cuidar la indentación y que un bloque no quede vacío (en ese caso,
dejar `pass`). Verificar que el archivo resultante se vuelva a parsear sin errores.

### Punto de control C — Análisis y manipulación

No agregar funcionalidades.
1. Complejidad: instalar `radon` como dependencia de desarrollo y comparar la complejidad
   ciclomática propia con `radon cc` en todos los ejemplos. Generar una tabla (función,
   propia, radon, diferencia) y explicar cada diferencia (por ejemplo, radon cuenta los
   operadores and/or). Guardarla en `docs/validacion_radon.md` (se usará en la
   presentación).
2. Las dos fórmulas de complejidad (E − N + 2 y decisiones + 1) deben coincidir.
3. Código limpio: para cada ejemplo, el archivo `_limpio.py` debe (a) parsear sin
   errores, (b) tener cero nodos inalcanzables al volver a analizarlo y (c), si el
   ejemplo es ejecutable y determinista, producir la misma salida que el original al
   correr ambos con python.
4. Caminos sin return: un test con casos positivos y negativos (función que siempre
   retorna, función con un if sin else, función que termina con raise).

Reportar según la sección "Pruebas" de CLAUDE.md.

### Fase 8: CLI, ejemplos y README

1. Crear `cli.py` (ejecutable con `python -m cfgpy`) usando argparse:
   `python -m cfgpy archivo.py --formato mermaid|dot --salida carpeta/ [--limpiar]`
   Salida en consola: resumen por función (complejidad, inalcanzables, advertencias).
2. Generar las salidas de todos los ejemplos (y PNG con Graphviz si está instalado).
3. Escribir `README.txt`: requisitos, instalación, cómo generar el parser, cómo
   ejecutar el CLI y qué produce cada salida.

### Punto de control D — De punta a punta

1. Simular una instalación limpia: copiar el proyecto a una carpeta temporal, crear un
   `.venv` nuevo y seguir `README.txt` al pie de la letra. Corregir el README si algún
   paso falla o falta.
2. Correr el CLI sobre todos los ejemplos, con cada formato y con `--limpiar`; que no haya
   errores y que las salidas coincidan con los golden.
3. Probar entradas malas: archivo inexistente, archivo vacío, error de sintaxis, archivo
   sin funciones. Cada una debe dar un mensaje claro, sin traceback.
4. Crear `scripts/empaquetar.py`, que arme el .zip de entrega con la estructura exigida
   en CLAUDE.md, y listar su contenido.

---

## Bloque 3 — Interfaz web

Antes de empezar: verificar que Node.js (18+) y npm estén instalados; si no, detenerse.

### Fase 9: API

1. Crear `export/json.py`, que serialice un CFG (nodos con id, tipo, texto, línea;
   aristas con etiqueta).
2. Crear `src/cfgpy/api.py` con FastAPI (agregar `fastapi` y `uvicorn` a
   requirements.txt): `POST /analyze` recibe `{"codigo": str}` y devuelve, por función:
   CFG, complejidad ciclomática, nodos inalcanzables, advertencias de caminos sin return,
   y además el código limpio completo. Si hay error de sintaxis, devolver la línea y el
   mensaje del parser.
3. Agregar el comando `python -m cfgpy serve`, que levanta la API y sirve
   `frontend/dist` como estáticos.

### Fase 10: Esqueleto visual

Crear `frontend/` con Vite + React + TypeScript + Tailwind, siguiendo la "Dirección
visual" de CLAUDE.md:
- Barra superior con logo y botón "Analizar".
- Izquierda: editor Monaco (tema oscuro) con un selector de ejemplos precargados (incluido
  el ejemplo estrella).
- Derecha: área del grafo.
- Abajo: tarjetas de métricas.
- Fondo con blobs de degradado animados y paneles glass.

En esta fase todavía sin grafo: solo la estructura y el llamado a la API.

### Fase 11: Grafo interactivo

Implementar la vista del CFG con `@xyflow/react` y layout automático con `elkjs` (de
arriba a abajo):
- Nodos personalizados por tipo con los colores de CLAUDE.md.
- Aristas con etiqueta (True/False/break/except…).
- Si hay varias funciones, pestañas para cambiar entre ellas.
- Al analizar, los nodos entran en cascada con Framer Motion.
- Minimapa y controles de zoom con estilo glass.

### Fase 12: Interacciones que cuentan el análisis

1. Clic en un nodo → resalta su línea en Monaco y hace scroll hasta ella; clic en una
   línea → resalta su nodo.
2. Nodos inalcanzables con borde rojo punteado pulsante, y su línea subrayada en rojo en
   el editor.
3. Botón "Simular camino": un punto luminoso recorre un camino de ENTRY a EXIT; en cada
   condición elige una rama al azar. Las aristas recorridas quedan iluminadas.
4. Tarjetas de métricas: medidor circular animado de complejidad ciclomática (verde ≤ 5,
   ámbar ≤ 10, rojo > 10) y contadores animados.
5. Pestaña "Código limpio" con el DiffEditor de Monaco (original vs. limpio).

### Fase 13: Pulido para la demo

- Estados de carga (skeleton con shimmer).
- Mensaje elegante para errores de sintaxis, señalando la línea en el editor.
- Botón para exportar el grafo como PNG/SVG y como Mermaid.
- Nada debe depender de internet (fuentes y librerías locales).
- El ejemplo estrella se carga por defecto al abrir la app.

### Punto de control E — Interfaz y demo

1. Tests de la API con `TestClient` de FastAPI: código válido, error de sintaxis, código
   vacío y el ejemplo estrella. Validar la forma del JSON.
2. Frontend: `npm run build` y `npx tsc --noEmit` sin errores ni warnings.
3. Un test con Playwright que abra la app servida por `python -m cfgpy serve`, cargue el
   ejemplo estrella, pulse Analizar y verifique que aparecen nodos, al menos uno
   inalcanzable y las métricas. Debe guardar una captura en `docs/capturas/`.
4. Correr otra vez la suite completa de Python para confirmar que nada se rompió.
5. Actualizar `README.txt` con las instrucciones de la interfaz y volver a generar el
   .zip con `scripts/empaquetar.py`.

Registrar el cierre en PROGRESO.md con un resumen final: qué quedó, qué simplificaciones
se hicieron y qué quedaría como trabajo futuro (útil para la diapositiva de
conclusiones).
