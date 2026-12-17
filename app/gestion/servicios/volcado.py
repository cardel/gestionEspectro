"""Lectura de los bloques COPY de un volcado de PostgreSQL (pg_dump en texto plano)."""

from __future__ import annotations

import re
from pathlib import Path

_COPY = re.compile(r"^COPY (\w+) \(([^)]*)\) FROM stdin;$")
_ESCAPES = {"t": "\t", "n": "\n", "r": "\r", "\\": "\\", "b": "\b", "f": "\f", "v": "\v"}


def _valor(campo: str) -> str | None:
    if campo == r"\N":
        return None
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)), campo)


def leer_bloques(ruta: Path) -> dict[str, list[dict[str, str | None]]]:
    bloques: dict[str, list[dict[str, str | None]]] = {}
    tabla = None
    columnas: list[str] = []
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.rstrip("\n")
            if tabla is None:
                encontrada = _COPY.match(linea)
                if encontrada:
                    tabla = encontrada.group(1)
                    columnas = [c.strip().strip('"') for c in encontrada.group(2).split(",")]
                    bloques[tabla] = []
                continue
            if linea == r"\.":
                tabla = None
                continue
            valores = [_valor(v) for v in linea.split("\t")]
            if len(valores) != len(columnas):
                raise ValueError(f"Fila con {len(valores)} campos en {tabla}, se esperaban {len(columnas)}")
            bloques[tabla].append(dict(zip(columnas, valores)))
    return bloques
