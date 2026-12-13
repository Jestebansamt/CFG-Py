"""Modelo del grafo de flujo de control (CFG).

Es la representación intermedia del proyecto. No importa nada de ANTLR: el builder
la llena a partir del árbol sintáctico y, desde ahí, los análisis y los exportadores
trabajan solo con estas clases.
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum


class TipoNodo(Enum):
    """Clase de sentencia que representa un nodo."""

    ENTRY = "ENTRY"
    EXIT = "EXIT"
    STATEMENT = "STATEMENT"
    CONDITION = "CONDITION"  # if, elif, case
    LOOP = "LOOP"  # cabecera de while o for
    RETURN = "RETURN"
    BREAK = "BREAK"
    CONTINUE = "CONTINUE"
    RAISE = "RAISE"
    TRY = "TRY"
    EXCEPT = "EXCEPT"
    FINALLY = "FINALLY"
    UNION = "UNION"  # punto de encuentro al final de un finally; no es una sentencia


# Nodos que deciden entre dos ramas: siempre tienen una salida True y una False.
TIPOS_DECISION = (TipoNodo.CONDITION, TipoNodo.LOOP)
# Nodos que agrega el grafo y que no corresponden a ninguna sentencia del código.
TIPOS_ARTIFICIALES = (TipoNodo.ENTRY, TipoNodo.EXIT, TipoNodo.UNION)


@dataclass(frozen=True)
class Node:
    """Una sentencia (o la cabecera de una sentencia compuesta)."""

    id: int
    tipo: TipoNodo
    texto: str
    linea: int | None = None  # None en EXIT, que no corresponde a ninguna línea


@dataclass(frozen=True)
class Edge:
    """Paso posible del control entre dos nodos.

    Los motivos dicen por qué se toma la arista: "True", "break", "except ValueError"...
    Puede haber varios: al final de un finally, tanto "continue" como "normal" llevan a la
    cabecera del bucle. Vacío significa que es el único paso posible.
    """

    origen: int
    destino: int
    motivos: tuple[str, ...] = ()

    @property
    def etiqueta(self) -> str | None:
        """Texto para mostrar: "continue / normal"."""
        return " / ".join(self.motivos) or None


class CFG:
    """Grafo de flujo de control de una función, con ENTRY y EXIT únicos."""

    def __init__(self, nombre: str, linea: int | None = None):
        self.nombre = nombre
        self.nodos: dict[int, Node] = {}
        self.aristas: list[Edge] = []
        # Último nodo de un finally → nodo finally donde empezó. Solo aparecen los que
        # reanudan saltos. Permite recorrer un camino real: se sale del finally por el
        # mismo motivo con el que se entró.
        self.finales_de_finally: dict[int, int] = {}
        self.entry = self.agregar_nodo(TipoNodo.ENTRY, "ENTRY", linea)
        self.exit = self.agregar_nodo(TipoNodo.EXIT, "EXIT")

    def agregar_nodo(self, tipo: TipoNodo, texto: str, linea: int | None = None) -> Node:
        """Crea un nodo. El id es consecutivo, en el orden de creación."""
        nodo = Node(len(self.nodos), tipo, texto, linea)
        self.nodos[nodo.id] = nodo
        return nodo

    def agregar_arista(self, origen: Node, destino: Node, etiqueta: str | None = None) -> Edge:
        """Conecta dos nodos. Entre un origen y un destino hay como máximo una arista.

        Si ya existía, se le suma el nuevo motivo. Una arista sin etiqueta representa el
        flujo normal, y al combinarse con otro motivo lo dice explícitamente.
        """
        for nodo in (origen, destino):
            if self.nodos.get(nodo.id) != nodo:
                raise ValueError(f"El nodo {nodo} no pertenece al CFG '{self.nombre}'")
        motivos = (etiqueta,) if etiqueta else ()
        for i, previa in enumerate(self.aristas):
            if (previa.origen, previa.destino) == (origen.id, destino.id):
                if previa.motivos != motivos:
                    juntos = (previa.motivos or ("normal",)) + (motivos or ("normal",))
                    motivos = tuple(dict.fromkeys(juntos))  # sin repetir, en orden
                self.aristas[i] = Edge(origen.id, destino.id, motivos)
                return self.aristas[i]
        arista = Edge(origen.id, destino.id, motivos)
        self.aristas.append(arista)
        return arista

    def salientes(self, nodo: Node) -> list[Edge]:
        """Aristas que salen del nodo."""
        return [a for a in self.aristas if a.origen == nodo.id]

    def entrantes(self, nodo: Node) -> list[Edge]:
        """Aristas que llegan al nodo."""
        return [a for a in self.aristas if a.destino == nodo.id]

    def sucesores(self, nodo: Node) -> list[Node]:
        """Nodos a los que se puede pasar desde este, sin repetir."""
        return [self.nodos[i] for i in dict.fromkeys(a.destino for a in self.salientes(nodo))]

    def predecesores(self, nodo: Node) -> list[Node]:
        """Nodos desde los que se puede llegar a este, sin repetir."""
        return [self.nodos[i] for i in dict.fromkeys(a.origen for a in self.entrantes(nodo))]

    def alcanzables_desde(self, inicio: Node) -> set[int]:
        """Ids de los nodos alcanzables desde `inicio` (incluido), con un BFS."""
        vecinos: dict[int, list[int]] = {i: [] for i in self.nodos}
        for arista in self.aristas:
            vecinos[arista.origen].append(arista.destino)

        visitados = {inicio.id}
        cola = deque([inicio.id])
        while cola:
            for destino in vecinos[cola.popleft()]:
                if destino not in visitados:
                    visitados.add(destino)
                    cola.append(destino)
        return visitados
