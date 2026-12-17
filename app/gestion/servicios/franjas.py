"""Datos para dibujar la asignación de un rango como una franja de canales."""

from __future__ import annotations

from .instancia import Instancia


def color(indice: int) -> str:
    return f"hsl({(210 + indice * 137) % 360}, 62%, 45%)"


def franja(inst: Instancia, asignacion: dict) -> dict:
    operadores = [str(o) for o in asignacion]
    colores = {o: color(k) for k, o in enumerate(operadores)}
    canales = []
    for c in range(inst.canales):
        presentes = [o for o in operadores if asignacion[o][c]]
        if presentes:
            clase, fondo = "ocupado", colores[presentes[0]]
        elif inst.en_subdivisiones[c]:
            clase, fondo = "subdivision", ""
        else:
            clase, fondo = "libre", ""
        marcas = []
        if inst.reservados[c]:
            marcas.append("reservado")
        if inst.inutilizables[c]:
            marcas.append("inutilizable")
        canales.append({
            "numero": c + 1,
            "clase": clase,
            "color": fondo,
            "compartido": len(presentes) > 1,
            "marcas": marcas,
            "titulo": f"Canal {c + 1}: " + (", ".join(f"operador {o}" for o in presentes) or clase)
            + ("".join(f", {m}" for m in marcas)),
        })
    leyenda = [{"operador": o, "color": colores[o], "canales": sum(asignacion[o])} for o in operadores]
    return {"canales": canales, "leyenda": leyenda}
