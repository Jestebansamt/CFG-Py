// Calcula dónde va cada nodo y por dónde pasa cada arista, con ELK (de arriba a abajo).

import ELK, { type ElkNode } from "elkjs/lib/elk-api";
import urlTrabajador from "elkjs/lib/elk-worker.min.js?url";

import type { Cfg, Nodo } from "./api.ts";
import { formaDe } from "./colores.ts";

export interface Punto { x: number; y: number }
export interface Caja extends Punto { ancho: number; alto: number }
export interface Ruta { puntos: Punto[]; etiqueta: Caja | null }

export interface Disposicion {
  nodos: Map<number, Caja>;
  /** En el mismo orden que cfg.aristas. */
  aristas: Ruta[];
  ancho: number;
  alto: number;
}

// ELK corre en un worker para no congelar la interfaz mientras calcula.
const elk = new ELK({ workerUrl: urlTrabajador });

const ANCHO_LETRA = 7.25; // JetBrains Mono a 12 px
const ANCHO_LETRA_ETIQUETA = 6.1; // a 10 px
const LETRAS_POR_LINEA = 30;
const LINEAS_MAXIMAS = 2;

/** Parte el texto de un nodo en una o dos líneas; si no cabe, lo recorta. */
export function lineasDeTexto(nodo: Nodo): string[] {
  const palabras = nodo.texto.split(/\s+/).join(" ").match(/\S+\s?/g) ?? [""];
  const lineas = [""];
  for (const palabra of palabras) {
    const ultima = lineas[lineas.length - 1];
    if (ultima && (ultima + palabra).trimEnd().length > LETRAS_POR_LINEA) lineas.push(palabra);
    else lineas[lineas.length - 1] = ultima + palabra;
  }
  const visibles = lineas.slice(0, LINEAS_MAXIMAS).map((linea) => linea.trimEnd());
  return visibles.map((linea, i) => {
    const sigue = i === visibles.length - 1 && lineas.length > LINEAS_MAXIMAS;
    return linea.length > LETRAS_POR_LINEA || sigue
      ? linea.slice(0, LETRAS_POR_LINEA - 1) + "…"
      : linea;
  });
}

function medir(nodo: Nodo): { width: number; height: number } {
  const lineas = lineasDeTexto(nodo);
  const texto = Math.max(...lineas.map((l) => l.length)) * ANCHO_LETRA;
  switch (formaDe(nodo.tipo)) {
    case "rombo":
      // En un rombo el texto solo cabe en la franja central.
      return { width: Math.max(texto * 1.45 + 30, 120), height: lineas.length > 1 ? 96 : 68 };
    case "pildora":
      return { width: 96, height: 36 };
    default:
      return { width: Math.max(texto + 32, 90), height: lineas.length > 1 ? 58 : 42 };
  }
}

const OPCIONES = {
  "elk.algorithm": "layered",
  "elk.direction": "DOWN",
  "elk.edgeRouting": "ORTHOGONAL",
  "elk.spacing.nodeNode": "44",
  "elk.spacing.edgeNode": "22",
  "elk.spacing.edgeEdge": "16",
  "elk.layered.spacing.nodeNodeBetweenLayers": "30",
  "elk.layered.spacing.edgeNodeBetweenLayers": "14",
  "elk.layered.nodePlacement.strategy": "NETWORK_SIMPLEX",
  // Los nodos llegan en el orden del código: así las aristas "hacia arriba" son las de los bucles.
  "elk.layered.cycleBreaking.strategy": "MODEL_ORDER",
  "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
  "elk.padding": "[top=12,left=12,bottom=12,right=12]",
};

