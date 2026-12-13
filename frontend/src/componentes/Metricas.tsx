import { animate, motion, useMotionValue, useTransform } from "framer-motion";
import { useEffect, type ReactNode } from "react";

import type { Funcion } from "../api.ts";

/** Número que cuenta desde su valor anterior hasta el nuevo. */
function Contador({ valor }: { valor: number }) {
  const actual = useMotionValue(0);
  const texto = useTransform(actual, (v) => Math.round(v).toString());
  useEffect(() => {
    const animacion = animate(actual, valor, { duration: 0.4, ease: "easeOut" });
    return () => animacion.stop();
  }, [actual, valor]);
  return <motion.span className="tabular-nums">{texto}</motion.span>;
}

function colorComplejidad(m: number): { color: string; nivel: string } {
  if (m <= 5) return { color: "#34d399", nivel: "simple" };
  if (m <= 10) return { color: "#fbbf24", nivel: "moderada" };
  return { color: "#f87171", nivel: "alta" };
}

/** Medidor circular: el arco se llena al llegar a 15 caminos. */
function Medidor({ valor }: { valor: number }) {
  const { color, nivel } = colorComplejidad(valor);
  const arco = 0.75; // tres cuartos de vuelta
  return (
    <div className="flex items-center gap-4">
      <div className="relative size-[4.5rem] shrink-0">
        <svg viewBox="0 0 80 80" className="size-full rotate-[135deg]">
          <circle
            cx="40" cy="40" r="33" fill="none" stroke="rgb(255 255 255 / 0.1)" strokeWidth="7"
            strokeLinecap="round" pathLength={1} strokeDasharray={`${arco} 1`}
          />
          <motion.circle
            cx="40" cy="40" r="33" fill="none" strokeWidth="7" strokeLinecap="round" pathLength={1}
            initial={{ strokeDasharray: "0 1", stroke: color }}
            animate={{ strokeDasharray: `${arco * Math.min(valor / 15, 1)} 1`, stroke: color }}
            transition={{ duration: 0.4, ease: "easeOut" }}
          />
        </svg>
        <div className="absolute inset-0 grid place-items-center text-2xl font-semibold" data-testid="complejidad">
          <Contador valor={valor} />
        </div>
      </div>
      <div>
        <p className="text-xs text-slate-400">Complejidad ciclomática</p>
        <p className="mt-0.5 font-medium" style={{ color }}>{nivel}</p>
        <p className="mt-0.5 font-mono text-[11px] text-slate-500">M = E − N + 2</p>
      </div>
    </div>
  );
}

function Tarjeta({ children, ancha }: { children: ReactNode; ancha?: boolean }) {
  return (
    <div className={`glass flex min-w-0 flex-col justify-center px-5 py-3 ${ancha ? "flex-[1.6]" : "flex-1"}`}>
      {children}
    </div>
  );
}

interface DatoProps {
  titulo: string;
  valor: number;
  color?: string;
  testid: string;
  /** Líneas a las que se puede saltar con un clic. */
  lineas?: number[];
  alElegirLinea?: (linea: number) => void;
}

function Dato({ titulo, valor, color, testid, lineas = [], alElegirLinea }: DatoProps) {
  return (
    <Tarjeta ancha={lineas.length > 0}>
      <p className="truncate text-xs text-slate-400">{titulo}</p>
      <div className="mt-1 flex items-baseline gap-3">
        <span className="text-3xl font-semibold" style={{ color }} data-testid={testid}>
          <Contador valor={valor} />
        </span>
        <span className="flex min-w-0 flex-wrap gap-1">
          {lineas.slice(0, 5).map((linea) => (
            <button
              key={linea}
              onClick={() => alElegirLinea?.(linea)}
              className="rounded-md bg-white/10 px-1.5 py-0.5 font-mono text-[11px] text-slate-300 transition hover:bg-white/20"
            >
              L{linea}
            </button>
          ))}
        </span>
      </div>
    </Tarjeta>
  );
}

interface Props {
  funcion: Funcion | null;
  /** Presente cuando se ve la pestaña "Código limpio". */
  limpieza: { eliminadas: number; conservadas: number; lineasAntes: number; lineasDespues: number } | null;
  cargando: boolean;
  alElegirLinea: (linea: number) => void;
}

/** Fila inferior: las métricas de la función que se está viendo. */
export function Metricas({ funcion, limpieza, cargando, alElegirLinea }: Props) {
  if (limpieza) {
    return (
      <div className="flex h-24 gap-3" data-testid="metricas-limpieza">
        <Dato titulo="Sentencias eliminadas" valor={limpieza.eliminadas} testid="eliminadas" color="#f87171" />
        <Dato titulo="Yield conservados" valor={limpieza.conservadas} testid="conservadas" />
        <Dato titulo="Líneas antes" valor={limpieza.lineasAntes} testid="lineas-antes" />
        <Dato titulo="Líneas después" valor={limpieza.lineasDespues} testid="lineas-despues" color="#34d399" />
      </div>
    );
  }
  if (cargando || !funcion) {
    return (
      <div className="flex h-24 gap-3">
        {[1.6, 1, 1, 1, 1].map((flex, i) => (
          <div key={i} style={{ flex }} className={cargando ? "esqueleto" : "glass opacity-40"} />
        ))}
      </div>
    );
  }
  const muertas = funcion.inalcanzables.map((n) => n.linea);
  const sinReturn = funcion.caminos_sin_return.map((n) => n.linea);
  return (
    <div className="flex h-24 gap-3" data-testid="metricas">
      <Tarjeta ancha><Medidor valor={funcion.complejidad} /></Tarjeta>
      <Dato titulo="Nodos" valor={funcion.cfg.nodos.length} testid="nodos" />
      <Dato titulo="Aristas" valor={funcion.cfg.aristas.length} testid="aristas" />
      <Dato
        titulo="Sentencias inalcanzables" valor={muertas.length} testid="inalcanzables"
        color={muertas.length ? "#f87171" : undefined} lineas={muertas} alElegirLinea={alElegirLinea}
      />
      <Dato
        titulo="Caminos sin return" valor={sinReturn.length} testid="sin-return"
        color={sinReturn.length ? "#fbbf24" : undefined} lineas={sinReturn} alElegirLinea={alElegirLinea}
      />
    </div>
  );
}
