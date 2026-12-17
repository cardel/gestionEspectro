"""Envoltura del aplicativo por algoritmo genético (genetico/genetico)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .instancia import Instancia
from .xml_compat import leer_salida

BINARIO = Path(os.environ.get("GENETICO_BIN", Path(__file__).resolve().parents[3] / "genetico" / "genetico"))


class ErrorGenetico(RuntimeError):
    pass


@dataclass
class ParametrosGenetico:
    """Parámetros de la tabla 7.2 y los generales de la tabla 5.6; valores recomendados de la tabla 7.1."""

    tiempo_ms: int = 3000
    soluciones: int = 5
    peso_bloques: int = 33
    peso_bloque_libre: int = 34
    peso_inutilizados: int = 33
    ejecuciones: int = 1
    poblacion: int = 30
    cruce: int = 90
    mutacion: int = 2
    semilla: int | None = None

    def __post_init__(self) -> None:
        if not 1 <= self.tiempo_ms <= 3_600_000:
            raise ValueError("tiempo fuera de rango")
        if not 1 <= self.soluciones <= 1000:
            raise ValueError("soluciones entre 1 y 1000")
        if not 1 <= self.ejecuciones <= 100:
            raise ValueError("ejecuciones entre 1 y 100")
        if not 2 <= self.poblacion <= 10_000:
            raise ValueError("población entre 2 y 10000")
        for valor in (self.cruce, self.mutacion, self.peso_bloques, self.peso_bloque_libre, self.peso_inutilizados):
            if not 0 <= valor <= 100:
                raise ValueError("probabilidades y pesos van de 0 a 100")

    def argumentos(self) -> list[str]:
        args = [
            f"--tm={int(self.tiempo_ms)}",
            f"--ns={int(self.soluciones)}",
            f"--pnb={int(self.peso_bloques)}",
            f"--psm={int(self.peso_bloque_libre)}",
            f"--pnc={int(self.peso_inutilizados)}",
            f"--n={int(self.ejecuciones)}",
            f"--p={int(self.poblacion)}",
            f"--ec={int(self.cruce)}",
            f"--em={int(self.mutacion)}",
        ]
        if self.semilla is not None:
            args.append(f"--seed={int(self.semilla)}")
        return args


def _linea(valores: list[int]) -> str:
    return " ".join(str(int(v)) for v in valores) if valores else "0"


def _bits(valores: list[int]) -> str:
    return "".join("1" if v else "0" for v in valores)


def entrada_genetico(inst: Instancia) -> str:
    """Formato propio de la seccion 7.2.2 (lo que hacia LeerXMLEvolutivo.oz)."""
    presentes = inst.presentes
    solicitantes = inst.solicitantes
    no_solicitan = [o for o in presentes if o not in inst.requerimientos]
    presentes_solicitan = [o for o in presentes if o in inst.requerimientos]
    nuevos = [o for o in solicitantes if o not in presentes]
    actuales = "".join(_bits(inst.fila_actual(o)) for o in presentes) or "0"
    lineas = [
        inst.canales,
        len(presentes),
        len(solicitantes),
        len(inst.operadores),
        len(no_solicitan),
        len(presentes_solicitan),
        len(nuevos),
        _linea(presentes),
        " ".join(str(o) for o in solicitantes),
        " ".join(str(inst.requerimientos[o]) for o in solicitantes),
        _linea(inst.operadores),
        _linea(no_solicitan),
        _linea(presentes_solicitan),
        _linea(nuevos),
        actuales,
        _bits(inst.en_subdivisiones),
        _bits(inst.reservados),
        _bits(inst.inutilizables),
        inst.banda,
        inst.rango,
        inst.separacion,
        inst.tope,
        inst.tipo_lugar,
        inst.id_lugar,
    ]
    return "\n".join(str(v) for v in lineas) + "\n"


def ejecutar(inst: Instancia, parametros: ParametrosGenetico, binario: Path | None = None) -> dict:
    if not inst.solicitantes:
        raise ErrorGenetico("La instancia no tiene operadores que soliciten canales")
    ejecutable = Path(binario or BINARIO)
    if not ejecutable.is_file() or not os.access(ejecutable, os.X_OK):
        raise ErrorGenetico(f"No se encuentra el ejecutable del genético en {ejecutable}")
    trabajo = Path(tempfile.mkdtemp(prefix="genetico-"))
    try:
        entrada = trabajo / "entrada.in"
        salida = trabajo / "salida.xml"
        entrada.write_text(entrada_genetico(inst), encoding="ascii")
        orden = [str(ejecutable), f"--file={entrada}", f"--o={salida}", *parametros.argumentos()]
        limite = parametros.tiempo_ms * parametros.ejecuciones / 1000 + 60
        try:
            proceso = subprocess.run(orden, capture_output=True, text=True, timeout=limite, check=False)
        except subprocess.TimeoutExpired as exc:
            raise ErrorGenetico("El genético excedio el tiempo limite") from exc
        if proceso.returncode != 0:
            raise ErrorGenetico(proceso.stderr.strip() or f"codigo de salida {proceso.returncode}")
        resultado = leer_salida(salida.read_bytes())
    finally:
        shutil.rmtree(trabajo, ignore_errors=True)
    resultado["optima"] = False
    resultado["estado"] = "GENETICO"
    resultado["soluciones"] = [
        {**sol, "asignacion": {str(k): v for k, v in sol["asignacion"].items()}} for sol in resultado["soluciones"]
    ]
    return resultado
