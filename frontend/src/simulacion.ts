// Genera un camino posible de ENTRY a EXIT, eligiendo al azar en cada decisión.
//
// El finally es un nodo compartido por todas las salidas del try, así que el grafo admite
// caminos imposibles: entrar por un break y salir por un continue. Para no mostrarlos se
// recuerda el motivo con el que se entró a cada finally y, al terminar, se sale por la
// arista que tiene ese mismo motivo.

import type { Arista, Cfg } from "./api.ts";

/** Índices de las aristas recorridas (en cfg.aristas), en orden. */
export type Camino = number[];

// Veces que se puede repetir un bucle antes de obligarlo a terminar.
const VUELTAS_MAXIMAS = 3;
// Una sentencia de un try casi siempre termina bien: se lanza la excepción una de cada cuatro.
const PROBABILIDAD_EXCEPCION = 0.25;

interface FinallyAbierto {
  nodo: number;
  motivo: string;
}

/** ¿La arista reanuda el salto que entró al finally por `motivo`? */
function reanuda(arista: Arista, motivo: string, vaAExcept: boolean): boolean {
  // Una excepción entra como "excepción" y, si la captura un try externo, sale hacia su
  // except con la etiqueta de ese manejador.
  return arista.motivos.includes(motivo) || (motivo === "excepción" && vaAExcept);
}

export function generarCamino(cfg: Cfg, azar: () => number = Math.random): Camino {
  const nodos = new Map(cfg.nodos.map((nodo) => [nodo.id, nodo]));
  const salidas = new Map<number, number[]>(cfg.nodos.map((nodo) => [nodo.id, []]));
  cfg.aristas.forEach((arista, i) => salidas.get(arista.origen)!.push(i));

  const elegir = <T>(opciones: T[]): T => opciones[Math.floor(azar() * opciones.length)];
  const esExcept = (i: number) => nodos.get(cfg.aristas[i].destino)!.tipo === "EXCEPT";

  const camino: Camino = [];
  const vueltas = new Map<number, number>();
  const abiertos: FinallyAbierto[] = [];
  let actual = cfg.entry;

  while (actual !== cfg.exit) {
    const nodo = nodos.get(actual)!;
    let opciones = salidas.get(actual)!;

    if (nodo.tipo === "LOOP") {
      const van = (vueltas.get(actual) ?? 0) + 1;
      vueltas.set(actual, van);
      if (van > VUELTAS_MAXIMAS) {
        opciones = opciones.filter((i) => cfg.aristas[i].motivos.includes("False"));
      }
    } else if (nodo.cierra_finally !== null) {
      const posicion = abiertos.findLastIndex((f) => f.nodo === nodo.cierra_finally);
      const { motivo } = abiertos[posicion];
      abiertos.length = posicion; // se cierra este finally y los que quedaron a medias dentro
      opciones = opciones.filter((i) => reanuda(cfg.aristas[i], motivo, esExcept(i)));
    } else if (opciones.some(esExcept) && !opciones.every(esExcept)) {
      const lanza = azar() < PROBABILIDAD_EXCEPCION;
      opciones = opciones.filter((i) => esExcept(i) === lanza);
    }

    const indice = elegir(opciones);
    const arista = cfg.aristas[indice];
    camino.push(indice);
    if (nodos.get(arista.destino)!.tipo === "FINALLY") {
      // Sin motivos es flujo normal. Con varios, cualquiera de ellos pudo ser la causa.
      abiertos.push({ nodo: arista.destino, motivo: elegir(arista.motivos.length ? arista.motivos : ["normal"]) });
    }
    actual = arista.destino;
  }
  return camino;
}
