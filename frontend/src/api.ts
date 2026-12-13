// Cliente de la API y tipos de su respuesta (ver src/cfgpy/api.py).

export type TipoNodo =
  | "ENTRY" | "EXIT" | "STATEMENT" | "CONDITION" | "LOOP" | "RETURN" | "BREAK"
  | "CONTINUE" | "RAISE" | "TRY" | "EXCEPT" | "FINALLY" | "UNION";

export interface Nodo {
  id: number;
  tipo: TipoNodo;
  texto: string;
  linea: number | null;
  alcanzable: boolean;
  /** Si aquí termina un finally que reanuda saltos, el id de ese finally. */
  cierra_finally: number | null;
}

export interface Arista {
  origen: number;
  destino: number;
  etiqueta: string | null;
  motivos: string[];
}

export interface Cfg {
  entry: number;
  exit: number;
  nodos: Nodo[];
  aristas: Arista[];
}

export interface Ubicacion {
  linea: number;
  texto: string;
}

export interface Funcion {
  nombre: string;
  linea: number | null;
  complejidad: number;
  decisiones: number;
  inalcanzables: Ubicacion[];
  caminos_sin_return: Ubicacion[];
  cfg: Cfg;
  mermaid: string;
}

export interface Analisis {
  funciones: Funcion[];
  codigo_limpio: string;
  sentencias_eliminadas: number;
  sentencias_conservadas: number;
}

export interface ErrorCodigo {
  linea: number;
  columna: number;
  mensaje: string;
}

/** El código enviado no se puede analizar. */
export class CodigoInvalido extends Error {
  errores: ErrorCodigo[];
  constructor(errores: ErrorCodigo[]) {
    super(errores[0].mensaje);
    this.errores = errores;
  }
}

export async function analizar(codigo: string): Promise<Analisis> {
  const respuesta = await fetch("/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ codigo }),
  });
  if (respuesta.status === 400) {
    throw new CodigoInvalido((await respuesta.json()).errores);
  }
  if (!respuesta.ok) {
    throw new Error(`El servidor respondió con el código ${respuesta.status}`);
  }
  return respuesta.json();
}
