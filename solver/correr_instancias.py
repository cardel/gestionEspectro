"""Corre cada instancia de solver/data con varios solvers y escribe una tabla Markdown.

Uso: python solver/correr_instancias.py [--tiempo-ms 10000] [--solvers gecode chuffed cp-sat] [--salida docs/resultados.md]
Solo necesita el ejecutable minizinc en el PATH.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import time
from pathlib import Path

DIRECTORIO = Path(__file__).resolve().parent
RAIZ = DIRECTORIO.parent
SALIDA_COSTO = re.compile(r"costT=(-?\d+) cost1=(\d+) cost2=(\d+) cost3=(\d+)")


def descripcion(dzn: Path) -> str:
    primera = dzn.read_text(encoding="utf-8").splitlines()[0]
    return primera.lstrip("% ").strip() if primera.startswith("%") else ""


def correr(dzn: Path, solver: str, tiempo_ms: int) -> dict:
    orden = ["minizinc", "--solver", solver, "--time-limit", str(tiempo_ms), "--intermediate",
             str(DIRECTORIO / "optimizar.mzn"), str(dzn)]
    inicio = time.monotonic()
    proceso = subprocess.run(orden, capture_output=True, text=True, timeout=tiempo_ms / 1000 + 120, check=False)
    segundos = time.monotonic() - inicio
    salida = proceso.stdout
    costos = SALIDA_COSTO.findall(salida)
    if "=====UNSATISFIABLE=====" in salida:
        estado = "infactible"
    elif "==========" in salida:
        estado = "óptimo"
    elif costos:
        estado = "factible"
    elif proceso.returncode != 0:
        estado = "error"
    else:
        estado = "sin solución en el tiempo"
    ultimo = costos[-1] if costos else None
    return {
        "estado": estado,
        "costT": int(ultimo[0]) if ultimo else None,
        "cost1": int(ultimo[1]) if ultimo else None,
        "cost2": int(ultimo[2]) if ultimo else None,
        "cost3": int(ultimo[3]) if ultimo else None,
        "segundos": round(segundos, 2),
        "error": proceso.stderr.strip().splitlines()[-1] if estado == "error" and proceso.stderr.strip() else "",
    }


def disponibles() -> set[str]:
    proceso = subprocess.run(["minizinc", "--solvers-json"], capture_output=True, text=True, check=True)
    ids = set()
    for s in json.loads(proceso.stdout):
        ids.update({s["id"], s["id"].rsplit(".", 1)[-1]})
        ids.update(s.get("tags", []))
    return ids


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tiempo-ms", type=int, default=10000)
    parser.add_argument("--solvers", nargs="+", default=["gecode", "chuffed", "cp-sat"])
    parser.add_argument("--salida", type=Path, default=RAIZ / "docs" / "resultados.md")
    parser.add_argument("--instancias", nargs="*", help="nombres de archivo en solver/data; por defecto todas")
    args = parser.parse_args()

    hay = disponibles()
    solvers = [s for s in args.solvers if s in hay]
    archivos = sorted((DIRECTORIO / "data").glob("*.dzn"))
    if args.instancias:
        archivos = [a for a in archivos if a.stem in args.instancias or a.name in args.instancias]

    filas = []
    for dzn in archivos:
        for solver in solvers:
            r = correr(dzn, solver, args.tiempo_ms)
            print(f"{dzn.stem:12} {solver:8} {r['estado']:12} {r['costT']} {r['segundos']} s", flush=True)
            filas.append((dzn, solver, r))

    version = subprocess.run(["minizinc", "--version"], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    lineas = [
        "# Resultados de las instancias",
        "",
        "Tabla generada por `solver/correr_instancias.py` con el modelo `solver/optimizar.mzn` (motor de mejor costo).",
        f"Fecha: {dt.date.today().isoformat()}. {version}. Límite de tiempo por corrida: {args.tiempo_ms} ms.",
        "Estado: óptimo si el solver agotó la búsqueda, factible si halló soluciones sin probar optimalidad,",
        "infactible si probó que no hay solución. Los tiempos incluyen la compilación del modelo.",
        "",
        "| Instancia | Descripción | Solver | Estado | CostT | Cost1 | Cost2 | Cost3 | Tiempo (s) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for dzn, solver, r in filas:
        valores = [r[k] if r[k] is not None else "" for k in ("costT", "cost1", "cost2", "cost3")]
        lineas.append(f"| {dzn.stem} | {descripcion(dzn)} | {solver} | {r['estado']} | "
                      + " | ".join(str(v) for v in valores) + f" | {r['segundos']} |")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Tabla escrita en {args.salida}")


if __name__ == "__main__":
    main()
