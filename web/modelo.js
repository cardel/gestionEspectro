// Instancia del problema, costos (4.9) a (4.12) y cota de la banda vacía. Sin acceso a la página:
// tests/test_pagina.py compara estas funciones con las de app/gestion/servicios.

export const EJEMPLOS = [
  ["tg-e1", "E1: 53 canales, 3 operadores con 2", 429],
  ["tg-e2", "E2: 53 canales, 3 operadores con 10", 1650],
  ["tg-f1", "F1: 53 canales, 3 operadores con 13, sobre el tope", null],
  ["tg-f1-it2", "F1 relajada: sin tope, 2 operadores por canal", 1452],
  ["tg-f2-it2", "F2 relajada: 6 operadores con 10", 1155],
  ["tg-f3-it2", "F3 relajada: 6 operadores con 13", 1452],
  ["entrada1", "Con asignación previa: 10 canales, 4 operadores", null],
  ["tg-e7", "E7: 480 canales, 2 operadores con 8", 693],
  ["tg-e8", "E8: 480 canales, 4 operadores con 8", 1419],
  ["tg-e9", "E9: 480 canales, 6 operadores con 8", null],
  ["tg-e10", "E10: 480 canales, 8 operadores con 8", null],
  ["tg-e11", "E11: 480 canales, 10 operadores", 2508],
];

const enteros = (t) => (t.replace(/\d+\.\.\d+/g, "").match(/(?<![A-Za-z])-?\d+/g) ?? []).map(Number);
const logicos = (t) => t.match(/true|false/g).map((v) => v === "true");

export function leerDzn(texto) {
  const limpio = texto.split("\n").filter((l) => !l.trimStart().startsWith("%")).join("\n");
  const d = Object.fromEntries([...limpio.matchAll(/(\w+)\s*=\s*([^;]*);/g)].map((m) => [m[1], m[2]]));
  const C = Number(d.C), bi = enteros(d.BI), req = enteros(d.Req), ap = enteros(d.AP);
  const pide = logicos(d.enOPi), presente = logicos(d.enOPp);
  return {
    C, sep: Number(d.SepEntrada), tope: Number(d.TopeEntrada), R: Number(d.R),
    sinSep: logicos(d.noSeparacion)[0], sinTope: logicos(d.noTope)[0], noMantener: logicos(d.noMantener)[0],
    pesos: [Number(d.peso1), Number(d.peso2), Number(d.peso3)],
    motor: Number(d.motor), estrategia: Number(d.estrategia),
    ops: enteros(d.opId).map((id, k) => ({
      id, pide: pide[k], presente: presente[k], req: req[k], ap: ap[k], fila: bi.slice(k * C, (k + 1) * C),
    })),
    cp: enteros(d.CP), ci: enteros(d.CI), cr: enteros(d.CR),
  };
}

export function generarDzn(i) {
  const lista = (v) => `[${v.join(", ")}]`;
  return [
    `C = ${i.C};`, `nOp = ${i.ops.length};`, `opId = ${lista(i.ops.map((o) => o.id))};`,
    `enOPi = ${lista(i.ops.map((o) => o.pide))};`, `enOPp = ${lista(i.ops.map((o) => o.presente))};`,
    `Req = ${lista(i.ops.map((o) => o.req))};`, `AP = ${lista(i.ops.map((o) => o.ap))};`,
    `BI = array2d(1..${i.ops.length}, 1..${i.C}, ${lista(i.ops.flatMap((o) => o.fila))});`,
    `CP = ${lista(i.cp)};`, `CI = ${lista(i.ci)};`, `CR = ${lista(i.cr)};`,
    `SepEntrada = ${i.sep};`, `TopeEntrada = ${i.tope};`, `R = ${i.R};`,
    `noSeparacion = ${i.sinSep};`, `noTope = ${i.sinTope};`, `noMantener = ${i.noMantener};`,
    ...i.pesos.map((p, k) => `peso${k + 1} = ${p};`), `motor = ${i.motor};`, `estrategia = ${i.estrategia};`,
  ].join("\n");
}

const suma = (v) => v.reduce((a, b) => a + b, 0);
export const separacion = (i) => (i.sinSep || i.R > 1 ? 0 : i.sep);

