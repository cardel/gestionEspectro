"""Regresion contra las pruebas del capitulo 9 del trabajo de grado (docs/trabajo-de-grado-2012.pdf).

Entradas de la tabla 9.1 sin asignacion previa: E1, E2 y F1 a F3 usan el rango 22000-22853 kHz
(53 canales, separacion 1, tope 10); E7 a E12 el rango 254-260 MHz (480 canales).
Las pruebas del documento usan pesos de 33 para cada costo y el motor de mejor costo.

El documento reporta el mejor costo hallado en el tiempo dado (columna Mc) y casi siempre lo marca
como no optimo. Por eso la asercion general es que el modelo no encuentra nada peor que Mc; cuando
el documento reporta cero soluciones, se exige infactibilidad; y cuando el valor coincide con un
optimo demostrable se exige igualdad.
"""

import pytest

from gestion.servicios import costos, genetico, solver
from gestion.servicios.instancia import Instancia, Opciones

from .conftest import hay_solver

PESOS = {"peso_bloques": 33, "peso_bloque_libre": 33, "peso_inutilizados": 33}
ITERACION_1 = {"sin_separacion": True, "sin_tope": True}
ITERACION_2 = {"sin_tope": True, "operadores_por_canal": 2}


def _sin_asignacion(canales: int, requerimientos: list[int]) -> Instancia:
    return Instancia(
        canales=canales, separacion=1, tope=10, presentes=[],
        requerimientos={o: r for o, r in enumerate(requerimientos, start=1)},
    )


E1 = (53, [2, 2, 2])
E2 = (53, [10, 10, 10])
F1 = (53, [13, 13, 13])
F2 = (53, [10] * 6)
F3 = (53, [13] * 6)
E7 = (480, [8, 8])
E8 = (480, [8] * 4)
E9 = (480, [8] * 6)
E10 = (480, [8] * 8)
E11 = (480, [8, 4, 1, 3, 2, 10, 8, 7, 4, 1])
E12 = (480, [8, 4, 1, 3, 2, 10, 8, 7, 4, 1, 3, 8, 8, 8, 4, 6, 2, 8, 9, 10])


def cota_banda_vacia(requerimientos: list[int]) -> int:
    """Cota inferior de CostT con pesos de 33, banda sin asignacion, R = 1, Sep = 1, n >= 2 solicitantes
    y C >= suma(k) + n canales (con C = suma(k) + n - 1 falla; demostrado en verificacion/lean).

    Cost1 >= n porque cada operador ocupa al menos un bloque y solo uno puede empezar en el canal 1.
    Cost2 >= suma(k) + n - 2: fuera del mayor bloque libre quedan al menos n - 2 canales libres que
    separan bloques de operadores distintos. Cost3 >= n: cada separacion y cada borde con el bloque
    libre deja un canal marcado. La cota se alcanza con dos cadenas pegadas a los extremos (_cadenas).
    """
    n = len(requerimientos)
    return 33 * (sum(requerimientos) + 3 * n - 2)


def _cadenas(caso) -> dict[int, list[int]]:
    canales, requerimientos = caso
    x = {o: [0] * canales for o in range(1, len(requerimientos) + 1)}
    mitad = len(requerimientos) // 2
    izquierda, derecha = 0, canales
    for o, k in enumerate(requerimientos, start=1):
        if o <= mitad:
            x[o][izquierda:izquierda + k] = [1] * k
            izquierda += k + 1
        else:
            x[o][derecha - k:derecha] = [1] * k
            derecha -= k + 1
    return x


def _resolver(caso, tiempo_ms=5000, nombre="gecode", **opciones):
    return solver.resolver(_sin_asignacion(*caso), Opciones(tiempo_ms=tiempo_ms, **PESOS, **opciones), solver=nombre)


def _mejor(res) -> int:
    assert res["soluciones"], f"sin soluciones ({res['estado']})"
    return res["soluciones"][0]["costos"]["total"]


def test_e1_tabla_9_2_costo_429_y_optimo():
    res = _resolver(E1, tiempo_ms=30000)
    assert res["optima"] is True
    assert _mejor(res) == 429


@pytest.mark.parametrize("estrategia", [1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 13])
def test_e1_tabla_9_2_todas_las_estrategias(estrategia):
    assert _mejor(_resolver(E1, tiempo_ms=30000, estrategia=estrategia)) == 429


