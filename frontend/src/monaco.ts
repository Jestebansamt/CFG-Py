// Monaco servido localmente: sin CDN, con solo el lenguaje Python.

import "monaco-editor/features/register.all";
import "monaco-editor/languages/definitions/python/register";
import * as monaco from "monaco-editor/editor";
import EditorWorker from "monaco-editor/editor/editor.worker?worker";

self.MonacoEnvironment = { getWorker: () => new EditorWorker() };

monaco.editor.defineTheme("cfgpy", {
  base: "vs-dark",
  inherit: true,
  rules: [
    { token: "keyword", foreground: "c4b5fd" },
    { token: "string", foreground: "86efac" },
    { token: "number", foreground: "67e8f9" },
    { token: "comment", foreground: "64748b", fontStyle: "italic" },
  ],
  colors: {
    // Transparente para que se vea el panel de vidrio.
    "editor.background": "#00000000",
    "editorGutter.background": "#00000000",
    "editor.lineHighlightBackground": "#ffffff08",
    "editor.lineHighlightBorder": "#00000000",
    "editorLineNumber.foreground": "#475569",
    "editorLineNumber.activeForeground": "#94a3b8",
    "scrollbarSlider.background": "#ffffff14",
    "scrollbarSlider.hoverBackground": "#ffffff26",
    "scrollbarSlider.activeBackground": "#ffffff33",
    "diffEditor.unchangedRegionBackground": "#ffffff0a",
    "diffEditor.removedLineBackground": "#f8717122",
    "diffEditor.removedTextBackground": "#f8717133",
  },
});

export const OPCIONES: monaco.editor.IEditorOptions = {
  fontFamily: "JetBrains Mono Variable",
  fontSize: 13,
  lineHeight: 21,
  minimap: { enabled: false },
  scrollBeyondLastLine: false,
  automaticLayout: true,
  padding: { top: 12, bottom: 12 },
  overviewRulerLanes: 0,
  scrollbar: { verticalScrollbarSize: 8, horizontalScrollbarSize: 8 },
  stickyScroll: { enabled: false },
};

// Monaco mide el ancho de las letras al crearse; si la fuente llega después, se repite.
document.fonts.load('13px "JetBrains Mono Variable"').then(() => monaco.editor.remeasureFonts());

export { monaco };
