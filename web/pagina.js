import * as MiniZinc from "./minizinc/minizinc.mjs";
import { EJEMPLOS, construccion, costos, cota, escribirCanales, generarDzn, leerCanales, leerDzn, motivo } from "./modelo.js";

const $ = (id) => document.getElementById(id);
const CAMPOS = ["canales", "separacion", "tope", "porCanal", "solicitudes", "reservados", "peso1", "peso2", "peso3"];
const COLORES = ["#0072B2", "#009E73", "#6A3D9A", "#CC79A7", "#56B4E9", "#8C564B", "#0B3D2E", "#1B2A8A", "#00A5A8", "#9467BD", "#4C9A2A", "#B5379B"];
const CLAROS = new Set(["#CC79A7", "#56B4E9", "#00A5A8", "#009E73"]);
const num = (x, d = 0) => x.toLocaleString("es-CO", { minimumFractionDigits: d, maximumFractionDigits: d });
const bajar = async (ruta) => {
  const r = await fetch(ruta);
  if (!r.ok) throw new Error(`no se encontró ${ruta}`);
  return r.text();
};

let inst = null; // la que está en pantalla
let x = null; // asignación en pantalla, una fila por operador
let delMotor = null;
let corrida = null;
let turno = 0; // cambia con cada ejemplo: descarta el que llegue tarde
let fuentes = null;
const listo = MiniZinc.init({ numWorkers: 1 });
listo.catch(() => {});

function decir(texto, clase = "") {
  $("estado").textContent = texto;
  $("estado").className = clase;
}

function llenar() {
  const valores = [inst.C, inst.sep, inst.tope, inst.R, inst.ops.filter((o) => o.pide).map((o) => o.req).join(", "),
    escribirCanales(inst.cr), ...inst.pesos];
  CAMPOS.forEach((id, k) => { $(id).value = valores[k]; });
  $("sinSeparacion").checked = inst.sinSep;
  $("sinTope").checked = inst.sinTope;
}

function entero(id, min, max) {
  const v = Number($(id).value);
  if ($(id).value.trim() === "" || !Number.isInteger(v) || v < min || v > max) {
    throw new Error(`${$(id).closest("label").firstChild.textContent.trim()}: escribe un entero entre ${min} y ${max}`);
  }
  return v;
}

/** Instancia con lo que dice el formulario. Los operadores que ya tenían canales los conservan. */
function leer() {
  const C = entero("canales", 2, 480);
  const partes = $("solicitudes").value.split(",").map((p) => p.trim()).filter(Boolean);
  const pedidos = partes.map(Number);
  if (!pedidos.length || pedidos.length > 12 || pedidos.some((p) => !Number.isInteger(p) || p < 1 || p > C)) {
    throw new Error(`Canales que pide cada operador: escribe de 1 a 12 enteros entre 1 y ${C}, separados por comas`);
  }
  const ajustar = (v) => Array.from({ length: C }, (_, c) => v[c] ?? 0);
  const antes = inst.ops.filter((o) => o.pide);
  let libre = Math.max(0, ...inst.ops.map((o) => o.id));
  const piden = pedidos.map((req, k) => (antes[k]
    ? { ...antes[k], req, fila: ajustar(antes[k].fila) }
    : { id: ++libre, pide: true, presente: false, req, ap: 0, fila: ajustar([]) }));
  const quedan = [...antes.slice(pedidos.length), ...inst.ops.filter((o) => !o.pide)].filter((o) => o.presente)
    .map((o) => ({ ...o, pide: false, req: 0, fila: ajustar(o.fila) }));
  return {
    ...inst, C, sep: entero("separacion", 0, 10), tope: entero("tope", 1, 480), R: entero("porCanal", 1, 5),
    pesos: ["peso1", "peso2", "peso3"].map((p) => entero(p, 0, 100)),
    sinSep: $("sinSeparacion").checked, sinTope: $("sinTope").checked,
    ops: [...piden, ...quedan], cp: ajustar(inst.cp), ci: ajustar(inst.ci), cr: leerCanales($("reservados").value, C),
  };
}

function parar() {
  if (!corrida) return;
  clearTimeout(corrida.reloj);
  const { orden } = corrida;
  corrida = null;
  orden.cancel();
  $("resolver").textContent = "Asignar canales";
}

function terminar(texto, clase) {
  parar();
  decir(texto, clase);
  pintar();
}

