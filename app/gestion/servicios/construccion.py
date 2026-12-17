"""Generador de entradas: arma la instancia a partir de la base (seccion 2.1 de la especificacion)."""

from __future__ import annotations

from collections import defaultdict

from django.db import transaction

from ..models import (
    Asignacion,
    AsignacionDepartamental,
    AsignacionMunicipal,
    AsignacionNacional,
    AsignacionTerritorial,
    Canal,
    Departamento,
    DivisionTerritorial,
    Municipio,
    Operador,
    RangoFrecuencia,
)
from .instancia import DEPARTAMENTAL, MUNICIPAL, NACIONAL, TERRITORIAL, Instancia

Lugar = tuple[int, int]


class ErrorConstruccion(ValueError):
    pass


class Geografia:
    def __init__(self) -> None:
        self.depto_de_municipio = dict(Municipio.objects.values_list("id", "departamento_id"))
        self.division_de_depto = dict(Departamento.objects.values_list("id", "division_id"))
        self.divisiones = list(DivisionTerritorial.objects.values_list("id", flat=True))

    def existe(self, lugar: Lugar) -> bool:
        tipo, ident = lugar
        if tipo == NACIONAL:
            return True
        if tipo == TERRITORIAL:
            return ident in self.divisiones
        if tipo == DEPARTAMENTAL:
            return ident in self.division_de_depto
        if tipo == MUNICIPAL:
            return ident in self.depto_de_municipio
        return False

    def padre(self, lugar: Lugar) -> Lugar | None:
        tipo, ident = lugar
        if tipo == MUNICIPAL:
            return (DEPARTAMENTAL, self.depto_de_municipio[ident])
        if tipo == DEPARTAMENTAL:
            return (TERRITORIAL, self.division_de_depto[ident])
        if tipo == TERRITORIAL:
            return (NACIONAL, 0)
        return None

    def superiores(self, lugar: Lugar) -> list[Lugar]:
        """El lugar y todos los que lo contienen, hasta el nivel nacional."""
        cadena = [lugar]
        while (siguiente := self.padre(cadena[-1])) is not None:
            cadena.append(siguiente)
        return cadena

    def hijos(self, lugar: Lugar) -> list[Lugar]:
        tipo, ident = lugar
        if tipo == NACIONAL:
            return [(TERRITORIAL, d) for d in self.divisiones]
        if tipo == TERRITORIAL:
            return [(DEPARTAMENTAL, d) for d, div in self.division_de_depto.items() if div == ident]
        if tipo == DEPARTAMENTAL:
            return [(MUNICIPAL, m) for m, dep in self.depto_de_municipio.items() if dep == ident]
        return []

    def es_descendiente(self, lugar: Lugar, ancestro: Lugar) -> bool:
        return lugar != ancestro and ancestro in self.superiores(lugar)


def lugar_de(asignacion: Asignacion) -> Lugar | None:
    if hasattr(asignacion, "nacional"):
        return (NACIONAL, 0)
    if hasattr(asignacion, "territorial"):
        return (TERRITORIAL, asignacion.territorial.lugar_id)
    if hasattr(asignacion, "departamental"):
        return (DEPARTAMENTAL, asignacion.departamental.lugar_id)
    if hasattr(asignacion, "municipal"):
        return (MUNICIPAL, asignacion.municipal.lugar_id)
    return None


def asignaciones_del_rango(rango: RangoFrecuencia):
    return Asignacion.objects.filter(canal__rango=rango).select_related(
        "canal", "nacional", "territorial", "departamental", "municipal"
    )


def operadores_autorizados(rango: RangoFrecuencia):
    """Operadores que prestan al menos un servicio atribuido al rango."""
    return Operador.objects.filter(servicios__rangos=rango).distinct().order_by("nombre")


