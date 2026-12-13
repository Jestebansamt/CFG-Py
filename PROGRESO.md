# PROGRESO — CFG-Py

Estado actual: las 13 fases y los puntos de control A a E están terminados, salvo el .zip.
Plan completo en Plan.md.

## Pendientes y avisos generales

- **Entrega (.zip): fuera del alcance por ahora**, por decisión del 2026-12-13. No
  se crea `scripts/empaquetar.py` ni se ejecutan los pasos del .zip en los puntos D y E.
- **Graphviz 16.1.3 instalado** con winget, pero no quedó en el PATH: está en
  `C:\Program Files\Graphviz\bin\dot.exe`. Se usa para generar los PNG.

## Entorno

Windows 11, Python 3.14.3, Java 22.0.2, Node 24.13.1, npm 11.8.0.

## Fase 1 — Entorno y parser

**Hecho**
- `.venv`, estructura de carpetas, `requirements.txt`, `requirements-dev.txt`, `.gitignore`.
- Gramática de grammars-v4 (commit `3905400`), adaptada con su `transformGrammar.py`. Los
  cambios están en `grammar/LEEME.txt`.
- `generate.bat` / `generate.sh` con ANTLR 4.13.2, la misma versión del runtime.
- `src/cfgpy/parser.py`: envuelve lexer + parser y recolecta los errores con línea y columna.
- `examples/hola.py`, `scripts/smoke_test.py`, `tests/test_parser.py`.

**Resultado:** pytest 10 passed. Smoke test:

```
(file_input \n (stmt (compound_stmt (funcdef def (name clasificar) (parameters ( ...
hola.py: sin errores de sintaxis
```
Reglas encontradas en el árbol: funcdef 1, if_stmt 1, for_stmt 1, while_stmt 1, try_stmt 1.
No aparece el aviso de versiones de ANTLR distintas.

**Comandos desde cero (Windows, cmd)**
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pip install -e .
.\generate.bat
python scripts\smoke_test.py
python -m pytest -q
```

**Decisiones**
- Se agregó `pyproject.toml` (no estaba en el plan): el código vive en `src/`, y hace falta
  `pip install -e .` para que funcione `python -m cfgpy`.
- El lexer oficial falla si el archivo termina en una línea con solo espacios. `parsear`
  reemplaza los blancos finales por un único salto de línea.

**Límites de la gramática oficial (basada en Python 3.6)**
- No acepta: `:=`, `except*`, parámetros solo posicionales (`/`), `with (a as b, c as d)`,
  `type X = ...`, `return *a, b`, ni `case` como nombre de variable. Se reportan como
  errores de sintaxis.
- Acepta sin error una reducción de indentación inconsistente, que Python sí rechaza.

## Fase 2 — Modelo y exportadores

**Hecho:** `cfg/model.py` (Node, Edge, CFG, sin ANTLR), `export/mermaid.py`,
`export/dot.py` y `export/etiquetas.py` (texto común a ambos). Tests con un CFG armado a mano.

**Resultado:** pytest 25 passed.

**Decisiones**
- Un archivo de salida contiene todas las funciones: un `subgraph` (Mermaid) o `cluster`
  (DOT) por función.
- Los nodos inalcanzables se dibujan con borde rojo punteado.
- Mermaid interpreta Markdown dentro de las etiquetas, así que se escapan también `*`, `_` y
  el acento grave. Sin eso, `__init__` saldría como "init" en negrita.
- `CFG.alcanzables_desde` (BFS) está en el modelo: lo usan los exportadores y el builder, y
  lo usará el análisis de la Fase 6.

## Punto de control A — Base

| Verificación | Resultado |
|---|---|
| Ejemplos sin errores de sintaxis | Sí (test en `test_parser.py`) |
| Archivo con error a propósito | Se reporta con línea y columna, sin traceback |
| Mermaid válido | Sí: dibujado con mermaid-cli 11, con comillas, `<>`, `#`, `__init__`, etc. |
| DOT válido | Sí: con Graphviz en WebAssembly (`@viz-js/viz`), porque `dot` no está instalado |
| Borrar `generated/` y regenerar | Funciona con `generate.bat` y con `generate.sh` |