async function resolver() {
  parar();
  const mio = turno;
  try {
    inst = leer();
  } catch (e) {
    return decir(`${e.message}.`, "error");
  }
  x = delMotor = null;
  pintar();
  try {
    decir(fuentes ? "Buscando la primera asignación…" : "Cargando MiniZinc. La primera vez descarga unos 6 MB.");
    fuentes ??= await Promise.all(["optimizar.mzn", "asignacion.mzn"].map((f) => bajar(`solver/${f}`)));
    await listo;
  } catch (e) {
    return decir(`No se pudo cargar el modelo: ${e.message}.`, "error");
  }
  if (mio !== turno || corrida) return;
  const modelo = new MiniZinc.Model();
  modelo.addFile("optimizar.mzn", fuentes[0]);
  modelo.addFile("asignacion.mzn", fuentes[1], false);
  modelo.addFile("datos.dzn", generarDzn(inst));
  const segundos = Number($("limite").value), inicio = performance.now();
  const orden = modelo.solve({ options: { solver: "gecode", "intermediate-solutions": true } });
  const esta = { orden, reloj: 0 };
  corrida = esta;
  $("resolver").textContent = "Detener";
  const vigente = () => corrida === esta;
  const pasado = () => num((performance.now() - inicio) / 1000, 1);
  esta.reloj = setTimeout(() => {
    if (!vigente()) return;
    terminar(x ? `Se cumplieron los ${segundos} s. Se muestra la mejor asignación encontrada.`
      : `En ${segundos} s no apareció ninguna asignación. Prueba con más tiempo o con menos canales.`, x ? "" : "error");
  }, segundos * 1000);
  orden.on("solution", (s) => {
    if (!vigente()) return;
    const filas = [...s.output.default.matchAll(/operador \d+: ([01]+)/g)].map((m) => [...m[1]].map(Number));
    const suCosto = Number(/costT=(\d+)/.exec(s.output.default)[1]);
    if (costos(inst, filas).total !== suCosto) return terminar("El costo del modelo y el de la página no coinciden.", "error");
    x = delMotor = filas;
    if (suCosto === cota(inst)) return terminar(`Asignación óptima a los ${pasado()} s: iguala la cota inferior.`);
    pintar();
    decir(`Costo ${num(suCosto)} a los ${pasado()} s. Buscando una mejor…`);
  });
  let r;
  try {
    r = await orden;
  } catch (e) {
    if (vigente()) terminar(`MiniZinc se detuvo: ${e.message ?? "error desconocido"}.`, "error");
    return;
  }
  if (!vigente()) return;
  if (r.status === "UNSATISFIABLE") {
    const por = motivo(inst);
    terminar(`Ninguna asignación cumple las restricciones${por ? `: ${por}` : ""}. Relaja alguna y vuelve a intentar.`, "error");
  } else if (r.status === "OPTIMAL_SOLUTION") {
    terminar(`Búsqueda agotada en ${pasado()} s: la asignación es óptima.`);
  } else {
    terminar("MiniZinc terminó sin un resultado.", "error");
  }
}

function fondo(k) {
  return COLORES[k % COLORES.length];
}

