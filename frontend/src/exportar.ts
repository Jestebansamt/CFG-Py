// Descarga del grafo como SVG, PNG o Mermaid. El SVG se arma desde la misma disposición que se
// ve en pantalla: es un dibujo vectorial que abre cualquier programa.

import type { Cfg } from "./api.ts";
import { colorDe, formaDe, ROJO } from "./colores.ts";
import { lineasDeTexto, trazo, type Disposicion } from "./disposicion.ts";

const LETRA = `font-family="'JetBrains Mono', Consolas, monospace"`;

function escapar(texto: string): string {
  return texto.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
}

export function aSvg(cfg: Cfg, disposicion: Disposicion): string {
  const { ancho, alto } = disposicion;
  const partes = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${ancho}" height="${alto}" viewBox="0 0 ${ancho} ${alto}">`,
    `<defs><marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#94a3b8"/></marker></defs>`,
    `<rect width="100%" height="100%" fill="#0b0b14"/>`,
  ];
  const vivos = new Set(cfg.nodos.filter((n) => n.alcanzable).map((n) => n.id));
  cfg.aristas.forEach((arista, i) => {
    const guiones = vivos.has(arista.origen) ? "" : ' stroke-dasharray="5 5"';
    partes.push(
      `<path d="${trazo(disposicion.aristas[i].puntos)}" fill="none" stroke="#94a3b8" stroke-width="1.5"${guiones} marker-end="url(#flecha)"/>`,
    );
  });
  // Las etiquetas van después de todas las líneas para que ninguna las tape.
  cfg.aristas.forEach((arista, i) => {
    const e = disposicion.aristas[i].etiqueta;
    if (!e) return;
    partes.push(
      `<rect x="${e.x}" y="${e.y}" width="${e.ancho}" height="${e.alto}" rx="6" fill="#161625" stroke="#475569"/>`,
      `<text x="${e.x + e.ancho / 2}" y="${e.y + e.alto / 2}" ${LETRA} font-size="10" fill="#cbd5e1" text-anchor="middle" dominant-baseline="central">${escapar(arista.etiqueta!)}</text>`,
    );
  });
  for (const nodo of cfg.nodos) {
    const { x, y, ancho: w, alto: h } = disposicion.nodos.get(nodo.id)!;
    const color = colorDe(nodo);
    const borde = nodo.alcanzable
      ? `stroke="${color}"`
      : `stroke="${ROJO}" stroke-dasharray="6 5"`;
    const pintura = `fill="${color}" fill-opacity="0.15" ${borde} stroke-width="1.5"`;
    partes.push(
      formaDe(nodo.tipo) === "rombo"
        ? `<polygon points="${x + w / 2},${y} ${x + w},${y + h / 2} ${x + w / 2},${y + h} ${x},${y + h / 2}" ${pintura}/>`
        : `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${formaDe(nodo.tipo) === "pildora" ? h / 2 : 10}" ${pintura}/>`,
    );
    const lineas = lineasDeTexto(nodo);
    lineas.forEach((linea, i) => {
      const dy = y + h / 2 + (i - (lineas.length - 1) / 2) * 16;
      partes.push(
        `<text x="${x + w / 2}" y="${dy}" ${LETRA} font-size="12" fill="#e2e8f0" text-anchor="middle" dominant-baseline="central">${escapar(linea)}</text>`,
      );
    });
    if (nodo.linea && formaDe(nodo.tipo) !== "pildora") {
      partes.push(
        `<text x="${x + w / 2}" y="${y - 5}" ${LETRA} font-size="9" fill="${color}" text-anchor="middle">L${nodo.linea}</text>`,
      );
    }
  }
  partes.push("</svg>");
  return partes.join("\n");
}

function descargar(contenido: Blob, nombre: string): void {
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(contenido);
  enlace.download = nombre;
  enlace.click();
  // La descarga se inicia después del clic: liberar la URL enseguida la cancelaría.
  setTimeout(() => URL.revokeObjectURL(enlace.href), 10_000);
}

export function descargarTexto(texto: string, nombre: string, tipo = "text/plain"): void {
  descargar(new Blob([texto], { type: `${tipo};charset=utf-8` }), nombre);
}

export async function descargarPng(svg: string, disposicion: Disposicion, nombre: string): Promise<void> {
  const imagen = new Image();
  imagen.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await imagen.decode();
  const escala = 2; // doble resolución, para que se lea bien proyectado
  const lienzo = document.createElement("canvas");
  lienzo.width = Math.ceil(disposicion.ancho * escala);
  lienzo.height = Math.ceil(disposicion.alto * escala);
  lienzo.getContext("2d")!.drawImage(imagen, 0, 0, lienzo.width, lienzo.height);
  const png = await new Promise<Blob | null>((listo) => lienzo.toBlob(listo, "image/png"));
  if (png) descargar(png, nombre);
}
