"""Enumeracion exhaustiva de instancias pequenas para contrastar el modelo MiniZinc."""

from itertools import combinations, product

from gestion.servicios import costos
from gestion.servicios.instancia import Instancia, Opciones


def filas_con(c: int, n: int):
    for unos in combinations(range(c), n):
        yield [1 if j in unos else 0 for j in range(c)]


def factibles(inst: Instancia, opciones: Opciones) -> list[tuple[costos.Costos, dict]]:
    c = inst.canales
    fijos = {o: inst.fila_actual(o) for o in inst.operadores if o not in inst.requerimientos}
    opciones_por_operador = []
    for o in inst.solicitantes:
        extra = sum(inst.fila_actual(o)) if o in inst.presentes else 0
        opciones_por_operador.append(list(filas_con(c, inst.requerimientos[o] + extra)))
    resultado = []
    for combinacion in product(*opciones_por_operador):
        x = dict(fijos)
        x.update(zip(inst.solicitantes, combinacion))
        if not costos.violaciones(inst, opciones, x):
            resultado.append((costos.calcular(inst, opciones, x), x))
    return resultado
