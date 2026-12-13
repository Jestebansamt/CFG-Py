// Aspecto de cada tipo de nodo. Lo comparten el grafo, el minimapa y la exportación a SVG.

import type { Nodo, TipoNodo } from "./api.ts";

export const ROJO = "#f87171";
const NEUTRO = "#94a3b8";
const GRIS = "#64748b";

const COLORES: Partial<Record<TipoNodo, string>> = {
  ENTRY: "#22d3ee",
  EXIT: "#22d3ee",
  CONDITION: "#fbbf24",
  LOOP: "#a78bfa",
  RETURN: "#34d399",
  TRY: "#f472b6",
  EXCEPT: "#f472b6",
  FINALLY: "#f472b6",
  UNION: "#f472b6",
  RAISE: "#f472b6",
};

export function colorDe(nodo: Nodo): string {
  return nodo.alcanzable ? (COLORES[nodo.tipo] ?? NEUTRO) : GRIS;
}

export type Forma = "rombo" | "pildora" | "caja";

export function formaDe(tipo: TipoNodo): Forma {
  if (tipo === "CONDITION" || tipo === "LOOP") return "rombo";
  if (tipo === "ENTRY" || tipo === "EXIT") return "pildora";
  return "caja";
}
