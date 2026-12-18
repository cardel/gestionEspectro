// Pasa cada .dzn por web/modelo.js y escribe en JSON lo que test_pagina.py compara con Python.
import { readFileSync } from "node:fs";
import * as m from "../web/modelo.js";

const salida = { ejemplos: m.EJEMPLOS, instancias: {} };
for (const ruta of process.argv.slice(2)) {
  const i = m.leerDzn(readFileSync(ruta, "utf8"));
  const pruebas = [m.construccion(i), ...[1, 2, 3].map((s) => i.ops.map((o, k) => o.fila.map((_, c) => +((c * s + k * 7) % 11 < 4))))];
  salida.instancias[ruta] = {
    dzn: m.generarDzn(i), cota: m.cota(i), motivo: m.motivo(i),
    pruebas: pruebas.map((x) => ({ x, partes: m.costos(i, x).partes, total: m.costos(i, x).total })),
  };
}
salida.canales = ["", "3", "1-4, 9"].map((t) => m.escribirCanales(m.leerCanales(t, 10)));
salida.rechaza = ["0", "11", "4-2", "a"].filter((t) => { try { m.leerCanales(t, 10); return false; } catch { return true; } });
console.log(JSON.stringify(salida));
