import subprocess

import pytest

from gestion.servicios import costos, genetico, xml_compat
from gestion.servicios.instancia import Instancia, Opciones

from .conftest import FIXTURES


def test_conversor_reproduce_el_formato_de_2012():
    inst = xml_compat.leer_entrada((FIXTURES / "entrada_nacional.xml").read_bytes())
    assert genetico.entrada_genetico(inst) == (FIXTURES / "genetico_nacional.in").read_text()


def test_costos_del_binario_coinciden_con_el_modelo(entrada1, binario_genetico):
    parametros = genetico.ParametrosGenetico(tiempo_ms=1500, soluciones=5, poblacion=30, semilla=7)
    res = genetico.ejecutar(entrada1, parametros, binario=binario_genetico)
    assert res["optima"] is False
    assert 1 <= len(res["soluciones"]) <= 5
    pesos = Opciones(peso_bloques=33, peso_bloque_libre=34, peso_inutilizados=33)
    for sol in res["soluciones"]:
        x = {int(o): fila for o, fila in sol["asignacion"].items()}
        assert set(x) == set(entrada1.operadores)
        assert costos.calcular(entrada1, pesos, x).a_dict() == sol["costos"]
        if sol["violaciones"] == 0:
            assert costos.violaciones(entrada1, pesos, x) == []


def test_pesos_por_nombre(entrada1, binario_genetico):
    parametros = genetico.ParametrosGenetico(tiempo_ms=300, soluciones=1, peso_bloques=0, peso_bloque_libre=0,
                                             peso_inutilizados=1, semilla=3)
    sol = genetico.ejecutar(entrada1, parametros, binario=binario_genetico)["soluciones"][0]
    assert sol["costos"]["total"] == sol["costos"]["inutilizados"]


def test_soluciones_mayores_que_la_poblacion(entrada1, binario_genetico):
    parametros = genetico.ParametrosGenetico(tiempo_ms=200, soluciones=50, poblacion=4, semilla=1)
    assert len(genetico.ejecutar(entrada1, parametros, binario=binario_genetico)["soluciones"]) == 4


def test_argumentos_en_lista():
    args = genetico.ParametrosGenetico(semilla=5).argumentos()
    assert "--seed=5" in args
    assert all(a.startswith("--") for a in args)


def test_sin_solicitantes(binario_genetico):
    inst = Instancia(canales=3, separacion=0, tope=3, presentes=[1], requerimientos={})
    with pytest.raises(genetico.ErrorGenetico):
        genetico.ejecutar(inst, genetico.ParametrosGenetico(), binario=binario_genetico)


def test_binario_ausente(entrada1, tmp_path):
    with pytest.raises(genetico.ErrorGenetico):
        genetico.ejecutar(entrada1, genetico.ParametrosGenetico(), binario=tmp_path / "no-existe")


@pytest.mark.parametrize("valores", [{"poblacion": 1}, {"cruce": 101}, {"tiempo_ms": 0}, {"ejecuciones": 0},
                                     {"soluciones": 0}])
def test_parametros_invalidos(valores):
    with pytest.raises(ValueError):
        genetico.ParametrosGenetico(**valores)


def test_binario_rechaza_entrada_rota(binario_genetico, tmp_path):
    rota = tmp_path / "rota.in"
    rota.write_text("10\n2\n")
    proceso = subprocess.run([str(binario_genetico), f"--file={rota}", f"--o={tmp_path / 's.xml'}"],
                             capture_output=True, text=True, check=False)
    assert proceso.returncode == 2
    assert "entrada incompleta" in proceso.stderr


def test_binario_acepta_banderas_de_2012(binario_genetico, tmp_path):
    salida = tmp_path / "s.xml"
    orden = [str(binario_genetico), "-i", str(FIXTURES / "genetico_nacional.in"), "-o", str(salida), "-t", "0",
             "-s", "1", "-pb", "33", "-pn", "33", "-pd", "34", "-n", "1", "-p", "10", "-ec", "90", "-em", "2"]
    subprocess.run(orden, check=True, capture_output=True)
    leido = xml_compat.leer_salida(salida.read_bytes())
    assert leido["cabecera"]["channelsNumber"] == "41"
    assert len(leido["soluciones"]) == 1
