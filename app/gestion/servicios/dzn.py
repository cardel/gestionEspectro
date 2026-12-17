"""Generador de datos .dzn para solver/asignacion.mzn."""

from __future__ import annotations

from .instancia import Instancia, Opciones


def _bool(valor: bool) -> str:
    return "true" if valor else "false"


def _lista(valores) -> str:
    return "[" + ", ".join(str(int(v)) for v in valores) + "]"


def generar(inst: Instancia, opciones: Opciones) -> str:
    ops = inst.operadores
    n = len(ops)
    c = inst.canales
    filas = [inst.fila_actual(o) for o in ops]
    bi = ", ".join(str(int(b)) for fila in filas for b in fila)
    lineas = [
        f"C = {c};",
        f"nOp = {n};",
        f"opId = {_lista(ops)};",
        "enOPi = [" + ", ".join(_bool(o in inst.requerimientos) for o in ops) + "];",
        "enOPp = [" + ", ".join(_bool(o in inst.presentes) for o in ops) + "];",
        f"Req = {_lista(inst.requerimientos.get(o, 0) for o in ops)};",
        f"AP = {_lista(inst.maximo_subdivisiones.get(o, 0) for o in ops)};",
        f"BI = array2d(1..{n}, 1..{c}, [{bi}]);",
        f"CP = {_lista(inst.en_subdivisiones)};",
        f"CI = {_lista(inst.inutilizables)};",
        f"CR = {_lista(inst.reservados)};",
        f"SepEntrada = {int(inst.separacion)};",
        f"TopeEntrada = {int(inst.tope)};",
        f"R = {int(opciones.operadores_por_canal)};",
        f"noSeparacion = {_bool(opciones.sin_separacion)};",
        f"noTope = {_bool(opciones.sin_tope)};",
        f"noMantener = {_bool(opciones.no_mantener)};",
        f"peso1 = {int(opciones.peso_bloques)};",
        f"peso2 = {int(opciones.peso_bloque_libre)};",
        f"peso3 = {int(opciones.peso_inutilizados)};",
        f"motor = {int(opciones.motor)};",
        f"estrategia = {int(opciones.estrategia)};",
    ]
    return "\n".join(lineas) + "\n"