function pintar() {
  const filas = x ?? inst.ops.map((o) => (o.presente ? o.fila : Array(inst.C).fill(0)));
  const c = costos(inst, filas);
  const banda = document.createDocumentFragment();
  for (let j = 0; j < inst.C; j++) {
    const celda = document.createElement("span");
    const quienes = inst.ops.map((_, k) => k).filter((k) => filas[k][j]);
    let que = "libre";
    if (quienes.length) {
      const paso = 100 / quienes.length;
      celda.style.background = quienes.length === 1 ? fondo(quienes[0])
        : `linear-gradient(${quienes.map((k, p) => `${fondo(k)} ${p * paso}% ${(p + 1) * paso}%`).join(",")})`;
      if (quienes.length === 1) {
        celda.textContent = inst.ops[quienes[0]].id;
        if (CLAROS.has(fondo(quienes[0]))) celda.classList.add("oscura");
      }
      que = `operador ${quienes.map((k) => inst.ops[k].id).join(" y ")}`;
    } else if (inst.cp[j]) { celda.className = "reservado"; que = "ocupado en una subdivisión"; }
    else if (inst.cr[j] || inst.ci[j]) { celda.className = "reservado"; que = "reservado"; }
    else if (x && c.guardas.has(j)) { celda.className = "guarda"; que = "libre, separa operadores"; }
    else if (x && j >= c.libre[0] && j < c.libre[1]) { celda.className = "mayor"; que = "en el mayor bloque libre"; }
    celda.dataset.canal = j;
    celda.title = `Canal ${j + 1}: ${que}`;
    banda.append(celda);
  }
  $("banda").replaceChildren(banda);
  $("banda").setAttribute("aria-label", `Banda de ${inst.C} canales. ` + inst.ops.map((o, k) => `Operador ${o.id}: ${escribirCanales(filas[k]) || "sin canales"}`).join(". "));
  $("resumen").textContent = x ? `${inst.C} canales, del 1 al ${inst.C}. Toca uno para reservarlo.` : `${inst.C} canales antes de asignar. Toca uno para reservarlo.`;

  $("operadores").replaceChildren(...inst.ops.map((o, k) => {
    const tr = document.createElement("tr");
    const punto = document.createElement("i");
    punto.style.background = fondo(k);
    const celdas = [[punto, `Operador ${o.id}`], [o.pide ? o.req : "0"], [escribirCanales(filas[k]) || "ninguno"]];
    tr.append(...celdas.map((v) => { const td = document.createElement("td"); td.append(...v.map((y) => (y instanceof Node ? y : String(y)))); return td; }));
    return tr;
  }));

  const nombres = ["Bloques asignados", "Canales fuera del mayor bloque libre", "Canales perdidos por separación"];
  $("costos").replaceChildren(...nombres.map((n, k) => [n, x ? num(c.partes[k]) : "", inst.pesos[k], x ? num(c.partes[k] * inst.pesos[k]) : ""])
    .concat([["Costo total", "", "", x ? num(c.total) : ""]]).map((f) => {
      const tr = document.createElement("tr");
      tr.append(...f.map((v) => { const td = document.createElement("td"); td.textContent = v; return td; }));
      return tr;
    }));
  pintarCota(c);
}

function pintarCota(c) {
  const minimo = cota(inst);
  const ejemplo = EJEMPLOS.find(([clave]) => clave === $("ejemplo").value);
  const frases = [];
  if (x && ejemplo?.[2]) frases.push(`La tesis reportó ${num(ejemplo[2])} para esta entrada.`);
  if (x && minimo !== null) {
    frases.push(c.total === minimo ? `${num(minimo)} es el mínimo posible: iguala la cota inferior demostrada en Lean 4.`
      : `El mínimo posible es ${num(minimo)}, según la cota inferior demostrada en Lean 4. Esta asignación está ${num(c.total - minimo)} por encima.`);
  }
  $("cota").textContent = frases.join(" ");
  const mostrando = x && x !== delMotor;
  $("optima").hidden = minimo === null || !x || Boolean(corrida) || (!mostrando && c.total === minimo);
  $("optima").textContent = mostrando ? "Volver a la de MiniZinc" : "Ver una asignación óptima";
}

async function abrir() {
  parar();
  const mio = ++turno, clave = $("ejemplo").value;
  if (!clave) return;
  try {
    const texto = await bajar(`solver/data/${clave}.dzn`);
    if (mio !== turno) return;
    inst = leerDzn(texto);
  } catch (e) {
    if (mio === turno) decir(`No se pudo abrir el ejemplo: ${e.message}.`, "error");
    return;
  }
  llenar();
  await resolver();
}

$("ejemplo").append(...EJEMPLOS.map(([clave, nombre]) => new Option(nombre, clave)), new Option("Instancia propia", ""));
$("ejemplo").value = "tg-e2";
$("ejemplo").addEventListener("change", abrir);
$("formulario").addEventListener("submit", (ev) => {
  ev.preventDefault();
  if (!inst) return;
  if (corrida) terminar(x ? "Búsqueda detenida. Se muestra la mejor asignación encontrada." : "Búsqueda detenida.");
  else resolver();
});
$("formulario").addEventListener("input", (ev) => {
  if (ev.target.id === "ejemplo" || ev.target.id === "limite" || !inst) return;
  $("ejemplo").value = "";
  if (corrida) terminar("");
  decir("Cambiaste la instancia. Pulsa Asignar canales.");
});
$("banda").addEventListener("click", (ev) => {
  const canal = ev.target.dataset.canal;
  if (canal === undefined) return;
  try {
    const marcas = leerCanales($("reservados").value, Number($("canales").value));
    marcas[canal] = 1 - marcas[canal];
    $("reservados").value = escribirCanales(marcas);
    $("ejemplo").value = "";
    resolver();
  } catch (e) {
    decir(`${e.message}.`, "error");
  }
});
$("optima").addEventListener("click", () => {
  x = x === delMotor ? construccion(inst) : delMotor;
  pintar();
});

abrir();