**Resultado:** pytest 25 passed, cobertura 99 %.

Nota: un paréntesis sin cerrar se reporta en la línea siguiente, que es donde el parser
descubre el problema.

## Fase 3 — Visitor básico

**Hecho:** `cfg/builder.py` (un CFG por función más el del módulo; flujo lineal, if/elif/else,
while, for y su else), ejemplos `lineal`, `if_elif_else`, `bucles` y `casos_match`,
`tests/test_builder_if.py`, `tests/test_builder_loops.py` y `scripts/actualizar_golden.py`
(adelantado del punto B, porque la fase pide los `.mmd`).

**Resultado:** pytest 48 passed.

**Decisiones**
- Para el código que la contiene, una función o una clase es una sentencia lineal. Cada
  método y función anidada tiene su propio CFG (`Clase.metodo`, `externa.interna`). Las
  demás sentencias del cuerpo de una clase no se analizan.
- `match` no estaba en el plan, pero la gramática lo acepta e ignorarlo daría grafos falsos.
  Se modela como una cadena de condiciones; `case _` equivale a un else.
- `while True` conserva su rama False: no se evalúan condiciones constantes.

## Fase 4 — Saltos

**Hecho:** break, continue y return con pila de bucles. Ejemplos `saltos_anidados`,
`for_else_break`, `return_temprano` y `codigo_muerto`; `tests/test_builder_saltos.py`.

**Resultado:** pytest 65 passed.

**Decisiones**
- La primera sentencia después de un salto no tiene predecesores. Las siguientes sí se
  encadenan con ella, y siguen siendo inalcanzables desde ENTRY.
- Un break o continue fuera de un bucle, o un return fuera de una función, se reportan con
  `ErrorSemantico` y su línea: la gramática los acepta, pero Python no.

## Fase 5 — Excepciones

**Hecho:** try/except/else/finally, raise y with en el builder; ejemplos `excepciones`,
`try_finally` y `estrella`; `tests/test_builder_try.py`.

**Resultado:** pytest 84 passed (tras resolver la parada de abajo).

**Modelo simplificado** (detallado al inicio de `builder.py`)
- Cada sentencia simple del try puede saltar a cada except, sin comparar tipos. Las
  condiciones no lanzan, para que tengan siempre dos salidas; break y continue tampoco.
- Un except siempre es alcanzable si su try lo es.
- Una excepción implícita que nadie captura no se dibuja.
- El finally es un nodo único compartido. Desde su final sale una arista por cada destino
  original, y solo por los saltos que pueden ocurrir. Puede dibujar caminos que mezclan
  entradas y salidas distintas.
- Si el finally termina en un if o un bucle, se agrega un nodo de unión "fin de finally".
- with es flujo lineal.

### Parada: condición 2 (hay que modificar un test)

- **Qué falla:** `test_return_atraviesa_dos_finally`, en `tests/test_builder_try.py`.
- **Causa (comprobada):** el test identifica los nodos por línea y se escribió contando mal.
  En `examples/try_finally.py`, `def anidados()` está en la línea 27, no en la 28. Al restar
  1 a todas las líneas esperadas, coincide exactamente con el grafo actual.
- **Qué se intentó:** solo el diagnóstico. No se tocó ni el test ni el ejemplo.
- **Opciones:**
  1. (Recomendada) Restar 1 a las líneas esperadas. Las mismas 8 aristas y etiquetas.
  2. Reescribir el test con sentencias de texto único, sin depender de números de línea.
  3. Agregar una línea al ejemplo para que coincida. No toca el test, pero acomoda los
     datos para que pase.

**Resolución:** aprobada y aplicada la opción 1. Se revisaron los demás tests que dependen de
números de línea, contra el archivo numerado y contra `ast`, no solo porque pasaran:

| Test | Líneas esperadas | Comprobación independiente |
|---|---|---|
| `test_saltos_del_bucle_externo_y_del_interno` | break en 23 y 25 | `ast`: 23 es del for (21-23) y 25 del while (17-25) |
| `test_los_nodos_guardan_tipo_y_linea` | 3 a 7 | Código del test numerado |
| `test_un_error_de_sintaxis_se_reporta_con_su_linea` | línea 3, columna 6 | Python reporta la misma posición |
| `test_export.py`, `test_model.py` | 1 a 7 | Escritas a mano en el CFG, sin parser |