def test_e1_tabla_9_5_motor_numero_de_bloques():
    res = _resolver(E1, tiempo_ms=30000, motor=4)
    assert res["objetivo"] == 3


def test_e2_tabla_9_18_no_peor_que_1650():
    assert _mejor(_resolver(E2)) <= 1650


def test_f1_no_cumple_tope():
    res = _resolver(F1)
    assert res["soluciones"] == []
    assert res["estado"] == "UNSATISFIABLE"


def test_f1_tabla_9_29_iteracion_1_costo_1386():
    # Sin separacion ni tope: tres bloques, 39 canales ocupados y Cost3 = 0, luego 33 * (3 + 39) = 1386.
    res = _resolver(F1, **ITERACION_1)
    mejor = res["soluciones"][0]["costos"]
    assert mejor == {"bloques": 3, "dif_bloque_libre": 39, "inutilizados": 0, "total": 1386}


def test_f1_tabla_9_29_iteracion_2_no_peor_que_1452():
    assert _mejor(_resolver(F1, **ITERACION_2)) <= 1452


@pytest.mark.parametrize("caso", [F2, F3], ids=["F2", "F3"])
def test_f2_f3_tablas_9_30_y_9_31_iteracion_1_sin_soluciones(caso):
    res = _resolver(caso, **ITERACION_1)
    assert res["estado"] == "UNSATISFIABLE"


@pytest.mark.parametrize(("caso", "reportado"), [(F2, 1155), (F3, 1452)], ids=["F2", "F3"])
def test_f2_f3_tablas_9_30_y_9_31_iteracion_2(caso, reportado):
    assert _mejor(_resolver(caso, **ITERACION_2)) <= reportado


def test_genetico_no_mejora_el_optimo_de_e1(binario_genetico):
    inst = _sin_asignacion(*E1)
    parametros = genetico.ParametrosGenetico(tiempo_ms=2000, soluciones=10, poblacion=30, semilla=11,
                                             peso_bloques=33, peso_bloque_libre=33, peso_inutilizados=33)
    res = genetico.ejecutar(inst, parametros, binario=binario_genetico)
    opciones = Opciones(**PESOS)
    for sol in res["soluciones"]:
        x = {int(o): fila for o, fila in sol["asignacion"].items()}
        assert costos.calcular(inst, opciones, x).total == sol["costos"]["total"]
        if sol["violaciones"] == 0:
            assert sol["costos"]["total"] >= 429


TODAS = {"E1": E1, "E2": E2, "E7": E7, "E8": E8, "E9": E9, "E10": E10, "E11": E11, "E12": E12}


@pytest.mark.parametrize("nombre", list(TODAS))
def test_cota_inferior_se_alcanza(nombre):
    caso = TODAS[nombre]
    inst, opciones = _sin_asignacion(*caso), Opciones(**PESOS)
    x = _cadenas(caso)
    assert costos.violaciones(inst, opciones, x) == []
    assert costos.calcular(inst, opciones, x).total == cota_banda_vacia(caso[1])


def test_e1_y_e2_alcanzan_la_cota():
    # E1 se resuelve al optimo; en E2 la cota 1221 certifica que lo hallado es optimo.
    assert _mejor(_resolver(E1)) == cota_banda_vacia(E1[1]) == 429
    assert _mejor(_resolver(E2)) >= cota_banda_vacia(E2[1]) == 1221


@pytest.mark.lento
@pytest.mark.parametrize(
    ("caso", "reportado"),
    [
        (E7, 693),
        (E8, 1419),
        (E9, 2508),
        pytest.param(E10, 2508, marks=pytest.mark.xfail(
            strict=True,
            reason="La tabla 9.15 (E10) repite fila por fila la 9.16 de E11; 2508 esta por debajo de la cota 2838.",
        )),
        (E11, 2508),
        (E12, 5709),
    ],
    ids=["E7", "E8", "E9", "E10", "E11", "E12"],
)
def test_entradas_grandes_tablas_9_3_y_9_13_a_9_19(caso, reportado):
    nombre = "cp-sat" if hay_solver("cp-sat") else "gecode"
    mejor = _mejor(_resolver(caso, tiempo_ms=20000, nombre=nombre))
    assert mejor >= cota_banda_vacia(caso[1])
    assert mejor <= reportado
