import pytest

from gestion.servicios import costos, solver
from gestion.servicios.instancia import Instancia, Opciones

from .conftest import hay_solver
from .referencia import factibles


def _resolver(inst, **kw):
    return solver.resolver(inst, Opciones(tiempo_ms=kw.pop("tiempo_ms", 20000), **kw))


def test_entrada1_optimo_del_documento(entrada1):
    res = _resolver(entrada1)
    assert res["optima"] is True
    mejor = res["soluciones"][0]
    assert mejor["costos"] == {"bloques": 2, "dif_bloque_libre": 6, "inutilizados": 3, "total": 369}
    assert res["objetivo"] == 369


def test_entrada1_coincide_con_enumeracion_exhaustiva(entrada1):
    opciones = Opciones()
    todas = factibles(entrada1, opciones)
    assert len(todas) == 34
    assert min(c.total for c, _ in todas) == 369
    res = solver.resolver(entrada1, Opciones(motor=1, soluciones=1000, tiempo_ms=20000))
    assert res["optima"] is True
    assert len(res["soluciones"]) == 34


def test_entrada1_restricciones_fijas_en_toda_solucion(entrada1):
    res = solver.resolver(entrada1, Opciones(motor=1, soluciones=1000, tiempo_ms=20000))
    for sol in res["soluciones"]:
        x = {int(o): f for o, f in sol["asignacion"].items()}
        assert x[4] == [1] + [0] * 9
        assert x[6][9] == 1
        assert x[1] == [0] * 10
        assert not costos.violaciones(entrada1, Opciones(), x)


def test_sin_separacion_amplia_el_conjunto(entrada1):
    opciones = Opciones(sin_separacion=True)
    todas = factibles(entrada1, opciones)
    res = solver.resolver(entrada1, Opciones(motor=1, sin_separacion=True, soluciones=1000, tiempo_ms=20000))
    assert len(res["soluciones"]) == len(todas) == 168
    optimo = _resolver(entrada1, sin_separacion=True)
    assert optimo["soluciones"][0]["costos"]["total"] == min(c.total for c, _ in todas)


@pytest.mark.parametrize("estrategia", range(1, 14))
def test_estrategias_no_cambian_el_optimo(entrada1, estrategia):
    assert _resolver(entrada1, estrategia=estrategia)["objetivo"] == 369


@pytest.mark.parametrize(("motor", "componente"), [(3, "dif_bloque_libre"), (4, "bloques"), (5, "inutilizados")])
def test_motores_por_componente(entrada1, motor, componente):
    minimo = min(getattr(c, componente) for c, _ in factibles(entrada1, Opciones()))
    res = _resolver(entrada1, motor=motor)
    assert res["objetivo"] == minimo


def _instancia_con_todo() -> Instancia:
    return Instancia(
        canales=8,
        separacion=1,
        tope=4,
        presentes=[7, 9],
        requerimientos={9: 1, 5: 2},
        asignacion_actual={7: [0, 0, 0, 0, 0, 0, 1, 1], 9: [0, 0, 0, 1, 0, 0, 0, 0]},
        en_subdivisiones=[1, 0, 0, 0, 0, 0, 0, 0],
        reservados=[0, 1, 0, 0, 0, 0, 0, 0],
        inutilizables=[0, 0, 0, 0, 0, 1, 0, 0],
        maximo_subdivisiones={9: 2, 5: 0},
    )


@pytest.mark.parametrize(
    "variante",
    [
        {},
        {"sin_tope": True},
        {"no_mantener": True},
        {"operadores_por_canal": 2},
        {"sin_separacion": True, "peso_bloques": 1, "peso_bloque_libre": 0, "peso_inutilizados": 5},
    ],
)
def test_modelo_igual_a_enumeracion_en_instancia_con_todo(variante):
    inst = _instancia_con_todo()
    opciones = Opciones(**variante)
    todas = factibles(inst, opciones)
    enumeradas = solver.resolver(inst, Opciones(motor=1, soluciones=1000, tiempo_ms=20000, **variante))
    assert len(enumeradas["soluciones"]) == len(todas)
    if todas:
        res = solver.resolver(inst, Opciones(tiempo_ms=20000, **variante))
        assert res["objetivo"] == min(c.total for c, _ in todas)
        assert res["soluciones"][-1]["costos"]["total"] >= res["objetivo"]


def test_instancia_infactible():
    inst = Instancia(canales=3, separacion=1, tope=10, presentes=[], requerimientos={1: 2, 2: 2})
    res = _resolver(inst)
    assert res["soluciones"] == []
    assert res["estado"] == "UNSATISFIABLE"


def test_tope_impide_asignar():
    inst = Instancia(canales=6, separacion=0, tope=2, presentes=[], requerimientos={1: 3})
    assert _resolver(inst)["soluciones"] == []
    assert _resolver(inst, sin_tope=True)["soluciones"]


def test_solver_desconocido(entrada1):
    with pytest.raises(solver.ErrorSolver):
        solver.resolver(entrada1, Opciones(), solver="inexistente")


@pytest.mark.parametrize("nombre", ["chuffed", "cp-sat"])
def test_otros_solvers(entrada1, nombre):
    if not hay_solver(nombre):
        pytest.skip(f"{nombre} no disponible")
    assert solver.resolver(entrada1, Opciones(tiempo_ms=20000), solver=nombre)["objetivo"] == 369


def test_cabecera(entrada1):
    cab = _resolver(entrada1)["cabecera"]
    assert cab["channelsNumber"] == 10
    assert cab["operatorsNumber"] == 4
    assert cab["considerSeparation"] == "true"
    assert cab["numSolutions"] >= 1


@pytest.mark.parametrize("valores", [{"motor": 0}, {"estrategia": 14}, {"peso_bloques": 101},
                                     {"operadores_por_canal": 0}, {"tiempo_ms": 0}, {"soluciones": 0}])
def test_opciones_invalidas(valores):
    with pytest.raises(ValueError):
        Opciones(**valores)
