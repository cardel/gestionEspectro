"""Soluciones de ejemplo: instancias de solver/data y la tabla del trabajo de grado que reproducen."""

from __future__ import annotations

import re
from pathlib import Path

from .instancia import DEPARTAMENTAL, Instancia, Opciones

DIRECTORIO_DATOS = Path(__file__).resolve().parents[3] / "solver" / "data"

COTA_E10 = (
    "Las tablas 9.14 y 9.15 repiten fila por fila la 9.16 (E11) y el costo 2508 de E10 queda por debajo "
    "de la cota 2838, así que no puede venir de una corrida sobre E10: es un error de copia del documento."
)

COTA_E9 = (
    "La tabla 9.14 repite fila por fila la 9.16 (E11), con los mismos nodos y el mismo costo 2508, que es el de E11: "
    "es un error de copia del documento. En esta aplicación E9 llega a 2112, que es su cota inferior."
)

# clave: nombre del archivo sin extensión. costo_tesis es el mejor costo (Mc) que reporta el documento;
# optimo_tesis es False solo donde el documento marca la corrida como no óptima.
EJEMPLOS: list[dict] = [
    {"clave": "entrada1", "nombre": "entrada1 del repositorio de 2012 (10 canales)", "tabla": "Sin tabla; entrada1.xml de 2012",
     "costo_tesis": None, "optimo_tesis": None,
     "nota": "El documento no la reporta. El código de 2012 llegaba a un óptimo de 402; con (4.9) sumada sobre OPi, como dice el documento, el óptimo es 369."},
    {"clave": "tg-e1", "nombre": "E1: 53 canales, 3 operadores con 2 canales", "tabla": "Tabla 9.2",
     "costo_tesis": 429, "optimo_tesis": False, "nota": "La tesis no prueba la optimalidad en 3 s; MiniZinc la prueba en menos de un segundo."},
    {"clave": "tg-e2", "nombre": "E2: 53 canales, 3 operadores con 10 canales", "tabla": "Tabla 9.18",
     "costo_tesis": 1650, "optimo_tesis": False, "nota": "El costo obtenido iguala la cota inferior para banda vacía (1221)."},
    {"clave": "tg-e7", "nombre": "E7: 480 canales, 2 operadores con 8 canales", "tabla": "Tabla 9.3",
     "costo_tesis": 693, "optimo_tesis": False, "nota": "660 es la cota inferior, así que es óptimo aunque el solver no agote la búsqueda."},
    {"clave": "tg-e8", "nombre": "E8: 480 canales, 4 operadores con 8 canales", "tabla": "Tabla 9.13",
     "costo_tesis": 1419, "optimo_tesis": False, "nota": "1386 es la cota inferior."},
    {"clave": "tg-e9", "nombre": "E9: 480 canales, 6 operadores con 8 canales", "tabla": "Tabla 9.14",
     "costo_tesis": 2508, "optimo_tesis": False, "cifra_dudosa": True, "nota": COTA_E9},
    {"clave": "tg-e10", "nombre": "E10: 480 canales, 8 operadores con 8 canales", "tabla": "Tabla 9.15",
     "costo_tesis": 2508, "optimo_tesis": False, "cifra_dudosa": True, "nota": COTA_E10},
    {"clave": "tg-e11", "nombre": "E11: 480 canales, 10 operadores", "tabla": "Tablas 9.4 y 9.16",
     "costo_tesis": 2508, "optimo_tesis": False, "nota": "2508 es la cota inferior."},
    {"clave": "tg-e12", "nombre": "E12: 480 canales, 20 operadores", "tabla": "Tabla 9.19",
     "costo_tesis": 5709, "optimo_tesis": False, "nota": "5676 es la cota inferior; Chuffed y CP-SAT llegan a 5709 en 20 s."},
    {"clave": "tg-f1", "nombre": "F1: 3 operadores con 13 canales, no cumple tope", "tabla": "Tabla 9.1",
     "costo_tesis": None, "sin_soluciones": True, "nota": "La tesis la presenta como entrada que no cumple los requerimientos; el modelo la declara infactible por la restricción implícita de tope."},
    {"clave": "tg-f1-it1", "nombre": "F1, iteración 1: sin separación ni tope", "tabla": "Tabla 9.29",
     "costo_tesis": 1386, "optimo_tesis": None, "iteracion": 1, "nota": "1386 es el mínimo posible: 3 bloques, 39 canales ocupados y Cost3 = 0."},
    {"clave": "tg-f1-it2", "nombre": "F1, iteración 2: sin tope, R = 2", "tabla": "Tabla 9.29",
     "costo_tesis": 1452, "optimo_tesis": False, "iteracion": 2, "nota": "El costo obtenido cambia según el tiempo concedido al solver."},
    {"clave": "tg-f2-it1", "nombre": "F2, iteración 1: sin separación ni tope", "tabla": "Tabla 9.30",
     "costo_tesis": None, "sin_soluciones": True, "iteracion": 1, "nota": "La tesis reporta Ns = 0."},
    {"clave": "tg-f2-it2", "nombre": "F2, iteración 2: sin tope, R = 2", "tabla": "Tabla 9.30",
     "costo_tesis": 1155, "optimo_tesis": False, "iteracion": 2, "nota": "La tesis reporta S1 = 1155 y SG1 = 1188."},
    {"clave": "tg-f3-it1", "nombre": "F3, iteración 1: sin separación ni tope", "tabla": "Tabla 9.31",
     "costo_tesis": None, "sin_soluciones": True, "iteracion": 1, "nota": "La tesis reporta Ns = 0."},
    {"clave": "tg-f3-it2", "nombre": "F3, iteración 2: sin tope, R = 2", "tabla": "Tabla 9.31",
     "costo_tesis": 1452, "optimo_tesis": False, "iteracion": 2, "nota": "La tesis reporta S1 = 1452 y SG1 = 1485."},
]
LUGARES = {"entrada1": {"tipo_lugar": DEPARTAMENTAL, "id_lugar": 13, "banda": 2, "rango": 3}}
GENETICO = {
    "clave": "genetico-entrada1", "nombre": "Genético sobre entrada1", "tabla": "Tablas 9.32 a 9.37 (genético)",
    "costo_tesis": None, "optimo_tesis": None,
    "nota": "Las tablas del genético reportan corridas estocásticas sobre otras entradas y ninguna se marca óptima. Aquí se compara con el óptimo del modelo sobre entrada1, 369.",
}
TOTAL = len(EJEMPLOS) + 1