def construir(tipo_lugar: int, id_lugar: int, rango: RangoFrecuencia, requerimientos: dict[int, int]) -> Instancia:
    geo = Geografia()
    lugar: Lugar = (tipo_lugar, 0 if tipo_lugar == NACIONAL else id_lugar)
    if not geo.existe(lugar):
        raise ErrorConstruccion("El lugar seleccionado no existe")
    canales = list(Canal.objects.filter(rango=rango).order_by("numero"))
    if not canales:
        raise ErrorConstruccion("El rango no tiene canales")
    posicion = {canal.id: k for k, canal in enumerate(canales)}
    c = len(canales)

    superiores = set(geo.superiores(lugar))
    actual: dict[int, list[int]] = {}
    en_subdivisiones = [0] * c
    propias: dict[int, dict[Lugar, int]] = defaultdict(lambda: defaultdict(int))
    for asig in asignaciones_del_rango(rango):
        donde = lugar_de(asig)
        if donde is None:
            continue
        k = posicion[asig.canal_id]
        if donde in superiores:
            actual.setdefault(asig.operador_id, [0] * c)[k] = 1
        elif geo.es_descendiente(donde, lugar):
            en_subdivisiones[k] = 1
            propias[asig.operador_id][donde] += 1

    def carga(operador: int, sitio: Lugar) -> int:
        hijos = geo.hijos(sitio)
        return propias[operador].get(sitio, 0) + max((carga(operador, h) for h in hijos), default=0)

    maximo = {}
    for o in requerimientos:
        maximo[o] = max((carga(o, h) for h in geo.hijos(lugar)), default=0) if propias.get(o) else 0

    return Instancia(
        canales=c,
        separacion=rango.separacion,
        tope=rango.tope,
        presentes=sorted(actual),
        requerimientos=requerimientos,
        asignacion_actual=actual,
        en_subdivisiones=en_subdivisiones,
        reservados=[int(canal.reservado) for canal in canales],
        inutilizables=[int(canal.inutilizable) for canal in canales],
        maximo_subdivisiones=maximo,
        tipo_lugar=lugar[0],
        id_lugar=lugar[1],
        banda=rango.banda_id,
        rango=rango.id,
    )


ESPECIALIZACION = {
    NACIONAL: (AsignacionNacional, None),
    TERRITORIAL: (AsignacionTerritorial, DivisionTerritorial),
    DEPARTAMENTAL: (AsignacionDepartamental, Departamento),
    MUNICIPAL: (AsignacionMunicipal, Municipio),
}


SIN_RANGO = (
    "La entrada no corresponde a un rango de la base (por ejemplo, una instancia de la tesis), "
    "así que su solución no se puede llevar a la base."
)


def ligada_a_la_base(instancia: Instancia) -> bool:
    """Indica si la instancia salió de un rango y un lugar que existen en la base."""
    return RangoFrecuencia.objects.filter(pk=instancia.rango).exists() and Geografia().existe(
        (instancia.tipo_lugar, instancia.id_lugar)
    )


@transaction.atomic
def aplicar_solucion(instancia: Instancia, asignacion: dict[str, list[int]]) -> int:
    """Actualiza la base con una solución (seccion 8 del documento).

    Borra la asignación del rango en el lugar de trabajo e inserta la nueva,
    descartando los canales que ya cubre un nivel superior. Devuelve cuantas filas inserto.
    """
    rango = RangoFrecuencia.objects.select_for_update().filter(pk=instancia.rango).first()
    if rango is None:
        raise ErrorConstruccion(SIN_RANGO)
    canales = list(Canal.objects.filter(rango=rango).order_by("numero"))
    if len(canales) != instancia.canales:
        raise ErrorConstruccion("La solución no corresponde al número de canales del rango")
    geo = Geografia()
    lugar: Lugar = (instancia.tipo_lugar, instancia.id_lugar)
    if not geo.existe(lugar):
        raise ErrorConstruccion("El lugar de la solución no existe")
    superiores = set(geo.superiores(lugar)) - {lugar}

    cubiertos = set()
    del_lugar = []
    for asig in asignaciones_del_rango(rango):
        donde = lugar_de(asig)
        if donde == lugar:
            del_lugar.append(asig.pk)
        elif donde in superiores:
            cubiertos.add((asig.operador_id, asig.canal_id))
    Asignacion.objects.filter(pk__in=del_lugar).delete()

    modelo, modelo_lugar = ESPECIALIZACION[lugar[0]]
    destino = modelo_lugar.objects.get(pk=lugar[1]) if modelo_lugar else None
    operadores = set(Operador.objects.filter(pk__in=[int(o) for o in asignacion]).values_list("id", flat=True))
    insertadas = 0
    for operador, fila in asignacion.items():
        if int(operador) not in operadores:
            raise ErrorConstruccion(f"El operador {operador} no existe")
        for k, valor in enumerate(fila):
            canal = canales[k]
            if not valor or (int(operador), canal.id) in cubiertos:
                continue
            nueva = Asignacion.objects.create(operador_id=int(operador), canal=canal)
            if destino is None:
                modelo.objects.create(asignacion=nueva)
            else:
                modelo.objects.create(asignacion=nueva, lugar=destino)
            insertadas += 1
    return insertadas
