import {
  Background, BaseEdge, Controls, Handle, MiniMap, Position, ReactFlow,
  type Edge, type EdgeProps, type Node, type NodeProps,
} from "@xyflow/react";
import { motion } from "framer-motion";
import { memo, useEffect, useMemo, useRef } from "react";

import type { Arista, Cfg, Nodo } from "../api.ts";
import { colorDe, formaDe, ROJO } from "../colores.ts";
import { lineasDeTexto, trazo, type Disposicion, type Ruta } from "../disposicion.ts";

/** Qué parte del camino simulado se ha recorrido. */
export interface Recorrido {
  camino: number[];
  /** Posición en `camino` de la arista que recorre el punto; al final, camino.length. */
  paso: number;
}

type NodoGrafo = Node<
  { nodo: Nodo; ancho: number; alto: number; orden: number; elegido: boolean; visitado: boolean; actual: boolean },
  "sentencia"
>;
type AristaGrafo = Edge<
  { arista: Arista; ruta: Ruta; orden: number; muerta: boolean; recorrida: boolean; activa: boolean; paso: number; alLlegar: () => void },
  "flujo"
>;

const DURACION_PASO = 400;
/** Retraso de la entrada en cascada: de arriba a abajo, sin pasar de 0.9 s en total. */
const retraso = (orden: number) => Math.min(orden * 0.035, 0.9);

const NodoSentencia = memo(function NodoSentencia({ data }: NodeProps<NodoGrafo>) {
  const { nodo, ancho, alto, orden, elegido, visitado, actual } = data;
  const color = colorDe(nodo);
  const forma = formaDe(nodo.tipo);
  const muerto = !nodo.alcanzable;
  const activo = elegido || actual;

  const borde = {
    fill: `color-mix(in srgb, ${color} ${activo ? 32 : visitado ? 22 : 12}%, #11111d)`,
    stroke: muerto ? ROJO : activo ? "#fff" : color,
    strokeWidth: activo ? 2 : 1.5,
    strokeDasharray: muerto ? "6 5" : undefined,
  };
  const m = 1.5; // margen para que el borde no se corte
  return (
    <motion.div
      initial={{ opacity: 0, y: -14, scale: 0.94 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.3, ease: "easeOut", delay: retraso(orden) }}
      style={{ width: ancho, height: alto }}
      className="relative cursor-pointer"
      title={nodo.linea ? `Línea ${nodo.linea}: ${nodo.texto}` : nodo.texto}
      data-testid="nodo"
      data-tipo={nodo.tipo}
      data-linea={nodo.linea ?? undefined}
      data-alcanzable={nodo.alcanzable}
      data-elegido={elegido}
    >
      <Handle type="target" position={Position.Top} className="!invisible" />
      <svg
        width={ancho} height={alto}
        className={`absolute inset-0 overflow-visible transition-[filter] duration-300 ${muerto ? "pulso-muerto" : ""}`}
        style={{ filter: activo ? `drop-shadow(0 0 10px ${muerto ? ROJO : color})` : undefined }}
      >
        {forma === "rombo" ? (
          <polygon
            points={`${ancho / 2},${m} ${ancho - m},${alto / 2} ${ancho / 2},${alto - m} ${m},${alto / 2}`}
            strokeLinejoin="round" {...borde}
          />
        ) : (
          <rect
            x={m} y={m} width={ancho - 2 * m} height={alto - 2 * m}
            rx={forma === "pildora" ? alto / 2 : 10} {...borde}
          />
        )}
      </svg>
      <div
        className="absolute inset-0 flex flex-col items-center justify-center whitespace-pre font-mono text-xs leading-4"
        style={{ color: muerto ? "#94a3b8" : "#e2e8f0" }}
      >
        {lineasDeTexto(nodo).map((linea, i) => <span key={i}>{linea}</span>)}
      </div>
      {nodo.linea && forma !== "pildora" && (
        <span className="absolute -top-2 left-1/2 -translate-x-1/2 rounded bg-[#11111d] px-1 font-mono text-[9px] leading-3" style={{ color }}>
          L{nodo.linea}
        </span>
      )}
      <Handle type="source" position={Position.Bottom} className="!invisible" />
    </motion.div>
  );
});

