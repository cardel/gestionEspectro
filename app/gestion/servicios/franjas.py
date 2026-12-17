"""Datos para dibujar la asignación de un rango como una franja de canales."""

from __future__ import annotations

from .instancia import Instancia


# Colores de operador: ninguno se parece al blanco de libre, al ámbar de reservado, al rojo de
# inutilizable ni al gris de las subdivisiones. Los primeros doce son muy distintos entre sí.
PALETA = [
    "#0072B2", "#009E73", "#6A3D9A", "#CC79A7", "#56B4E9", "#8C564B",
    "#0B3D2E", "#1B2A8A", "#00A5A8", "#9467BD", "#4C9A2A", "#B5379B",
]


def color(indice: int) -> str:
    if indice < len(PALETA):
        return PALETA[indice]
    k = indice - len(PALETA)
    # Tonos entre 100 y 330 grados: fuera del rojo (340 a 20) y del ámbar (30 a 60).
    return f"hsl({100 + (k * 53) % 230}, 60%, {32 if k % 2 == 0 else 52}%)"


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
