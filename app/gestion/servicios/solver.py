"""Ejecución del modelo MiniZinc (aplicativo por programación por restricciones)."""

from __future__ import annotations

import os
import time
from datetime import timedelta
from pathlib import Path

import minizinc

from . import costos
from .dzn import generar
from .instancia import Instancia, Opciones

DIRECTORIO_MODELO = Path(os.environ.get("SOLVER_DIR", Path(__file__).resolve().parents[3] / "solver"))
SOLVERS = ("gecode", "chuffed", "cp-sat")


class ErrorSolver(RuntimeError):
    pass


def _numero(estadisticas: dict, *llaves: str):
    for llave in llaves:
        if llave in estadisticas:
            valor = estadisticas[llave]
            return valor.total_seconds() * 1000 if isinstance(valor, timedelta) else valor
    return None


def resolver(
    inst: Instancia,
    opciones: Opciones,
    solver: str = "gecode",
    directorio_modelo: Path | None = None,
) -> dict:
    if solver not in SOLVERS:
        raise ErrorSolver(f"Solver no admitido: {solver}")
    directorio = Path(directorio_modelo or DIRECTORIO_MODELO)
    archivo = "satisfacer.mzn" if opciones.motor == 1 else "optimizar.mzn"
    modelo = minizinc.Model(directorio / archivo)
    modelo.add_string(generar(inst, opciones))
    try:
        motor = minizinc.Solver.lookup(solver)
    except LookupError as exc:
        raise ErrorSolver(f"MiniZinc no encuentra el solver {solver}") from exc
    instancia = minizinc.Instance(motor, modelo)
    limite = timedelta(milliseconds=opciones.tiempo_ms)

    inicio = time.monotonic()
    try:
        if opciones.motor == 1:
            resultado = instancia.solve(time_limit=limite, nr_solutions=opciones.soluciones)
        else:
            resultado = instancia.solve(time_limit=limite, intermediate_solutions=True)
    except minizinc.MiniZincError as exc:
        raise ErrorSolver(str(exc)) from exc
    transcurrido = round((time.monotonic() - inicio) * 1000)

    encontradas = resultado.solution or []
    if not isinstance(encontradas, list):
        encontradas = [encontradas]
    if opciones.motor != 1:
        encontradas = encontradas[-opciones.soluciones:]

    ops = inst.operadores
    soluciones = []
    for sol in encontradas:
        x = {o: [int(v) for v in fila] for o, fila in zip(ops, sol.BO)}
        c = costos.calcular(inst, opciones, x)
        soluciones.append({"costos": c.a_dict(), "asignacion": {str(o): x[o] for o in ops}})
    soluciones.sort(key=lambda s: s["costos"]["total"])

    estado = resultado.status
    optima = estado in (minizinc.Status.OPTIMAL_SOLUTION, minizinc.Status.ALL_SOLUTIONS)
    if opciones.motor == 1 and estado == minizinc.Status.SATISFIED and len(encontradas) < opciones.soluciones:
        optima = False
    est = resultado.statistics or {}
    cabecera = {
        "geograficAssignationType": inst.tipo_lugar,
        "geograficAssignationID": inst.id_lugar,
        "frequencyBand": inst.banda,
        "frequencyRank": inst.rango,
        "channelsNumber": inst.canales,
        "operatorsNumber": len(ops),
        "channelSeparation": costos.separacion_efectiva(inst, opciones),
        "numberOperatorPerChannel": opciones.operadores_por_canal,
        "considerTop": str(not opciones.sin_tope).lower(),
        "staticAssignation": str(not opciones.no_mantener).lower(),
        "considerSeparation": str(not opciones.sin_separacion).lower(),
        "numSolutions": len(soluciones),
        "spacesCreated": _numero(est, "nodes"),
        "spacesSucceeded": _numero(est, "nSolutions", "solutions"),
        "FDVariables": _numero(est, "variables"),
        "propagators": _numero(est, "propagators"),
        "memoryUsage": _numero(est, "peakMem"),
        "executionTime": transcurrido,
    }
    return {
        "estado": str(estado.name),
        "optima": optima,
        "solver": solver,
        "cabecera": cabecera,
        "soluciones": soluciones,
        "objetivo": encontradas[-1].objective if encontradas and opciones.motor != 1 else None,
    }
