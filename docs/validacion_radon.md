# Validación de la complejidad ciclomática contra radon

Generado con `python scripts/validar_radon.py`. No editar a mano.

CFG-Py calcula M = E - N + 2 sobre el grafo alcanzable, que equivale a 1 más la suma de
(salidas - 1) de cada nodo. Radon no construye un grafo: recorre el árbol sintáctico y suma
puntos por cada estructura. Coinciden en if, elif, case, while y for.

## Por qué difieren

| Causa | Efecto | Explicación |
|---|---|---|
| excepciones | + o - | Radon suma 1 por cada `except`. En el CFG, cada sentencia del `try` puede saltar a cada `except`, y cada uno de esos saltos es una decisión. Un `raise` capturado es un salto directo y no decide nada. |
| finally compartido | + | El CFG tiene un solo nodo `finally` que recibe todas las salidas del `try`. Al terminar se abre hacia cada destino original (seguir, return, break...), y esas ramas cuentan como decisiones. Radon no cuenta el `finally`. |
| else de try, else de bucle | - | Radon suma 1 por el `else`. En el CFG el `else` cuelga de una rama que ya existía y no agrega decisiones. |
| and/or | - | Radon suma 1 por cada operador. En el CFG la condición completa es un solo nodo. |
| expresión condicional, comprensión, assert | - | Radon las cuenta. En el CFG quedan dentro de una sentencia simple. |
| código muerto | - | Radon cuenta condiciones que nunca se ejecutan. CFG-Py solo mide lo alcanzable. |

La columna "Causas" descompone cada diferencia, y la suma siempre es exacta (lo comprueban el
script y `tests/test_radon.py`).

## Resultados

40 funciones: 28 iguales y 12 con diferencia.

| Archivo | Función | CFG-Py | radon | Diferencia | Causas |
|---|---|---:|---:|---:|---|
| bucles.py | `cuenta_regresiva` | 2 | 2 | 0 |  |
| bucles.py | `recorrer` | 3 | 3 | 0 |  |
| bucles.py | `con_else` | 2 | 3 | -1 | else de bucle -1 |
| bucles.py | `tabla` | 3 | 3 | 0 |  |
| casos_match.py | `describir` | 3 | 3 | 0 |  |
| codigo_muerto.py | `tras_return` | 1 | 1 | 0 |  |
| codigo_muerto.py | `tras_break` | 2 | 2 | 0 |  |
| codigo_muerto.py | `tras_continue` | 2 | 3 | -1 | código muerto -1 |
| codigo_muerto.py | `ambas_ramas` | 2 | 2 | 0 |  |
| estrella.py | `procesar_lotes` | 5 | 5 | 0 |  |
| estrella.py | `dividir_seguro` | 6 | 3 | +3 | excepciones +2, finally compartido +1 |
| estrella.py | `buscar` | 3 | 3 | 0 |  |
| estrella.py | `clasificar` | 3 | 3 | 0 |  |
| excepciones.py | `completo` | 5 | 4 | +1 | excepciones +2, else de try -1 |
| excepciones.py | `raise_capturado` | 3 | 3 | 0 |  |
| excepciones.py | `raise_sin_capturar` | 2 | 2 | 0 |  |
| excepciones.py | `leer` | 1 | 1 | 0 |  |
| finally_muerto.py | `f` | 1 | 1 | 0 |  |
| for_else_break.py | `es_primo` | 3 | 4 | -1 | else de bucle -1 |
| for_else_break.py | `buscar_divisor` | 3 | 4 | -1 | else de bucle -1 |
| hola.py | `clasificar` | 6 | 6 | 0 |  |
| if_elif_else.py | `solo_if` | 2 | 2 | 0 |  |
| if_elif_else.py | `if_else` | 2 | 2 | 0 |  |
| if_elif_else.py | `cadena` | 4 | 4 | 0 |  |
| if_elif_else.py | `sin_else` | 3 | 3 | 0 |  |
| limpieza.py | `con_comentarios` | 1 | 2 | -1 | código muerto -1 |
| limpieza.py | `else_inutil` | 2 | 3 | -1 | else de try -1 |
| limpieza.py | `hasta_negativo` | 3 | 3 | 0 |  |
| lineal.py | `area` | 1 | 1 | 0 |  |
| lineal.py | `Cuenta.depositar` | 1 | 1 | 0 |  |
| lineal.py | `externa` | 1 | 1 | 0 |  |
| lineal.py | `externa.interna` | 1 | 1 | 0 |  |
| operadores.py | `rango_valido` | 2 | 4 | -2 | and/or -2 |
| operadores.py | `resumen` | 1 | 5 | -4 | expresión condicional -1, comprensión -2, assert -1 |
| return_temprano.py | `dividir` | 2 | 2 | 0 |  |
| saltos_anidados.py | `buscar` | 5 | 5 | 0 |  |
| saltos_anidados.py | `externo_e_interno` | 6 | 6 | 0 |  |
| try_finally.py | `return_en_try` | 3 | 2 | +1 | finally compartido +1 |
| try_finally.py | `saltos_en_bucle` | 5 | 4 | +1 | finally compartido +1 |
| try_finally.py | `anidados` | 1 | 1 | 0 |  |