/** Punto luminoso que recorre una arista y avisa al llegar. */
function Punto({ d, alLlegar }: { d: string; alLlegar: () => void }) {
  const grupo = useRef<SVGGElement>(null);
  useEffect(() => {
    const camino = document.createElementNS("http://www.w3.org/2000/svg", "path");
    camino.setAttribute("d", d);
    const largo = camino.getTotalLength();
    const inicio = performance.now();
    let cuadro = requestAnimationFrame(function mover(ahora) {
      const t = Math.min(Math.max((ahora - inicio) / DURACION_PASO, 0), 1);
      const suave = t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2;
      const { x, y } = camino.getPointAtLength(largo * suave);
      grupo.current?.setAttribute("transform", `translate(${x} ${y})`);
      if (t < 1) cuadro = requestAnimationFrame(mover);
      else alLlegar();
    });
    return () => cancelAnimationFrame(cuadro);
  }, [d, alLlegar]);
  return (
    <g ref={grupo} data-testid="punto">
      <circle r="12" fill="#22d3ee" opacity="0.25" />
      <circle r="5" fill="#fff" style={{ filter: "drop-shadow(0 0 6px #22d3ee)" }} />
    </g>
  );
}

const AristaFlujo = memo(function AristaFlujo({ id, data, markerEnd }: EdgeProps<AristaGrafo>) {
  const { arista, ruta, orden, muerta, recorrida, activa, paso, alLlegar } = data!;
  const d = trazo(ruta.puntos);
  const color = recorrida || activa ? "#22d3ee" : muerta ? "#7f1d1d" : "#64748b";
  const { etiqueta } = ruta;
  return (
    <motion.g
      initial={{ opacity: 0 }} animate={{ opacity: 1 }}
      transition={{ duration: 0.3, delay: retraso(orden) + 0.1 }}
    >
      <BaseEdge
        id={id} path={d} markerEnd={markerEnd}
        style={{
          stroke: color,
          strokeWidth: recorrida || activa ? 2.5 : 1.5,
          strokeDasharray: muerta ? "5 5" : undefined,
          filter: recorrida || activa ? "drop-shadow(0 0 5px #22d3ee)" : undefined,
          transition: "stroke 0.3s, stroke-width 0.3s",
        }}
      />
      {etiqueta && (
        <g>
          <rect
            x={etiqueta.x} y={etiqueta.y} width={etiqueta.ancho} height={etiqueta.alto} rx="6"
            fill="#161625" stroke={color} strokeOpacity="0.5"
          />
          <text
            x={etiqueta.x + etiqueta.ancho / 2} y={etiqueta.y + etiqueta.alto / 2}
            textAnchor="middle" dominantBaseline="central"
            className="font-mono text-[10px]" fill={recorrida || activa ? "#a5f3fc" : "#cbd5e1"}
          >
            {arista.etiqueta}
          </text>
        </g>
      )}
      {/* La clave por paso reinicia el punto si se repite la misma arista. */}
      {activa && <Punto key={paso} d={d} alLlegar={alLlegar} />}
    </motion.g>
  );
});

// Arriba se deja libre la franja de los botones flotantes.
const AJUSTE = { padding: { top: "64px", bottom: "20px", left: "40px", right: "40px" }, maxZoom: 1.15 } as const;

const TIPOS_NODO = { sentencia: NodoSentencia };
const TIPOS_ARISTA = { flujo: AristaFlujo };

interface Props {
  cfg: Cfg;
  disposicion: Disposicion;
  nodoElegido: number | null;
  alElegirNodo: (id: number | null) => void;
  recorrido: Recorrido | null;
  alAvanzar: () => void;
}

