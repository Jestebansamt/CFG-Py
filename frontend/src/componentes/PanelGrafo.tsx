import { AnimatePresence, motion } from "framer-motion";
import { useCallback, useEffect, useState, type ReactNode } from "react";

import type { Funcion } from "../api.ts";
import { disponer, type Disposicion } from "../disposicion.ts";
import { aSvg, descargarPng, descargarTexto } from "../exportar.ts";
import { generarCamino } from "../simulacion.ts";
import { CargandoGrafo } from "./Estados.tsx";
import { Grafo, type Recorrido } from "./Grafo.tsx";

interface Props {
  funcion: Funcion;
  nodoElegido: number | null;
  alElegirNodo: (id: number | null) => void;
  /** Avisa por qué línea va la simulación, para seguirla en el editor. */
  alSimularLinea: (linea: number | null) => void;
}

function Boton({ children, ...props }: { children: ReactNode; onClick: () => void; title?: string }) {
  return (
    <button {...props} className="rounded-lg px-2.5 py-1.5 text-xs text-slate-300 transition hover:bg-white/10 hover:text-white">
      {children}
    </button>
  );
}

/** Grafo de una función con sus acciones. Se monta de nuevo para cada función (usar `key`). */
export function PanelGrafo({ funcion, nodoElegido, alElegirNodo, alSimularLinea }: Props) {
  const { cfg } = funcion;
  const [disposicion, setDisposicion] = useState<Disposicion | null>(null);
  const [recorrido, setRecorrido] = useState<Recorrido | null>(null);

  useEffect(() => {
    let vigente = true;
    disponer(cfg).then((d) => vigente && setDisposicion(d));
    return () => {
      vigente = false;
    };
  }, [cfg]);

  const alAvanzar = useCallback(
    () => setRecorrido((r) => r && { ...r, paso: r.paso + 1 }),
    [],
  );

  const arista = recorrido ? cfg.aristas[recorrido.camino[recorrido.paso]] : undefined;
  const origen = arista && cfg.nodos.find((n) => n.id === arista.origen);
  const enMarcha = arista !== undefined;

  useEffect(() => {
    alSimularLinea(origen?.linea ?? null);
  }, [origen, alSimularLinea]);

  function alternarSimulacion() {
    alElegirNodo(null);
    setRecorrido(enMarcha ? null : { camino: generarCamino(cfg), paso: 0 });
  }

  if (!disposicion) return <CargandoGrafo />;
  const archivo = funcion.nombre.replaceAll(/[<>]/g, "");

  return (
    <div className="relative h-full">
      <Grafo
        cfg={cfg} disposicion={disposicion} nodoElegido={nodoElegido} alElegirNodo={alElegirNodo}
        recorrido={recorrido} alAvanzar={alAvanzar}
      />
      <div className="absolute left-3 top-3 flex items-center gap-2">
        <button
          onClick={alternarSimulacion}
          className={`rounded-xl px-4 py-2 text-sm font-medium transition ${
            enMarcha ? "acento text-white shadow-[0_0_24px_rgb(34_211_238/0.45)]" : "glass hover:bg-white/10"
          }`}
        >
          {enMarcha ? "Detener" : recorrido ? "Simular otro camino" : "Simular camino"}
        </button>
        {recorrido && !enMarcha && <Boton onClick={() => setRecorrido(null)}>Limpiar</Boton>}
      </div>
      <div className="glass absolute right-3 top-3 flex items-center !rounded-xl p-1">
        <span className="px-2 text-xs text-slate-500">Exportar</span>
        <Boton onClick={() => void descargarPng(aSvg(cfg, disposicion), disposicion, `${archivo}.png`)}>PNG</Boton>
        <Boton onClick={() => descargarTexto(aSvg(cfg, disposicion), `${archivo}.svg`, "image/svg+xml")}>SVG</Boton>
        <Boton onClick={() => descargarTexto(funcion.mermaid, `${archivo}.mmd`)}>Mermaid</Boton>
      </div>
      <AnimatePresence>
        {recorrido && (
          <motion.p
            initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
            // Ocupa la franja libre entre los botones de la izquierda y los de exportar.
            className="glass pointer-events-none absolute left-[265px] right-[270px] top-3 truncate !rounded-xl px-4 py-2.5 text-center font-mono text-xs"
            data-testid="paso"
          >
            {enMarcha ? (
              <>
                {origen!.texto}
                {arista.etiqueta && <span className="text-cyan-300"> → {arista.etiqueta}</span>}
              </>
            ) : (
              <>Camino completo: {recorrido.camino.length} pasos</>
            )}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}
