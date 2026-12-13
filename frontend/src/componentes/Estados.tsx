// Lo que ocupa el área del grafo cuando todavía no hay un grafo que mostrar.

import { motion } from "framer-motion";
import type { ReactNode } from "react";

import type { ErrorCodigo } from "../api.ts";

function Centrado({ children }: { children: ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
      className="grid h-full place-items-center p-8 text-center"
    >
      <div className="max-w-md">{children}</div>
    </motion.div>
  );
}

export function Bienvenida() {
  return (
    <Centrado>
      <img src="/icono.svg" alt="" className="mx-auto size-14" />
      <h2 className="mt-5 text-lg font-semibold">Grafo de flujo de control</h2>
      <p className="mt-2 text-sm leading-relaxed text-slate-400">
        Pulse <b className="text-slate-200">Analizar</b> o Ctrl+Enter para ver todos los caminos que
        puede seguir el código de la izquierda.
      </p>
    </Centrado>
  );
}

export function CargandoGrafo() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-7" aria-label="Analizando" data-testid="cargando">
      <div className="esqueleto h-9 w-24 !rounded-full" />
      <div className="esqueleto h-10 w-48" />
      <div className="esqueleto h-14 w-64" />
      <div className="flex gap-10">
        <div className="esqueleto h-10 w-40" />
        <div className="esqueleto h-10 w-40" />
      </div>
      <div className="esqueleto h-9 w-24 !rounded-full" />
    </div>
  );
}

export function ErrorDeCodigo({ error, alIr }: { error: ErrorCodigo; alIr: () => void }) {
  return (
    <Centrado>
      <p className="font-mono text-5xl font-semibold text-red-400">L{error.linea}</p>
      <h2 className="mt-4 text-lg font-semibold">No se pudo analizar el código</h2>
      <p className="mt-2 text-sm text-slate-400">
        Hay un problema en la línea {error.linea}, columna {error.columna + 1}. El analizador dice:
      </p>
      <p
        className="mt-3 line-clamp-3 rounded-lg bg-black/30 px-3 py-2 text-left font-mono text-xs text-red-200"
        title={error.mensaje} data-testid="mensaje-error"
      >
        {error.mensaje}
      </p>
      <button onClick={alIr} className="mt-4 rounded-lg bg-white/10 px-4 py-2 text-sm transition hover:bg-white/20">
        Ir a la línea {error.linea}
      </button>
    </Centrado>
  );
}

export function FalloDeConexion({ mensaje }: { mensaje: string }) {
  return (
    <Centrado>
      <h2 className="text-lg font-semibold">No se pudo completar el análisis</h2>
      <p className="mt-2 text-sm text-slate-400" data-testid="fallo">{mensaje}</p>
      <p className="mt-2 text-sm text-slate-400">
        Revise que el servidor siga abierto: <code className="font-mono text-slate-200">python -m cfgpy serve</code>
      </p>
    </Centrado>
  );
}
