import { useEffect, useRef } from "react";

import { monaco, OPCIONES } from "../monaco.ts";

interface Props {
  codigo: string;
  alCambiar: (codigo: string) => void;
  alElegirLinea: (linea: number) => void;
  alAnalizar: () => void;
  lineaElegida: number | null;
  lineasMuertas: number[];
  error: { linea: number; columna: number; mensaje: string } | null;
}

/** Editor de código con las marcas del análisis. */
export function Editor(props: Props) {
  const { codigo, lineaElegida, lineasMuertas, error } = props;
  const contenedor = useRef<HTMLDivElement>(null);
  const editor = useRef<monaco.editor.IStandaloneCodeEditor>(null);
  const marcas = useRef<monaco.editor.IEditorDecorationsCollection>(null);
  // Los manejadores se registran una sola vez y leen siempre las props más recientes.
  const actuales = useRef(props);
  useEffect(() => {
    actuales.current = props;
  });

  useEffect(() => {
    const instancia = monaco.editor.create(contenedor.current!, {
      ...OPCIONES,
      value: actuales.current.codigo,
      language: "python",
      theme: "cfgpy",
      tabSize: 4,
      ariaLabel: "Código Python",
    });
    instancia.onDidChangeModelContent(() => actuales.current.alCambiar(instancia.getValue()));
    instancia.onMouseDown((evento) => {
      const linea = evento.target.position?.lineNumber;
      if (linea) actuales.current.alElegirLinea(linea);
    });
    instancia.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () =>
      actuales.current.alAnalizar(),
    );
    editor.current = instancia;
    marcas.current = instancia.createDecorationsCollection();
    return () => {
      instancia.getModel()?.dispose();
      instancia.dispose();
    };
  }, []);

  // Cambio desde afuera: se eligió otro ejemplo.
  useEffect(() => {
    if (editor.current && editor.current.getValue() !== codigo) {
      editor.current.setValue(codigo);
      editor.current.setScrollTop(0);
    }
  }, [codigo]);

  useEffect(() => {
    const modelo = editor.current?.getModel();
    if (!modelo) return;
    const existe = (linea: number) => linea >= 1 && linea <= modelo.getLineCount();
    const lineaCompleta = (linea: number, className: string) => ({
      range: new monaco.Range(linea, 1, linea, 1),
      options: { isWholeLine: true, className },
    });

    const nuevas: monaco.editor.IModelDeltaDecoration[] = lineasMuertas.filter(existe).map((linea) => ({
      range: new monaco.Range(
        linea,
        modelo.getLineFirstNonWhitespaceColumn(linea),
        linea,
        modelo.getLineMaxColumn(linea),
      ),
      options: {
        inlineClassName: "codigo-muerto",
        hoverMessage: { value: "Código inalcanzable: nunca se ejecuta" },
      },
    }));
    if (lineaElegida && existe(lineaElegida)) nuevas.push(lineaCompleta(lineaElegida, "linea-elegida"));
    if (error && existe(error.linea)) nuevas.push(lineaCompleta(error.linea, "linea-error"));
    marcas.current!.set(nuevas);
  }, [codigo, lineaElegida, lineasMuertas, error]);

  // Subrayado rojo en el punto exacto del error, con el mensaje al pasar el mouse.
  useEffect(() => {
    const modelo = editor.current?.getModel();
    if (!modelo) return;
    const linea = error && Math.min(error.linea, modelo.getLineCount());
    monaco.editor.setModelMarkers(
      modelo,
      "cfgpy",
      error && linea
        ? [{
            severity: monaco.MarkerSeverity.Error,
            message: error.mensaje,
            startLineNumber: linea,
            startColumn: error.columna + 1,
            endLineNumber: linea,
            endColumn: Math.max(modelo.getLineMaxColumn(linea), error.columna + 2),
          }]
        : [],
    );
  }, [error]);

  const lineaVisible = error?.linea ?? lineaElegida;
  useEffect(() => {
    if (lineaVisible) {
      editor.current?.revealLineInCenterIfOutsideViewport(lineaVisible, monaco.editor.ScrollType.Smooth);
    }
  }, [lineaVisible]);

  return <div ref={contenedor} className="h-full w-full" data-testid="editor" />;
}
