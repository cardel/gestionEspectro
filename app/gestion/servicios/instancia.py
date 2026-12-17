"""Instancia del problema de asignación de canales (capitulo 4 del trabajo de grado)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

NACIONAL, TERRITORIAL, DEPARTAMENTAL, MUNICIPAL = 0, 1, 2, 3
TIPOS_LUGAR = {
    NACIONAL: "Nacional",
    TERRITORIAL: "División territorial",
    DEPARTAMENTAL: "Departamental",
    MUNICIPAL: "Municipal",
}


@dataclass
class Instancia:
    """Datos de entrada del modelo.

    presentes es OPp, requerimientos es Req (sus llaves forman OPi en orden de llegada),
    asignacion_actual es BI, en_subdivisiones es CP, reservados es CR, inutilizables es CI
    y maximo_subdivisiones es AP.
    """

    canales: int
    separacion: int
    tope: int
    presentes: list[int]
    requerimientos: dict[int, int]
    asignacion_actual: dict[int, list[int]] = field(default_factory=dict)
    en_subdivisiones: list[int] = field(default_factory=list)
    reservados: list[int] = field(default_factory=list)
    inutilizables: list[int] = field(default_factory=list)
    maximo_subdivisiones: dict[int, int] = field(default_factory=dict)
    tipo_lugar: int = NACIONAL
    id_lugar: int = 0
    banda: int = 0
    rango: int = 0

    def __post_init__(self) -> None:
        c = self.canales
        self.presentes = [int(o) for o in self.presentes]
        self.requerimientos = {int(k): int(v) for k, v in self.requerimientos.items()}
        self.maximo_subdivisiones = {int(k): int(v) for k, v in self.maximo_subdivisiones.items()}
        self.asignacion_actual = {int(k): [int(b) for b in v] for k, v in self.asignacion_actual.items()}
        for o in self.presentes:
            self.asignacion_actual.setdefault(o, [0] * c)
        for nombre in ("en_subdivisiones", "reservados", "inutilizables"):
            if not getattr(self, nombre):
                setattr(self, nombre, [0] * c)
        self.validar()

    def validar(self) -> None:
        c = self.canales
        if c < 1:
            raise ValueError("El rango debe tener al menos un canal")
        for nombre in ("en_subdivisiones", "reservados", "inutilizables"):
            if len(getattr(self, nombre)) != c:
                raise ValueError(f"{nombre} debe tener {c} valores")
        for o, fila in self.asignacion_actual.items():
            if len(fila) != c:
                raise ValueError(f"La asignación actual del operador {o} debe tener {c} valores")
        if any(v < 0 for v in self.requerimientos.values()):
            raise ValueError("Los requerimientos no pueden ser negativos")
        if len(set(self.presentes)) != len(self.presentes):
            raise ValueError("Operadores presentes repetidos")
        if self.separacion < 0 or self.tope < 0:
            raise ValueError("Separación y tope no pueden ser negativos")

    @property
    def solicitantes(self) -> list[int]:
        return list(self.requerimientos)

    @property
    def operadores(self) -> list[int]:
        """OPt en el orden OPi ++ (OPp \\ OPi)."""
        return self.solicitantes + [o for o in self.presentes if o not in self.requerimientos]

    def fila_actual(self, operador: int) -> list[int]:
        return self.asignacion_actual.get(operador, [0] * self.canales)

    def a_dict(self) -> dict:
        datos = asdict(self)
        for llave in ("requerimientos", "maximo_subdivisiones", "asignacion_actual"):
            datos[llave] = {str(k): v for k, v in datos[llave].items()}
        return datos

    @classmethod
    def desde_dict(cls, datos: dict) -> Instancia:
        return cls(**datos)


MOTORES = {
    1: "Ninguno (enumera soluciones)",
    2: "Mejor costo total, min(CostT)",
    3: "Mayor bloque libre, min(Cost2)",
    4: "Número de bloques, min(Cost1)",
    5: "Canales inutilizados, min(Cost3)",
}

ESTRATEGIAS = {
    1: "Asignar primero al inicio de la banda",
    2: "Asignar primero al final de la banda",
    3: "Operadores con asignación primero, al inicio de la banda",
    4: "Operadores con asignación primero, al final de la banda",
    5: "Operadores sin asignación primero, al inicio de la banda",
    6: "Operadores sin asignación primero, al final de la banda",
    7: "Requerimientos más grandes primero, al inicio de la banda",
    8: "Requerimientos más grandes primero, al final de la banda",
    9: "Requerimientos más pequeños primero, al inicio de la banda",
    10: "Requerimientos más pequeños primero, al final de la banda",
    11: "Estrategia genérica naive",
    12: "Estrategia genérica ff",
    13: "Estrategia genérica split",
}


@dataclass
class Opciones:
    """Parámetros de una iteración del aplicativo por restricciones (tabla 6.3)."""

    motor: int = 2
    estrategia: int = 1
    peso_bloques: int = 33
    peso_bloque_libre: int = 34
    peso_inutilizados: int = 33
    operadores_por_canal: int = 1
    sin_separacion: bool = False
    sin_tope: bool = False
    no_mantener: bool = False
    tiempo_ms: int = 2000
    soluciones: int = 100

    def __post_init__(self) -> None:
        if self.motor not in MOTORES:
            raise ValueError("motor debe estar entre 1 y 5")
        if self.estrategia not in ESTRATEGIAS:
            raise ValueError("estrategia debe estar entre 1 y 13")
        for peso in (self.peso_bloques, self.peso_bloque_libre, self.peso_inutilizados):
            if not 0 <= peso <= 100:
                raise ValueError("los pesos van de 0 a 100")
        if not 1 <= self.operadores_por_canal <= 1000:
            raise ValueError("operadores por canal entre 1 y 1000")
        if not 1 <= self.tiempo_ms <= 36_000_000:
            raise ValueError("tiempo fuera de rango")
        if not 1 <= self.soluciones <= 1000:
            raise ValueError("número de soluciones entre 1 y 1000")