def _numeros(texto: str) -> list[int]:
    return [int(v) for v in re.findall(r"(?<![A-Za-z])-?\d+", re.sub(r"\d+\.\.\d+", "", texto))]


def leer_dzn(ruta: Path) -> dict[str, str]:
    texto = "\n".join(l for l in Path(ruta).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"(\w+)\s*=\s*(.*?);", texto, re.S)}


def instancia_y_opciones(ruta: Path, lugar: dict | None = None, tiempo_ms: int = 20000, soluciones: int = 5) -> tuple[Instancia, Opciones]:
    d = leer_dzn(ruta)
    c = int(d["C"])
    ids = _numeros(d["opId"])
    en_i = re.findall(r"true|false", d["enOPi"])
    en_p = re.findall(r"true|false", d["enOPp"])
    req, ap, bi = _numeros(d["Req"]), _numeros(d["AP"]), _numeros(d["BI"])
    filas = {o: bi[k * c:(k + 1) * c] for k, o in enumerate(ids)}
    inst = Instancia(
        canales=c, separacion=int(d["SepEntrada"]), tope=int(d["TopeEntrada"]),
        presentes=[o for o, p in zip(ids, en_p) if p == "true"],
        requerimientos={o: r for o, r, i in zip(ids, req, en_i) if i == "true"},
        asignacion_actual={o: filas[o] for o, p in zip(ids, en_p) if p == "true"},
        en_subdivisiones=_numeros(d["CP"]), reservados=_numeros(d["CR"]), inutilizables=_numeros(d["CI"]),
        maximo_subdivisiones={o: a for o, a in zip(ids, ap) if a},
        **(lugar or {}),
    )
    opciones = Opciones(
        motor=int(d["motor"]), estrategia=int(d["estrategia"]),
        peso_bloques=int(d["peso1"]), peso_bloque_libre=int(d["peso2"]), peso_inutilizados=int(d["peso3"]),
        operadores_por_canal=int(d["R"]), sin_separacion=d["noSeparacion"] == "true",
        sin_tope=d["noTope"] == "true", no_mantener=d["noMantener"] == "true",
        tiempo_ms=tiempo_ms, soluciones=soluciones,
    )
    return inst, opciones