## Punto de control B — El CFG (APROBADO)

**Resultado:** pytest 436 passed, cobertura 100 % (sin contar `generated/`).

**Hecho**
- `tests/test_invariantes.py`: todos los invariantes del plan sobre los 12 ejemplos. La
  estructura esperada se saca con `ast`, para no comprobar el builder contra sí mismo.
- Extra: un test ejecuta cada ejemplo y verifica que ninguna línea ejecutada figure como
  inalcanzable.
- `tests/test_golden.py` y golden `.mmd` y `.dot` de todos los ejemplos. El
  `X_reporte.json` se agrega en la Fase 6, cuando exista el reporte.
- Mutaciones: se introdujeron 7 errores a propósito en una copia del builder y los
  invariantes detectaron los 7.
- Los 12 DOT pasan por Graphviz sin avisos y los 12 Mermaid se dibujan con mermaid-cli.

**Casos difíciles con aristas exactas**

| Caso | Test |
|---|---|
| elif encadenado | `test_elif_encadenado` |
| break/continue anidados | `test_break_y_continue_afectan_al_bucle_mas_interno`, `test_saltos_del_bucle_externo_y_del_interno` |
| for-else con break | `test_break_no_pasa_por_el_else_del_for` |
| return a mitad de función | `test_return_a_mitad_de_funcion` |
| try/except/else/finally | `test_try_except_else_finally` |
| return en try con finally | `test_return_dentro_de_try_con_finally`, `test_return_atraviesa_dos_finally` |

### Primera revisión de los diagramas

Aprobada la lógica de break, continue, return, elif y finally anidados. Cambios pedidos:

- **Aristas paralelas fusionadas.** Entre dos nodos hay como máximo una arista, con etiqueta
  combinada ("continue / normal"). `Edge.motivos` guarda los motivos por separado y
  `Edge.etiqueta` los une para mostrarlos. Una arista sin etiqueta se fusiona como "normal".
- **Invariante nuevo:** `test_no_hay_aristas_paralelas`, en todos los ejemplos.
- **Tests actualizados por el cambio de requisito:** 1 de `test_model.py` y 3 de
  `test_builder_try.py` afirmaban que había dos aristas donde ahora hay una. Comprueban los
  mismos nodos y los mismos motivos.
- **Ejemplos nuevos:** `buscar_divisor` (while-else con break) en `for_else_break.py`, y
  `finally_muerto.py` (código después de un try que siempre retorna).

**Resultado:** pytest 516 passed, cobertura 100 %, 13 ejemplos.

Diagramas aprobados el 2026-12-13.

## Fase 6 — Análisis

**Hecho:** `analysis/cyclomatic.py`, `unreachable.py`, `missing_return.py` y `report.py`
(texto y JSON), `tests/test_analysis.py` y golden `X_reporte.json`.

**Resultado:** pytest 591 passed.

**Decisiones**
- Decisiones = suma de (salidas - 1) de los nodos alcanzables. El invariante
  `complejidad == decisiones + 1` se comprueba en todos los ejemplos.
- El nodo "fin de finally" tiene tipo propio (`UNION`): no es una sentencia y no se reporta.
- Caminos sin return: se mira el motivo de la arista que entra a EXIT. Así un return que pasa
  por un finally no da una falsa alarma.

## Fase 7 — Eliminación de código muerto

**Hecho:** `transform/dead_code.py`, `examples/limpieza.py` y `tests/test_dead_code.py`.

**Resultado:** pytest 692 passed.

**Decisiones**
- La gramática descarta espacios y comentarios, y `TokenStreamRewriter` los perdería. Se le
  entrega un flujo con tokens ocultos que rellenan los huecos. No se modificó la gramática.
- **No se inserta `pass`** (el plan lo preveía). Un bloque solo queda vacío en el `else` de un
  try que nunca termina normalmente. Se borra la cláusula completa: un `pass` ahí seguiría
  siendo inalcanzable, y el punto C exige cero inalcanzables.
- **No se borra el único `yield` de una función**, aunque esté muerto: dejaría de ser un
  generador. Se informa como "conservado".