/** Vista interactiva de un CFG. Para otra función se monta de nuevo (usar `key`). */
export function Grafo({ cfg, disposicion, nodoElegido, alElegirNodo, recorrido, alAvanzar }: Props) {
  // La cascada va de arriba a abajo, según la posición de cada nodo.
  const orden = useMemo(() => {
    const porAltura = [...disposicion.nodos].sort(([, a], [, b]) => a.y - b.y || a.x - b.x);
    return new Map(porAltura.map(([id], i) => [id, i]));
  }, [disposicion]);

  const hechas = useMemo(
    () => new Set(recorrido ? recorrido.camino.slice(0, recorrido.paso) : []),
    [recorrido],
  );
  const activa = recorrido?.camino[recorrido.paso] ?? null;

  const nodos = useMemo<NodoGrafo[]>(() => {
    const visitados = new Set(recorrido ? [cfg.entry] : []);
    for (const i of hechas) visitados.add(cfg.aristas[i].destino);
    const actual = recorrido && (activa === null ? cfg.exit : cfg.aristas[activa].origen);
    return cfg.nodos.map((nodo) => {
      const { x, y, ancho, alto } = disposicion.nodos.get(nodo.id)!;
      return {
        id: String(nodo.id), type: "sentencia", position: { x, y }, width: ancho, height: alto,
        // ELK ya fijó los tamaños. Sin estos datos, React Flow volvería a medir los nodos en
        // cada cambio y, mientras tanto, desmontaría todas las aristas.
        measured: { width: ancho, height: alto },
        handles: [
          { type: "target" as const, position: Position.Top, x: ancho / 2, y: 0, width: 1, height: 1 },
          { type: "source" as const, position: Position.Bottom, x: ancho / 2, y: alto, width: 1, height: 1 },
        ],
        data: {
          nodo, ancho, alto, orden: orden.get(nodo.id)!,
          elegido: nodo.id === nodoElegido, visitado: visitados.has(nodo.id), actual: nodo.id === actual,
        },
      };
    });
  }, [cfg, disposicion, orden, nodoElegido, recorrido, hechas, activa]);

  const aristas = useMemo<AristaGrafo[]>(() => {
    const vivos = new Set(cfg.nodos.filter((n) => n.alcanzable).map((n) => n.id));
    return cfg.aristas.map((arista, i) => {
      const iluminada = hechas.has(i) || i === activa;
      return {
        id: String(i), type: "flujo", source: String(arista.origen), target: String(arista.destino),
        markerEnd: { type: "arrowclosed" as const, width: 16, height: 16, color: iluminada ? "#22d3ee" : "#64748b" },
        zIndex: iluminada ? 1 : 0,
        data: {
          arista, ruta: disposicion.aristas[i], orden: orden.get(arista.origen)!,
          muerta: !vivos.has(arista.origen), recorrida: hechas.has(i), activa: i === activa,
          paso: recorrido?.paso ?? 0, alLlegar: alAvanzar,
        },
      };
    });
  }, [cfg, disposicion, orden, recorrido, hechas, activa, alAvanzar]);

  return (
    <ReactFlow
      nodes={nodos} edges={aristas} nodeTypes={TIPOS_NODO} edgeTypes={TIPOS_ARISTA}
      onNodeClick={(_, nodo) => alElegirNodo(Number(nodo.id))}
      onPaneClick={() => alElegirNodo(null)}
      nodesDraggable={false} nodesConnectable={false} edgesFocusable={false}
      fitView fitViewOptions={AJUSTE} minZoom={0.15} maxZoom={2.5} attributionPosition="bottom-left"
      className="dark !bg-transparent"
    >
      <Background color="#ffffff14" gap={24} />
      <Controls showInteractive={false} />
      <MiniMap
        pannable zoomable maskColor="rgb(11 11 20 / 0.6)"
        nodeColor={(n) => colorDe((n as NodoGrafo).data.nodo)}
        nodeBorderRadius={6}
      />
    </ReactFlow>
  );
}
