import { motion } from "framer-motion";
import { useCallback, useMemo, useState } from "react";

import { analizar, CodigoInvalido, type Analisis, type ErrorCodigo, type Funcion } from "./api.ts";
import { CodigoLimpio } from "./componentes/CodigoLimpio.tsx";
import { Editor } from "./componentes/Editor.tsx";
import { Bienvenida, CargandoGrafo, ErrorDeCodigo, FalloDeConexion } from "./componentes/Estados.tsx";
import { Fondo } from "./componentes/Fondo.tsx";
import { Metricas } from "./componentes/Metricas.tsx";
import { PanelGrafo } from "./componentes/PanelGrafo.tsx";
import { EJEMPLO_INICIAL, EJEMPLOS } from "./ejemplos.ts";

type Estado =
  | { fase: "inicio" }
  | { fase: "cargando" }
  | { fase: "error"; error: ErrorCodigo; codigo: string }
  | { fase: "fallo"; mensaje: string }
  | { fase: "listo"; analisis: Analisis; codigo: string; numero: number };

const SIN_LINEAS: number[] = [];
const VISTA_LIMPIO = -1; // valor de `vista` para la pestaña "Código limpio"
let numeroDeAnalisis = 0;

/** Nodo de una función que corresponde a una línea. ENTRY comparte línea con su def. */
function nodoEnLinea(funcion: Funcion, linea: number): number | null {
  const candidatos = funcion.cfg.nodos.filter((n) => n.linea === linea);
  return (candidatos.find((n) => n.tipo !== "ENTRY") ?? candidatos[0])?.id ?? null;
}

const contarLineas = (texto: string) => texto.trimEnd().split("\n").length;

function Pestana({ activa, alElegir, children, aviso }: {
  activa: boolean; alElegir: () => void; children: string; aviso?: boolean;
}) {
  return (
    <button
      role="tab" aria-selected={activa} onClick={alElegir}
      className={`relative shrink-0 rounded-lg px-3 py-1.5 font-mono text-xs transition ${
        activa ? "text-white" : "text-slate-400 hover:text-slate-200"
      }`}
    >
      {activa && (
        <motion.span layoutId="pestana" className="absolute inset-0 rounded-lg border border-white/10 bg-white/10" />
      )}
      <span className="relative">{children}</span>
      {aviso && <span className="relative ml-1.5 inline-block size-1.5 rounded-full bg-red-400 align-middle" title="Tiene código inalcanzable" />}
    </button>
  );
}