export async function disponer(cfg: Cfg): Promise<Disposicion> {
  // EXIT se crea de segundo, pero en el código va de último.
  const enOrden = [...cfg.nodos].sort((a, b) => Number(a.id === cfg.exit) - Number(b.id === cfg.exit));
  const grafo: ElkNode = {
    id: "raiz",
    layoutOptions: OPCIONES,
    children: enOrden.map((nodo) => ({
      id: `n${nodo.id}`,
      ...medir(nodo),
      layoutOptions: {
        "elk.layered.layering.layerConstraint":
          nodo.id === cfg.entry ? "FIRST" : nodo.id === cfg.exit ? "LAST" : "NONE",
      },
    })),
    edges: cfg.aristas.map((arista, i) => ({
      id: `a${i}`,
      sources: [`n${arista.origen}`],
      targets: [`n${arista.destino}`],
      labels: arista.etiqueta
        ? [{
            text: arista.etiqueta,
            width: arista.etiqueta.length * ANCHO_LETRA_ETIQUETA + 12,
            height: 18,
            layoutOptions: { "elk.edgeLabels.inline": "true" },
          }]
        : [],
    })),
  };

  const resultado = await elk.layout(grafo);
  const caja = (c: { x?: number; y?: number; width?: number; height?: number }): Caja => ({
    x: c.x ?? 0, y: c.y ?? 0, ancho: c.width ?? 0, alto: c.height ?? 0,
  });
  const rutas = new Map(
    (resultado.edges ?? []).map((arista) => {
      const tramo = arista.sections![0];
      return [arista.id, {
        puntos: [tramo.startPoint, ...(tramo.bendPoints ?? []), tramo.endPoint],
        etiqueta: arista.labels?.[0] ? caja(arista.labels[0]) : null,
      }];
    }),
  );
  const nodos = new Map(resultado.children!.map((n) => [Number(n.id.slice(1)), caja(n)]));
  const rombos = new Set(cfg.nodos.filter((n) => formaDe(n.tipo) === "rombo").map((n) => n.id));
  return {
    nodos,
    aristas: cfg.aristas.map((arista, i) => {
      const { puntos, etiqueta } = rutas.get(`a${i}`)!;
      const ajustados = [...puntos];
      if (rombos.has(arista.origen)) ajustados[0] = ajustarAlRombo(puntos[0], nodos.get(arista.origen)!);
      if (rombos.has(arista.destino)) {
        ajustados[puntos.length - 1] = ajustarAlRombo(puntos[puntos.length - 1], nodos.get(arista.destino)!);
      }
      return { puntos: ajustados, etiqueta };
    }),
    ancho: resultado.width ?? 0,
    alto: resultado.height ?? 0,
  };
}

/** Baja o sube el extremo de una arista hasta el borde del rombo.
 *
 * ELK trata todos los nodos como rectángulos: si la arista no sale por el centro, quedaría en
 * el aire, entre el rectángulo y el rombo.
 */
function ajustarAlRombo(extremo: Punto, caja: Caja): Punto {
  const centroX = caja.x + caja.ancho / 2;
  const centroY = caja.y + caja.alto / 2;
  const media = (caja.alto / 2) * (1 - Math.abs(extremo.x - centroX) / (caja.ancho / 2));
  return { x: extremo.x, y: extremo.y > centroY ? centroY + media : centroY - media };
}

/** Atributo `d` de un camino que pasa por los puntos, con las esquinas redondeadas. */
export function trazo(puntos: Punto[], radio = 10): string {
  const [inicio, ...resto] = puntos;
  let d = `M ${inicio.x} ${inicio.y}`;
  for (let i = 0; i < resto.length - 1; i++) {
    const previo = puntos[i], esquina = resto[i], siguiente = resto[i + 1];
    const antes = Math.hypot(esquina.x - previo.x, esquina.y - previo.y);
    const despues = Math.hypot(siguiente.x - esquina.x, siguiente.y - esquina.y);
    const r = Math.min(radio, antes / 2, despues / 2);
    if (r < 0.5) continue;
    const a = { x: esquina.x + ((previo.x - esquina.x) * r) / antes, y: esquina.y + ((previo.y - esquina.y) * r) / antes };
    const b = { x: esquina.x + ((siguiente.x - esquina.x) * r) / despues, y: esquina.y + ((siguiente.y - esquina.y) * r) / despues };
    d += ` L ${a.x} ${a.y} Q ${esquina.x} ${esquina.y} ${b.x} ${b.y}`;
  }
  const fin = puntos[puntos.length - 1];
  return `${d} L ${fin.x} ${fin.y}`;
}
