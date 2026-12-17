import pytest

from gestion import models as m
from gestion.servicios import construccion, solver
from gestion.servicios.instancia import DEPARTAMENTAL, MUNICIPAL, NACIONAL, TERRITORIAL, Opciones

pytestmark = pytest.mark.django_db


def _rango(pk):
    return m.RangoFrecuencia.objects.get(pk=pk)


def test_rango_sin_asignaciones():
    inst = construccion.construir(DEPARTAMENTAL, 13, _rango(3), {6: 1, 12: 2})
    assert inst.canales == 8
    assert inst.presentes == []
    assert inst.separacion == 1
    assert inst.tope == 5
    assert (inst.tipo_lugar, inst.id_lugar, inst.banda, inst.rango) == (2, 13, 4, 3)


def test_nacional_ve_subdivisiones():
    rango = _rango(36)
    nacional = construccion.construir(NACIONAL, 99, rango, {34: 2})
    assert nacional.id_lugar == 0
    assert nacional.presentes
    assert sum(nacional.en_subdivisiones) > 0
    total_bajo = m.Asignacion.objects.filter(canal__rango=rango, nacional__isnull=True).values("canal").distinct().count()
    assert sum(nacional.en_subdivisiones) == total_bajo


def test_municipio_hereda_asignaciones_superiores():
    asig = m.AsignacionMunicipal.objects.select_related("asignacion__canal", "lugar__departamento").first()
    municipio = asig.lugar
    rango = asig.asignacion.canal.rango
    inst = construccion.construir(MUNICIPAL, municipio.pk, rango, {34: 1})
    assert asig.asignacion.operador_id in inst.presentes
    assert sum(inst.en_subdivisiones) == 0
    depto = construccion.construir(DEPARTAMENTAL, municipio.departamento_id, rango, {asig.asignacion.operador_id: 1})
    assert depto.maximo_subdivisiones[asig.asignacion.operador_id] >= 1


def test_maximo_en_subdivisiones_territorial():
    asig = m.AsignacionDepartamental.objects.select_related("asignacion__canal", "lugar").first()
    operador = asig.asignacion.operador_id
    rango = asig.asignacion.canal.rango
    propias = m.AsignacionDepartamental.objects.filter(
        lugar=asig.lugar, asignacion__operador_id=operador, asignacion__canal__rango=rango).count()
    inst = construccion.construir(TERRITORIAL, asig.lugar.division_id, rango, {operador: 1})
    assert inst.maximo_subdivisiones[operador] >= propias


def test_lugar_inexistente():
    with pytest.raises(construccion.ErrorConstruccion):
        construccion.construir(MUNICIPAL, 999999, _rango(3), {1: 1})


def test_rango_sin_canales():
    rango = m.RangoFrecuencia.objects.create(nombre="vacio", banda_id=1, tope=1, numero_canales=0)
    with pytest.raises(construccion.ErrorConstruccion):
        construccion.construir(NACIONAL, 0, rango, {1: 1})


def test_operadores_autorizados():
    rango = _rango(36)
    autorizados = construccion.operadores_autorizados(rango)
    servicios = set(rango.servicios.values_list("id", flat=True))
    for operador in autorizados:
        assert servicios & set(operador.servicios.values_list("id", flat=True))


def test_aplicar_solucion_y_volver_a_construir():
    rango = _rango(3)
    inst = construccion.construir(DEPARTAMENTAL, 13, rango, {6: 1, 12: 2})
    res = solver.resolver(inst, Opciones(tiempo_ms=10000))
    mejor = res["soluciones"][0]
    insertadas = construccion.aplicar_solucion(inst, mejor["asignacion"])
    assert insertadas == 3
    despues = construccion.construir(DEPARTAMENTAL, 13, rango, {1: 1})
    assert despues.presentes == [6, 12]
    assert despues.fila_actual(12) == mejor["asignacion"]["12"]
    assert construccion.aplicar_solucion(inst, mejor["asignacion"]) == 3
    assert m.AsignacionDepartamental.objects.filter(lugar_id=13, asignacion__canal__rango=rango).count() == 3


def test_aplicar_descarta_niveles_superiores():
    asig = m.AsignacionNacional.objects.select_related("asignacion__canal").first().asignacion
    rango = asig.canal.rango
    inst = construccion.construir(DEPARTAMENTAL, 13, rango, {34: 1})
    fila = [0] * inst.canales
    numeros = list(m.Canal.objects.filter(rango=rango).order_by("numero").values_list("id", flat=True))
    fila[numeros.index(asig.canal_id)] = 1
    assert construccion.aplicar_solucion(inst, {str(asig.operador_id): fila}) == 0


def test_aplicar_con_errores():
    inst = construccion.construir(DEPARTAMENTAL, 13, _rango(3), {6: 1})
    with pytest.raises(construccion.ErrorConstruccion):
        construccion.aplicar_solucion(inst, {"999999": [1] + [0] * 7})
    inst.canales = 9
    with pytest.raises(construccion.ErrorConstruccion):
        construccion.aplicar_solucion(inst, {})
    inst.rango = 0
    assert not construccion.ligada_a_la_base(inst)
    with pytest.raises(construccion.ErrorConstruccion, match="rango de la base"):
        construccion.aplicar_solucion(inst, {})


def test_aplicar_en_cada_nivel():
    rango = _rango(3)
    municipio = m.Municipio.objects.first()
    for tipo, lugar in ((NACIONAL, 0), (TERRITORIAL, 1), (MUNICIPAL, municipio.pk)):
        inst = construccion.construir(tipo, lugar, rango, {1: 1})
        assert construccion.aplicar_solucion(inst, {"1": [1] + [0] * 7}) in (0, 1)
