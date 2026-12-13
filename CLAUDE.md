# Proyecto: CFG-Py
Proyecto final de Lenguajes de Programación (UNAL). Herramienta en Python que:
1. Parsea código Python 3 con la gramática ANTLR v4 de grammars-v4 (python/python3).
2. Recorre el árbol con un Visitor (Python3ParserVisitor) y construye un CFG por función
   (representación intermedia propia, independiente de ANTLR).
3. Analiza el CFG: complejidad ciclomática (E - N + 2), código inalcanzable
   (nodos no alcanzables desde ENTRY por BFS), y caminos sin return.
4. Manipula el código: elimina sentencias inalcanzables con TokenStreamRewriter.
5. Exporta el CFG a Mermaid y Graphviz DOT.

Reglas:
- El modelo del CFG (src/cfgpy/cfg/model.py) NO importa nada de ANTLR.
- Cada función tiene nodos ENTRY y EXIT únicos. return/raise conectan a EXIT.
- El builder mantiene una pila de contextos de bucle (destino de break y de continue)
  y una pila de contextos try (manejadores except / finally).
- Las sentencias después de return/break/continue/raise SÍ se crean como nodos, pero sin
  aristas de entrada: así el análisis de alcanzabilidad las detecta.
- Cada nodo guarda la línea de origen y el texto de la sentencia.
- Código claro y comentado en español; esto se sustenta ante un profesor.
- Tests con pytest. No editar src/cfgpy/generated/.


## Forma de trabajo
- Se trabaja por fases. Haz SOLO la fase que se pide en el mensaje; al terminar,
  muestra cómo probarla y detente.
- Antes de instalar algo, revisa lo que ya hay en el entorno.
- Si algo no funciona como se esperaba, explica la causa antes de cambiar de enfoque.
- El plan completo está en PLAN.md y el avance en PROGRESO.md.

## Pruebas
- Framework: pytest (+ pytest-cov). Los tests van en tests/, un archivo por módulo
  (test_model.py, test_builder_if.py, test_builder_loops.py, etc.).
- Cada fase termina con sus tests nuevos Y con la suite completa en verde:
  python -m pytest -q
- Prohibido borrar, saltar (skip) o debilitar un test para que pase. Si un test falla,
  se corrige el código; si el test estaba mal, explica por qué antes de cambiarlo.
- Tests "golden": cada examples/X.py tiene su salida esperada (examples/salidas/X.mmd,
  X.dot, X_reporte.json). Un test compara la salida actual con la guardada. Solo se
  actualizan con un comando explícito (python scripts/actualizar_golden.py) y
  mostrando el diff.
- Al reportar un punto de control: muestra el resumen de pytest, la cobertura y la
  lista de lo que se verificó.

  ## Dirección visual (interfaz web, fases 10-13)
- Fondo oscuro (#0b0b14) con 2-3 blobs de degradado violeta/cian muy difuminados que
  se mueven lento.
- Paneles glassmorphism: bg-white/5, backdrop-blur-xl, borde white/10, rounded-2xl,
  sombra suave.
- Acentos en degradado violeta→cian. Brillo (glow) solo en elementos activos.
- Nodos del CFG por tipo: condición ámbar (rombo), bucle violeta, return verde,
  excepción rosa, ENTRY/EXIT cian (píldora), inalcanzable gris con borde rojo punteado
  pulsante.
- Tipografía: Inter para la interfaz, JetBrains Mono para el código (fuentes locales).
- Animaciones cortas (200-400 ms) con easing suave; nada que distraiga del grafo.
- Toda animación debe representar algo del análisis.