export function App() {
  const [ejemplo, setEjemplo] = useState(EJEMPLO_INICIAL);
  const [codigo, setCodigo] = useState(EJEMPLOS.get(EJEMPLO_INICIAL)!);
  const [estado, setEstado] = useState<Estado>({ fase: "inicio" });
  const [vista, setVista] = useState(0);
  const [nodoElegido, setNodoElegido] = useState<number | null>(null);
  const [lineaSimulada, setLineaSimulada] = useState<number | null>(null);
  const [lineaPedida, setLineaPedida] = useState<number | null>(null);

  // Las marcas del análisis solo valen para el código que se analizó.
  const vigente = "codigo" in estado && estado.codigo === codigo;
  const analisis = estado.fase === "listo" ? estado.analisis : null;
  const funcion = analisis?.funciones[vista] ?? null;

  const lineasMuertas = useMemo(
    () => (vigente && analisis ? analisis.funciones.flatMap((f) => f.inalcanzables.map((n) => n.linea)) : SIN_LINEAS),
    [vigente, analisis],
  );
  const lineaDelNodo = funcion?.cfg.nodos.find((n) => n.id === nodoElegido)?.linea ?? null;

  const elegirVista = useCallback((indice: number) => {
    setVista(indice);
    setNodoElegido(null);
    setLineaSimulada(null);
  }, []);

  const alAnalizar = useCallback(async () => {
    setEstado({ fase: "cargando" });
    elegirVista(0);
    setLineaPedida(null);
    try {
      const nuevo = await analizar(codigo);
      // Se empieza por la primera función; el módulo suele ser solo una lista de def.
      setVista(nuevo.funciones.length > 1 ? 1 : 0);
      setEstado({ fase: "listo", analisis: nuevo, codigo, numero: ++numeroDeAnalisis });
    } catch (fallo) {
      if (fallo instanceof CodigoInvalido) {
        setEstado({ fase: "error", error: fallo.errores[0], codigo });
      } else {
        setEstado({ fase: "fallo", mensaje: fallo instanceof Error ? fallo.message : String(fallo) });
      }
    }
  }, [codigo, elegirVista]);

  const alElegirLinea = useCallback(
    (linea: number) => {
      if (!analisis || !vigente) return;
      // Primero la función visible; si la línea no está ahí, se busca en las demás.
      const orden = [vista, ...analisis.funciones.keys()].filter((i) => i >= 0);
      const indice = orden.find((i) => nodoEnLinea(analisis.funciones[i], linea) !== null);
      if (indice === undefined) return setNodoElegido(null);
      if (indice !== vista) elegirVista(indice);
      setNodoElegido(nodoEnLinea(analisis.funciones[indice], linea));
    },
    [analisis, vigente, vista, elegirVista],
  );

  function elegirEjemplo(nombre: string) {
    setEjemplo(nombre);
    setCodigo(EJEMPLOS.get(nombre)!);
    setEstado({ fase: "inicio" });
    elegirVista(0);
  }

  const error = estado.fase === "error" && vigente ? estado.error : null;

  function contenido() {
    switch (estado.fase) {
      case "inicio":
        return <Bienvenida />;
      case "cargando":
        return <CargandoGrafo />;
      case "error":
        return <ErrorDeCodigo error={estado.error} alIr={() => setLineaPedida(estado.error.linea)} />;
      case "fallo":
        return <FalloDeConexion mensaje={estado.mensaje} />;
      case "listo":
        return vista === VISTA_LIMPIO ? (
          <CodigoLimpio original={estado.codigo} limpio={estado.analisis.codigo_limpio} />
        ) : (
          <PanelGrafo
            key={`${estado.numero}-${vista}`} funcion={funcion!}
            nodoElegido={nodoElegido} alElegirNodo={setNodoElegido} alSimularLinea={setLineaSimulada}
          />
        );
    }
  }

  return (
    <div className="flex h-full flex-col gap-3 p-3">
      <Fondo />
      <header className="glass relative z-10 flex items-center gap-4 px-5 py-2.5">
        <img src="/icono.svg" alt="" className="size-7" />
        <h1 className="text-lg font-semibold tracking-tight">CFG-Py</h1>
        <label className="ml-6 flex items-center gap-2 text-sm text-slate-400">
          Ejemplo
          <select
            value={ejemplo} onChange={(e) => elegirEjemplo(e.target.value)} data-testid="ejemplos"
            className="rounded-lg border border-white/10 bg-[#161625] px-3 py-1.5 font-mono text-xs text-slate-200"
          >
            {[...EJEMPLOS.keys()].map((nombre) => <option key={nombre}>{nombre}</option>)}
          </select>
        </label>
        <button
          onClick={alAnalizar} disabled={estado.fase === "cargando"} title="Ctrl+Enter"
          className="acento ml-auto rounded-xl px-6 py-2 text-sm font-semibold text-white transition hover:brightness-110 active:scale-[0.98] disabled:opacity-60"
        >
          {estado.fase === "cargando" ? "Analizando…" : "Analizar"}
        </button>
      </header>

      <main className="flex min-h-0 flex-1 gap-3">
        <section className="glass w-[36%] min-w-[340px] overflow-hidden" aria-label="Código">
          <Editor
            codigo={codigo} alCambiar={setCodigo} alElegirLinea={alElegirLinea} alAnalizar={alAnalizar}
            lineaElegida={vigente ? (lineaSimulada ?? lineaDelNodo ?? lineaPedida) : null}
            lineasMuertas={lineasMuertas} error={error}
          />
        </section>

        <section className="glass flex min-w-0 flex-1 flex-col overflow-hidden" aria-label="Resultado">
          {analisis && (
            <nav className="flex items-center gap-1 border-b border-white/10 p-2" role="tablist">
              <div className="flex min-w-0 flex-1 gap-1 overflow-x-auto">
                {analisis.funciones.map((f, i) => (
                  <Pestana key={i} activa={i === vista} alElegir={() => elegirVista(i)} aviso={f.inalcanzables.length > 0}>
                    {f.nombre}
                  </Pestana>
                ))}
              </div>
              {!vigente && (
                <span className="shrink-0 rounded-lg bg-amber-400/15 px-2.5 py-1 text-xs text-amber-200" data-testid="desactualizado">
                  El código cambió: vuelva a analizar
                </span>
              )}
              <Pestana activa={vista === VISTA_LIMPIO} alElegir={() => elegirVista(VISTA_LIMPIO)}>
                {`Código limpio (−${analisis.sentencias_eliminadas})`}
              </Pestana>
            </nav>
          )}
          <div className="min-h-0 flex-1">{contenido()}</div>
        </section>
      </main>

      <Metricas
        funcion={funcion} cargando={estado.fase === "cargando"} alElegirLinea={alElegirLinea}
        limpieza={estado.fase === "listo" && vista === VISTA_LIMPIO ? {
          eliminadas: estado.analisis.sentencias_eliminadas,
          conservadas: estado.analisis.sentencias_conservadas,
          lineasAntes: contarLineas(estado.codigo),
          lineasDespues: contarLineas(estado.analisis.codigo_limpio),
        } : null}
      />
    </div>
  );
}