/** Costos de la asignación x (una fila por operador) y los canales que explican cada uno. */
export function costos(i, x) {
  const sep = separacion(i);
  let cambios = 0;
  i.ops.forEach((o, k) => {
    if (o.pide) for (let c = 0; c < i.C; c++) cambios += c < i.C - 1 ? x[k][c] !== x[k][c + 1] : x[k][c];
  });
  let mayor = [0, 0], inicio = 0;
  for (let c = 0; c <= i.C; c++) {
    if (c < i.C && !i.cp[c] && x.every((f) => !f[c])) continue;
    if (c - inicio > mayor[1] - mayor[0]) mayor = [inicio, c];
    inicio = c + 1;
  }
  const guardas = new Set();
  for (const f of x) for (let c = 0; c < i.C - 1; c++) {
    if (f[c] && !f[c + 1]) for (let j = c + 1; j < Math.min(i.C, c + 1 + sep); j++) guardas.add(j);
    if (!f[c] && f[c + 1]) for (let j = Math.max(0, c + 1 - sep); j <= c && sep; j++) guardas.add(j);
  }
  const partes = [Math.floor((cambios + 1) / 2), i.C - (mayor[1] - mayor[0]), guardas.size];
  return { partes, total: suma(partes.map((p, k) => p * i.pesos[k])), libre: mayor, guardas };
}

/** Cota inferior demostrada en Lean, o null si la instancia no cumple sus hipótesis. */
export function cota(i) {
  const n = i.ops.length, k = suma(i.ops.map((o) => o.req));
  const aplica = n >= 2 && i.ops.every((o) => o.pide && !o.presente && o.req >= 1) && i.sep === 1 && i.R === 1
    && !i.sinSep && !i.sinTope && i.motor === 2 && i.pesos.every((p) => p === 33)
    && !suma([...i.cp, ...i.ci, ...i.cr]) && i.C >= k + n;
  return aplica ? 33 * (k + 3 * n - 2) : null;
}

/** Dos cadenas pegadas a los extremos de la banda: alcanzan la cota. */
export function construccion(i) {
  let izquierda = 0, derecha = i.C;
  return i.ops.map((o, pos) => {
    const fila = Array(i.C).fill(0);
    if (pos < Math.floor(i.ops.length / 2)) {
      fila.fill(1, izquierda, izquierda + o.req);
      izquierda += o.req + 1;
    } else {
      fila.fill(1, derecha - o.req, derecha);
      derecha -= o.req + 1;
    }
    return fila;
  });
}

/** Motivo evidente por el que no hay asignación posible, o null. */
export function motivo(i) {
  const total = (o) => (o.pide ? o.req : 0) + (o.presente ? suma(o.fila) : 0);
  const pasado = i.sinTope ? null : i.ops.find((o) => o.pide && total(o) + o.ap > i.tope);
  if (pasado) return `el operador ${pasado.id} quedaría con ${total(pasado) + pasado.ap} canales y el tope es ${i.tope}`;
  const demanda = suma(i.ops.map(total)), cabe = suma(i.cp.map((v) => i.R - v));
  return demanda > cabe ? `se piden ${demanda} canales y la banda admite ${cabe}` : null;
}

/** "3, 5-8" a una lista de 0 y 1 de largo C, y al revés. */
export function leerCanales(texto, C) {
  const marcas = Array(C).fill(0);
  for (const parte of texto.split(",").map((p) => p.trim()).filter(Boolean)) {
    const m = /^(\d+)(?:\s*-\s*(\d+))?$/.exec(parte);
    const a = Number(m?.[1]), b = Number(m?.[2] ?? m?.[1]);
    if (!m || a < 1 || b > C || a > b) throw new Error(`"${parte}" no es un canal entre 1 y ${C}`);
    marcas.fill(1, a - 1, b);
  }
  return marcas;
}
export function escribirCanales(marcas) {
  const tramos = [];
  marcas.forEach((v, c) => {
    if (v && marcas[c - 1]) tramos.at(-1)[1] = c + 1;
    else if (v) tramos.push([c + 1, c + 1]);
  });
  return tramos.map(([a, b]) => (a === b ? `${a}` : `${a}-${b}`)).join(", ");
}
