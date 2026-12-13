import { useEffect, useRef } from "react";

import { monaco, OPCIONES } from "../monaco.ts";

interface Props {
  original: string;
  limpio: string;
}

/** Comparación lado a lado entre el código original y el código sin sentencias muertas. */
export function CodigoLimpio({ original, limpio }: Props) {
  const contenedor = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const editor = monaco.editor.createDiffEditor(contenedor.current!, {
      ...OPCIONES,
      theme: "cfgpy",
      readOnly: true,
      originalEditable: false,
      renderSideBySide: true,
      useInlineViewWhenSpaceIsLimited: false,
      renderOverviewRuler: false,
      // Pliega lo que no cambió: se ve directamente lo eliminado.
      hideUnchangedRegions: { enabled: true, contextLineCount: 4, minimumLineCount: 3 },
    });
    const modelos = {
      original: monaco.editor.createModel(original, "python"),
      modified: monaco.editor.createModel(limpio, "python"),
    };
    editor.setModel(modelos);
    return () => {
      editor.dispose();
      modelos.original.dispose();
      modelos.modified.dispose();
    };
  }, [original, limpio]);
  return <div ref={contenedor} className="h-full w-full" data-testid="diff" />;
}
