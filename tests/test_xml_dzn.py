import pytest

from gestion.servicios import dzn, xml_compat
from gestion.servicios.instancia import Instancia, Opciones

from .conftest import FIXTURES


def test_leer_entrada1(entrada1):
    assert entrada1.canales == 10
    assert entrada1.presentes == [1, 4, 6]
    assert entrada1.requerimientos == {6: 1, 12: 2}
    assert entrada1.maximo_subdivisiones == {6: 2, 12: 0}
    assert entrada1.operadores == [6, 12, 1, 4]
    assert entrada1.fila_actual(4)[0] == 1
    assert (entrada1.tipo_lugar, entrada1.id_lugar, entrada1.banda, entrada1.rango) == (2, 13, 2, 3)


def test_ida_y_vuelta_entrada(entrada1):
    otra = xml_compat.leer_entrada(xml_compat.escribir_entrada(entrada1))
    assert otra.a_dict() == entrada1.a_dict()


def test_entrada_nacional_sin_presentes():
    inst = xml_compat.leer_entrada((FIXTURES / "entrada_nacional.xml").read_bytes())
    assert inst.presentes == []
    assert inst.canales == 41


@pytest.mark.parametrize(
    "texto",
    [
        b"<instance><dict>",
        b'<instance><dict><entry key="Otra"><i>1</i></entry></dict></instance>',
        b'<instance><dict><entry key="NumberChannels"><i>1</i></entry></dict></instance>',
        b'<instance><dict><entry key="NumberChannels"><i>x</i></entry><entry key="ChannelSeparation"><i>1</i></entry>'
        b'<entry key="MaxChannelAssignationByOperator"><i>1</i></entry></dict></instance>',
    ],
)
def test_entradas_invalidas(texto):
    with pytest.raises(xml_compat.ErrorXML):
        xml_compat.leer_entrada(texto)


def test_entidades_externas_rechazadas():
    malicioso = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY e SYSTEM "file:///etc/passwd">]><instance>&e;</instance>'
    with pytest.raises(xml_compat.ErrorXML):
        xml_compat.leer_entrada(malicioso)


def test_leer_salidas_de_2012():
    restricciones = xml_compat.leer_salida((FIXTURES / "salida_restricciones_2012.xml").read_bytes())
    assert restricciones["cabecera"]["channelsNumber"] == "831"
    assert restricciones["soluciones"][0]["costos"]["total"] == 17721
    genetico = xml_compat.leer_salida((FIXTURES / "salida_genetico_2012.xml").read_bytes())
    assert genetico["cabecera"]["channelsNumber"] == "831"
    assert genetico["soluciones"][0]["costos"]["total"] == 17259


def test_escribir_salida_ordena_por_costo():
    resultado = {
        "optima": True,
        "cabecera": {"channelsNumber": 2},
        "soluciones": [
            {"costos": {"bloques": 2, "dif_bloque_libre": 1, "inutilizados": 0, "total": 9}, "asignacion": {"1": [1, 0]}},
            {"costos": {"bloques": 1, "dif_bloque_libre": 1, "inutilizados": 0, "total": 5}, "asignacion": {"1": [0, 1]}},
        ],
    }
    leido = xml_compat.leer_salida(xml_compat.escribir_salida(resultado))
    assert leido["optima"] is True
    assert [s["costos"]["total"] for s in leido["soluciones"]] == [5, 9]
    assert leido["soluciones"][0]["asignacion"] == {"1": [0, 1]}


def test_dzn_contiene_todos_los_parametros(entrada1):
    texto = dzn.generar(entrada1, Opciones(motor=3, estrategia=7, sin_tope=True))
    for parametro in ("C = 10;", "nOp = 4;", "opId = [6, 12, 1, 4];", "enOPi = [true, true, false, false];",
                      "AP = [2, 0, 0, 0];", "motor = 3;", "estrategia = 7;", "noTope = true;", "R = 1;"):
        assert parametro in texto
    assert "BI = array2d(1..4, 1..10," in texto


@pytest.mark.parametrize(
    "datos",
    [
        {"canales": 0},
        {"reservados": [0, 1]},
        {"asignacion_actual": {1: [0]}},
        {"requerimientos": {1: -1}},
        {"presentes": [1, 1]},
        {"separacion": -1},
    ],
)
def test_instancia_invalida(datos):
    base = {"canales": 3, "separacion": 0, "tope": 3, "presentes": [1], "requerimientos": {2: 1}}
    with pytest.raises(ValueError):
        Instancia(**{**base, **datos})


def test_instancia_dict_ida_y_vuelta(entrada1):
    assert Instancia.desde_dict(entrada1.a_dict()) == entrada1