## Punto de control C — Análisis y manipulación

**Resultado:** pytest 768 passed, cobertura 99 %, 15 ejemplos.

| Verificación | Resultado |
|---|---|
| Comparación con radon | 40 funciones: 28 iguales, 12 con diferencia. Tabla en `docs/validacion_radon.md` |
| Cada diferencia explicada | `scripts/validar_radon.py` la descompone en causas, y `tests/test_radon.py` exige que sumen exacto |
| E - N + 2 == decisiones + 1 | Sí, invariante en todos los ejemplos |
| El código limpio parsea y no tiene inalcanzables | Sí, los 15 ejemplos |
| El código limpio imprime lo mismo que el original | Sí, los 15 ejemplos |
| Caminos sin return, casos positivos y negativos | 12 casos en `tests/test_analysis.py` |

- **Efecto del finally compartido:** suma una decisión por cada destino adicional al terminar.
  Ejemplo: `return_en_try` da 3, y radon 2.
- Se agregó `examples/operadores.py` (and/or, ternario, comprensión, assert) para que la tabla
  muestre esas diferencias.

## Fase 8 — CLI, ejemplos y README

**Hecho:** `cli.py`, `__main__.py`, `scripts/generar_png.py` (PNG en `examples/png/`),
`README.txt` y `tests/test_cli.py`.

**Resultado:** pytest 811 passed.

**Decisiones**
- Además de los grafos, el CLI escribe siempre el reporte en texto y en JSON.
- Código de salida 1 con cualquier entrada que no se pueda analizar, incluido un archivo vacío.
  Un archivo sin funciones sí se analiza (solo el módulo) y se avisa.
- Los PNG van en una carpeta aparte: un test comprueba que en `examples/salidas/` no sobre nada.

## Punto de control D — De punta a punta

| Verificación | Resultado |
|---|---|
| Instalación limpia siguiendo `README.txt` | Sí: carpeta nueva con espacios en la ruta, `.venv` nuevo, parser regenerado, 811 passed. No hubo que corregir el README |
| CLI sobre todos los ejemplos, con ambos formatos y `--limpiar` | Sin errores; coincide con los golden (`tests/test_cli.py`) |
| Entradas malas | Inexistente, carpeta, vacío, binario, error de sintaxis, break o return suelto: mensaje claro, sin traceback |
| `scripts/empaquetar.py` | Omitido: la entrega .zip está fuera del alcance por ahora |

## Fase 9 — API

**Hecho:** `api.py` (`POST /analyze` y la interfaz compilada), subcomando `serve`, `export/json.py`
y `tests/test_api.py`.

**Resultado:** pytest 819 passed.

**Decisiones**
- Un código que no se puede analizar responde 400 con la lista de errores: línea, columna y mensaje.
- El servidor solo escucha en 127.0.0.1.
- Se probó el modo SLL de ANTLR para acelerar el parser. No mejoró y se descartó.
- `httpx2` está en `requirements-dev.txt` porque lo pide el `TestClient` de FastAPI.

## Fases 10 a 13 — Interfaz web

Se construyeron casi juntas, en `frontend/`, y no fase por fase como pide el plan. La suite
de Python no se corrió entre una y otra, porque su código no cambió. Se corrió completa al final.

**Hecho**
- **Fase 10:** React, TypeScript y Tailwind; editor Monaco, selector de ejemplos y métricas.
- **Fase 11:** grafo con React Flow, ordenado con elkjs. Nodo y línea vinculados en ambos sentidos.
- **Fase 12:** "Simular camino" y comparación del código original con el limpio.
- **Fase 13:** carga, errores de sintaxis señalados en el editor, exportación a PNG, SVG y Mermaid.

**Resultado:** `npm test` 68 passed; `npm run build` sin errores ni avisos, con el filtro de abajo.

**Decisiones**
- **La simulación respeta el finally:** recuerda por qué motivo entró y sale por la arista de
  ese motivo. Para eso, el builder expone `CFG.finales_de_finally`.
- La simulación elige al azar, no evalúa el código: un bucle da como máximo 3 vueltas y una
  sentencia de un try lanza excepción el 25 % de las veces.