def referencia(ejemplo: dict) -> dict:
    return {k: ejemplo[k] for k in ("clave", "tabla", "costo_tesis", "nota") } | {
        "descripcion": ejemplo["nombre"],
        "optimo_tesis": ejemplo.get("optimo_tesis"),
        "sin_soluciones": ejemplo.get("sin_soluciones", False),
        "cifra_dudosa": ejemplo.get("cifra_dudosa", False),
    }


def cota_banda_vacia(inst: Instancia, opciones: Opciones) -> int | None:
    """Cota inferior de CostT de docs/validacion.md, si la instancia cumple sus hipótesis."""
    n, k = len(inst.requerimientos), sum(inst.requerimientos.values())
    pesos = (opciones.peso_bloques, opciones.peso_bloque_libre, opciones.peso_inutilizados)
    if (inst.presentes or n < 2 or inst.separacion != 1 or opciones.operadores_por_canal != 1 or pesos != (33, 33, 33)
            or opciones.sin_separacion or opciones.sin_tope or min(inst.requerimientos.values()) < 1
            or any(inst.reservados) or any(inst.inutilizables) or any(inst.en_subdivisiones) or inst.canales < k + n):
        return None
    return 33 * (k + 3 * n - 2)


def construccion_banda_vacia(inst: Instancia, opciones: Opciones) -> dict[int, list[int]] | None:
    """Asignación de dos cadenas pegadas a los extremos (docs/validacion.md), si hay cota."""
    if cota_banda_vacia(inst, opciones) is None:
        return None
    operadores = list(inst.requerimientos)
    x = {o: [0] * inst.canales for o in operadores}
    mitad = len(operadores) // 2
    izquierda, derecha = 0, inst.canales
    for pos, o in enumerate(operadores, start=1):
        k = inst.requerimientos[o]
        if pos <= mitad:
            x[o][izquierda:izquierda + k] = [1] * k
            izquierda += k + 1
        else:
            x[o][derecha - k:derecha] = [1] * k
            derecha -= k + 1
    return x


def solucion_por_construccion(inst: Instancia, opciones: Opciones) -> tuple[dict | None, str]:
    """Solución de la construcción con los costos de la app, o None y el motivo si no sirve."""
    from . import costos

    cota, x = cota_banda_vacia(inst, opciones), construccion_banda_vacia(inst, opciones)
    if x is None:
        return None, "la instancia no cumple las hipótesis de la cota"
    malas = costos.violaciones(inst, opciones, x)
    if malas:
        return None, "la construcción viola " + "; ".join(malas[:3])
    c = costos.calcular(inst, opciones, x)
    if c.total != cota:
        return None, f"la construcción cuesta {c.total} y la cota es {cota}"
    ordenados = {str(o): x[o] for o in inst.operadores}
    return {"costos": c.a_dict(), "asignacion": ordenados, "origen": "construccion"}, ""
