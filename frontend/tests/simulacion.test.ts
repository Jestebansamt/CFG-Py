// Pruebas de "Simular camino". Se ejecutan con: npm test
// cfgs.json contiene los grafos de todos los ejemplos; lo genera scripts/cfgs_para_frontend.py

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import type { Cfg } from "../src/api.ts";
import { generarCamino } from "../src/simulacion.ts";

const CFGS: Record<string, Cfg> = JSON.parse(readFileSync(new URL("cfgs.json", import.meta.url), "utf-8"));

/** Generador pseudoaleatorio con semilla, para que las pruebas sean repetibles. */
function azarCon(semilla: number): () => number {
  let estado = semilla + 1;
  return () => (estado = (estado * 48271) % 2147483647) / 2147483647;
}

function simular(cfg: Cfg, veces: number) {
  return Array.from({ length: veces }, (_, i) => generarCamino(cfg, azarCon(i * 7919)).map((a) => cfg.aristas[a]));
}

const tipo = (cfg: Cfg, id: number) => cfg.nodos.find((n) => n.id === id)!.tipo;

for (const [nombre, cfg] of Object.entries(CFGS)) {
  test(`${nombre}: todo camino es continuo, va de ENTRY a EXIT y evita el código muerto`, () => {
    const muertos = new Set(cfg.nodos.filter((n) => !n.alcanzable).map((n) => n.id));
    for (const camino of simular(cfg, 60)) {
      assert.equal(camino[0].origen, cfg.entry);
      assert.equal(camino.at(-1)!.destino, cfg.exit);
      camino.slice(1).forEach((arista, i) => assert.equal(arista.origen, camino[i].destino));
      assert.ok(camino.every((a) => !muertos.has(a.origen)));
    }
  });

  if (!cfg.nodos.some((n) => n.cierra_finally !== null)) continue;
  test(`${nombre}: del finally se sale por el motivo con el que se entró`, () => {
    for (const camino of simular(cfg, 300)) {
      for (const [i, salida] of camino.entries()) {
        const inicio = cfg.nodos.find((n) => n.id === salida.origen)!.cierra_finally;
        if (inicio === null) continue;
        const entrada = camino.slice(0, i).findLast((a) => a.destino === inicio)!;
        const motivos = entrada.motivos.length ? entrada.motivos : ["normal"];
        const coincide = motivos.some((m) => salida.motivos.includes(m));
        const capturada = motivos.includes("excepción") && tipo(cfg, salida.destino) === "EXCEPT";
        assert.ok(coincide || capturada, `entró por ${motivos} y salió por ${salida.motivos}`);
      }
    }
  });
}

test("las simulaciones repetidas recorren todas las salidas posibles del finally", () => {
  const cfg = CFGS["try_finally.py:saltos_en_bucle"];
  const salidas = new Set(
    simular(cfg, 300).flat()
      .filter((a) => cfg.nodos.find((n) => n.id === a.origen)!.cierra_finally !== null)
      .map((a) => a.etiqueta),
  );
  assert.deepEqual(salidas, new Set(["break", "continue / normal"]));
});