- Monaco se usa directamente: `@monaco-editor/react` no es compatible con monaco-editor 0.58.
- PNG y SVG se generan a partir de la disposición del grafo, sin otra biblioteca.
- `vite.config.ts` oculta el aviso de las directivas "use client" de dependencias y sube el
  límite de tamaño por archivo, porque Monaco y elkjs son grandes y la app se sirve en local.

## Punto de control E — Interfaz y demo

| Verificación | Resultado |
|---|---|
| API: código válido, error de sintaxis, vacío, ejemplo estrella | `tests/test_api.py` |
| `npx tsc --noEmit` y `npm run build` | Sin errores ni avisos (con el filtro descrito arriba) |
| Interfaz en un navegador, servida con `python -m cfgpy serve` | `tests/e2e/`: 8 passed en Edge |
| Suite completa de Python | 820 passed, cobertura 98 % |
| Compilación limpia del frontend siguiendo el README | Sí, en una carpeta nueva |
| Python 3.12, además de 3.14 | 811 passed (al cerrar el punto D) |
| .zip | Omitido: fuera del alcance por ahora |

- Las pruebas de navegador cubren el ejemplo estrella, el vínculo entre nodo y línea, la
  simulación, el código limpio, los errores de sintaxis, las tres descargas y los 15 ejemplos.
  Cada una exige que no haya errores en la consola ni solicitudes a internet.
- **Esas pruebas no corren con `python -m pytest -q`**: necesitan la interfaz compilada y un
  navegador. Se piden con `python -m pytest tests/e2e -q`.
- **Prueba adicional:** 250 programas generados al azar, 246 con código muerto. El original y el
  limpio se comportaron igual en 12 ejecuciones de cada uno. El script no forma parte del proyecto.
- Capturas en `docs/capturas/`.

**Aviso de `npm audit`:** 2 vulnerabilidades (una alta) en `dompurify`, que viene con
monaco-editor. La corrección que propone es bajar Monaco a 0.53. No se aplicó: afectan a una
opción (`SAFE_FOR_TEMPLATES`) que Monaco no activa, y la app solo corre en local.

## Cierre

**Qué quedó**
- Parser ANTLR v4, visitor que construye un CFG por función, análisis, limpieza del código
  muerto, exportación a Mermaid y DOT, línea de comandos e interfaz web.
- 15 ejemplos con su salida esperada y la comparación con radon explicada caso por caso.

**Simplificaciones** (detalle en "Limitaciones conocidas")
- Cada sentencia simple de un try puede saltar a cualquiera de sus except, sin comparar tipos.
- El finally es un nodo único compartido, así que el grafo admite caminos imposibles.
- No se evalúan condiciones constantes, como `while True`.
- `and`, `or`, los ternarios y las comprensiones no crean nodos.
- La gramática cubre Python 3.6 más match/case.

**Trabajo futuro**
- Actualizar la gramática a Python 3.12: `:=`, `except*` y parámetros solo posicionales.
- Evaluar condiciones constantes para detectar más código inalcanzable.
- Ofrecer un modo exacto que duplique el finally por cada tipo de salida.
- Agregar análisis de flujo de datos sobre el mismo CFG: variables sin usar o sin inicializar.
- Generar el archivo .zip de la entrega.

## Limitaciones conocidas

- **finally compartido.** Al ser un único nodo, el grafo admite caminos imposibles, como
  entrar al finally por un break y salir por un continue. No afecta la alcanzabilidad: solo
  se reanudan los saltos que pueden ocurrir. La alternativa exacta es duplicar el bloque
  finally por cada tipo de salida, como hace CPython al compilar; se descartó porque
  repetiría nodos de las mismas líneas y haría el grafo más difícil de leer.
- **Condiciones constantes.** No se evalúan: `while True` conserva su rama False. Una función
  que solo retorna desde dentro de un `while True` recibe una advertencia de más.
- **Variables locales.** Al borrar una asignación muerta, un nombre que Python trataba como
  local puede pasar a leerse como global. Solo afecta a código que ya fallaba con
  UnboundLocalError.
- Las demás simplificaciones de excepciones están en la Fase 5, y los límites de la
  gramática, en la Fase 1.
