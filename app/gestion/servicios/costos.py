"""Costos (4.9) a (4.12) y restricciones (4.1) a (4.8), en Python, para revisar soluciones."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .instancia import Instancia, Opciones


@dataclass(frozen=True)
class Costos:
    bloques: int
    dif_bloque_libre: int
    inutilizados: int
    total: int

    def a_dict(self) -> dict:
        return asdict(self)


def separacion_efectiva(inst: Instancia, opciones: Opciones) -> int:
    if opciones.sin_separacion or opciones.operadores_por_canal > 1:
        return 0
    return inst.separacion


def tope_efectivo(inst: Instancia, opciones: Opciones) -> int:
    return inst.canales if opciones.sin_tope else inst.tope


def calcular(inst: Instancia, opciones: Opciones, x: dict[int, list[int]]) -> Costos:
    c = inst.canales
    sep = separacion_efectiva(inst, opciones)

    cambios = sum(
        sum(1 for j in range(c - 1) if x[o][j] != x[o][j + 1]) + x[o][c - 1]
        for o in inst.solicitantes
    )
    bloques = (cambios + 1) // 2

    filas = [x[o] for o in inst.operadores]
    mayor = actual = 0
    for j in range(c):
        if sum(f[j] for f in filas) + inst.en_subdivisiones[j] < 1:
            actual += 1
            mayor = max(mayor, actual)
        else:
            actual = 0
    dif = c - mayor

    marcados: set[int] = set()
    if sep > 0:
        for fila in filas:
            for j in range(c - 1):
                if fila[j] == 1 and fila[j + 1] == 0:
                    marcados.update(range(j + 1, min(c, j + 1 + sep)))
                if fila[j] == 0 and fila[j + 1] == 1:
                    marcados.update(range(max(0, j + 1 - sep), j + 1))
    inutil = len(marcados)

    total = (
        bloques * opciones.peso_bloques
        + dif * opciones.peso_bloque_libre
        + inutil * opciones.peso_inutilizados
    )
    return Costos(bloques, dif, inutil, total)


def violaciones(inst: Instancia, opciones: Opciones, x: dict[int, list[int]]) -> list[str]:
    c = inst.canales
    sep = separacion_efectiva(inst, opciones)
    tope = tope_efectivo(inst, opciones)
    ops = inst.operadores
    malas: list[str] = []
    for o in ops:
        actual = inst.fila_actual(o)
        pide = o in inst.requerimientos
        presente = o in inst.presentes
        if presente and not pide and x[o] != actual:
            malas.append(f"(4.2) el operador {o} cambia su asignacion")
        if pide and presente and not opciones.no_mantener:
            if any(a and not v for a, v in zip(actual, x[o])):
                malas.append(f"(4.1) el operador {o} pierde canales")
        if pide:
            esperado = inst.requerimientos[o] + (sum(actual) if presente else 0)
            if sum(x[o]) != esperado:
                malas.append(f"(4.5/4.6) el operador {o} recibe {sum(x[o])} canales y debia recibir {esperado}")
            if sum(x[o]) + inst.maximo_subdivisiones.get(o, 0) > tope:
                malas.append(f"(4.8) el operador {o} supera el tope")
    for j in range(c):
        if sum(x[o][j] for o in ops) + inst.en_subdivisiones[j] > opciones.operadores_por_canal:
            malas.append(f"(4.3) el canal {j + 1} excede su capacidad")
        if inst.reservados[j] + inst.inutilizables[j] >= 1 and any(x[o][j] for o in inst.solicitantes):
            malas.append(f"(4.4) el canal {j + 1} es reservado o inutilizable")
    for o in inst.solicitantes:
        for p in ops:
            if p == o:
                continue
            for j in range(c):
                if not x[o][j]:
                    continue
                for s in range(1, sep + 1):
                    for k in (j - s, j + s):
                        if 0 <= k < c and x[p][k]:
                            malas.append(f"(4.7) separacion entre {o} y {p} en el canal {j + 1}")
    return malas
