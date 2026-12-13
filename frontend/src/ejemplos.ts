// Los ejemplos del proyecto se incluyen al compilar, así la interfaz no los duplica.

const archivos = import.meta.glob<string>("../../examples/*.py", {
  query: "?raw",
  import: "default",
  eager: true,
});

export const EJEMPLOS = new Map(
  Object.entries(archivos).map(([ruta, codigo]) => [
    ruta.split("/").pop()!,
    codigo.replaceAll("\r\n", "\n"),
  ]),
);

export const EJEMPLO_INICIAL = "estrella.py";
