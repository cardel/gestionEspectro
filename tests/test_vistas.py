import pytest
from django.contrib.auth.models import Group, User
from django.urls import reverse

from gestion import models as m
from gestion.roles import ADMINISTRADOR, es_administrador
from gestion.servicios import construccion

from .conftest import FIXTURES

pytestmark = pytest.mark.django_db


@pytest.fixture
def usuario(client):
    u = User.objects.create_user("normal", password="clave-segura-123")
    client.force_login(u)
    return u


@pytest.fixture
def administrador(client):
    u = User.objects.create_user("admin-espectro", password="clave-segura-123", is_staff=True)
    u.groups.add(Group.objects.get(name=ADMINISTRADOR))
    client.force_login(u)
    return u


@pytest.fixture
def entrada(usuario, entrada1):
    return m.EntradaXML.objects.create(usuario=usuario, nombre="entrada1", datos=entrada1.a_dict())


def test_inicio_publico(client):
    respuesta = client.get(reverse("gestion:inicio"))
    assert respuesta.status_code == 200
    assert "Iniciar sesión" in respuesta.content.decode()


@pytest.mark.parametrize("nombre", ["consultas", "generador", "entradas", "restricciones", "genetico", "salidas"])
def test_paginas_exigen_sesion(client, nombre):
    respuesta = client.get(reverse(f"gestion:{nombre}"))
    assert respuesta.status_code == 302
    assert reverse("login") in respuesta.url


@pytest.mark.parametrize("nombre", ["consultas", "generador", "entradas", "restricciones", "genetico", "salidas"])
def test_paginas_con_sesion(client, usuario, nombre):
    assert client.get(reverse(f"gestion:{nombre}")).status_code == 200


def test_login(client):
    User.objects.create_user("ana", password="clave-segura-123")
    assert client.get(reverse("login")).status_code == 200
    respuesta = client.post(reverse("login"), {"username": "ana", "password": "clave-segura-123"})
    assert respuesta.status_code == 302


def test_consulta_por_banda_y_operador(client, usuario):
    url = reverse("gestion:consultas")
    respuesta = client.get(url, {"b-tipo_lugar": 0, "b-banda": 6})
    assert respuesta.status_code == 200
    assert len(respuesta.context["filas"]) == m.AsignacionNacional.objects.filter(
        asignacion__canal__rango__banda_id=6).count()
    operador = m.Asignacion.objects.first().operador
    respuesta = client.get(url, {"o-operador": operador.pk})
    assert len(respuesta.context["filas"]) == operador.asignaciones.count()
    respuesta = client.get(url, {"b-tipo_lugar": 3, "b-banda": 6})
    assert respuesta.context["filas"] is None


def _generador(rango, operadores, nombre="nueva"):
    datos = {
        "nombre": nombre, "tipo_lugar": 2, "departamento": 13, "rango": rango.pk,
        "req-TOTAL_FORMS": 4, "req-INITIAL_FORMS": 0, "req-MIN_NUM_FORMS": 0, "req-MAX_NUM_FORMS": 50,
    }
    for k, operador in enumerate(operadores):
        datos[f"req-{k}-operador"] = operador
        datos[f"req-{k}-canales"] = 1
    return datos


def test_generador_crea_entrada(client, usuario):
    rango = m.RangoFrecuencia.objects.get(pk=36)
    operador = construccion.operadores_autorizados(rango).first()
    respuesta = client.post(reverse("gestion:generador"), _generador(rango, [operador.pk]))
    assert respuesta.status_code == 302
    entrada = m.EntradaXML.objects.get(usuario=usuario, nombre="nueva")
    assert entrada.datos["requerimientos"] == {str(operador.pk): 1}
    assert client.get(respuesta.url).status_code == 200


def test_generador_rechaza_no_autorizados(client, usuario):
    rango = m.RangoFrecuencia.objects.get(pk=36)
    autorizados = set(construccion.operadores_autorizados(rango).values_list("id", flat=True))
    ajeno = m.Operador.objects.exclude(pk__in=autorizados).first()
    respuesta = client.post(reverse("gestion:generador"), _generador(rango, [ajeno.pk]))
    assert respuesta.status_code == 200
    assert not m.EntradaXML.objects.filter(nombre="nueva").exists()


def test_generador_valida_formulario(client, usuario):
    rango = m.RangoFrecuencia.objects.get(pk=36)
    datos = _generador(rango, [])
    datos["departamento"] = ""
    assert client.post(reverse("gestion:generador"), datos).status_code == 200
    assert not m.EntradaXML.objects.exists()


def test_subir_descargar_y_borrar_entrada(client, usuario):
    with open(FIXTURES / "entrada1.xml", "rb") as archivo:
        respuesta = client.post(reverse("gestion:entradas"), {"nombre": "subida", "archivo": archivo})
    entrada = m.EntradaXML.objects.get(nombre="subida")
    assert respuesta.url == reverse("gestion:entrada", args=[entrada.pk])
    xml = client.get(reverse("gestion:entrada_xml", args=[entrada.pk]))
    assert xml["Content-Type"] == "application/xml"
    assert b"MaxChannelAssignationByOperator" in xml.content
    assert client.get(reverse("gestion:entrada_borrar", args=[entrada.pk])).status_code == 405
    client.post(reverse("gestion:entrada_borrar", args=[entrada.pk]))
    assert not m.EntradaXML.objects.filter(pk=entrada.pk).exists()


def test_subir_entrada_invalida(client, usuario, tmp_path):
    malo = tmp_path / "malo.xml"
    malo.write_bytes(b"<instance>")
    with open(malo, "rb") as archivo:
        respuesta = client.post(reverse("gestion:entradas"), {"nombre": "mala", "archivo": archivo})
    assert respuesta.status_code == 200
    assert not m.EntradaXML.objects.filter(nombre="mala").exists()


def test_entrada_de_otro_usuario(client, entrada):
    otro = User.objects.create_user("otro", password="clave-segura-123")
    client.force_login(otro)
    assert client.get(reverse("gestion:entrada", args=[entrada.pk])).status_code == 404
    assert client.post(reverse("gestion:entrada_borrar", args=[entrada.pk])).status_code == 404


def _restricciones(entrada, iteraciones):
    datos = {
        "entrada": entrada.pk, "nombre": "corrida", "tiempo_ms": 10000, "soluciones": 5, "peso_bloques": 33,
        "peso_bloque_libre": 34, "peso_inutilizados": 33, "motor": 2, "estrategia": 1, "solver": "gecode",
        "iteraciones": len(iteraciones), "it-TOTAL_FORMS": len(iteraciones), "it-INITIAL_FORMS": 0,
        "it-MIN_NUM_FORMS": 1, "it-MAX_NUM_FORMS": 6,
    }
    for k, it in enumerate(iteraciones):
        datos[f"it-{k}-operadores_por_canal"] = it.get("r", 1)
        for llave in ("sin_separacion", "sin_tope", "no_mantener"):
            if it.get(llave):
                datos[f"it-{k}-{llave}"] = "on"
    return datos


def test_restricciones_con_iteraciones(client, entrada):
    respuesta = client.post(reverse("gestion:restricciones"), _restricciones(entrada, [{}, {"sin_separacion": True}]))
    assert respuesta.status_code == 302
    ejecuciones = list(m.Ejecucion.objects.order_by("iteracion"))
    assert [e.iteracion for e in ejecuciones] == [1, 2]
    assert ejecuciones[0].mejor["costos"]["total"] == 369
    assert ejecuciones[1].parametros["sin_separacion"] is True
    comparar = client.get(respuesta.url)
    assert comparar.status_code == 200
    assert len(comparar.context["salidas"]) == 2


def test_restricciones_formulario_invalido(client, entrada):
    datos = _restricciones(entrada, [{}])
    datos["motor"] = 9
    assert client.post(reverse("gestion:restricciones"), datos).status_code == 200
    assert not m.Ejecucion.objects.exists()


def test_genetico_desde_la_vista(client, entrada, binario_genetico):
    datos = {"entrada": entrada.pk, "nombre": "gen", "tiempo_ms": 300, "soluciones": 2, "peso_bloques": 33,
             "peso_bloque_libre": 34, "peso_inutilizados": 33, "ejecuciones": 1, "poblacion": 20, "cruce": 90,
             "mutacion": 2}
    respuesta = client.post(reverse("gestion:genetico"), datos)
    ejecucion = m.Ejecucion.objects.get(nombre="gen")
    assert ejecucion.error == ""
    assert respuesta.url == reverse("gestion:salida", args=[ejecucion.pk])
    pagina = client.get(respuesta.url)
    assert "Violaciones" in pagina.content.decode()


def test_genetico_con_error(client, entrada, monkeypatch, tmp_path):
    from gestion.servicios import genetico

    monkeypatch.setattr(genetico, "BINARIO", tmp_path / "falta")
    datos = {"entrada": entrada.pk, "nombre": "gen", "tiempo_ms": 300, "soluciones": 2, "peso_bloques": 33,
             "peso_bloque_libre": 34, "peso_inutilizados": 33, "ejecuciones": 1, "poblacion": 20, "cruce": 90,
             "mutacion": 2}
    client.post(reverse("gestion:genetico"), datos)
    assert "No se encuentra" in m.Ejecucion.objects.get(nombre="gen").error


def _ejecutar(client, entrada):
    client.post(reverse("gestion:restricciones"), _restricciones(entrada, [{}]))
    return m.Ejecucion.objects.latest("pk")


def test_salida_detalle_descarga_y_borrado(client, entrada):
    ejecucion = _ejecutar(client, entrada)
    pagina = client.get(reverse("gestion:salida", args=[ejecucion.pk]), {"solucion": 0})
    assert pagina.status_code == 200
    assert pagina.context["elegida"] is not None
    assert not pagina.context["puede_actualizar"]
    assert client.get(reverse("gestion:salida", args=[ejecucion.pk]), {"solucion": "x"}).status_code == 200
    xml = client.get(reverse("gestion:salida_xml", args=[ejecucion.pk]))
    assert b'<head solution="Optima">' in xml.content
    assert client.get(reverse("gestion:salidas")).status_code == 200
    client.post(reverse("gestion:salida_borrar", args=[ejecucion.pk]))
    assert not m.Ejecucion.objects.filter(pk=ejecucion.pk).exists()


def test_salida_sin_resultado(client, entrada):
    ejecucion = m.Ejecucion.objects.create(usuario=entrada.usuario, nombre="x", aplicativo="restricciones",
                                           instancia=entrada.datos, parametros={}, error="fallo")
    respuesta = client.get(reverse("gestion:salida_xml", args=[ejecucion.pk]))
    assert respuesta.status_code == 302


def test_comparar_con_ids_invalidos(client, usuario):
    assert client.get(reverse("gestion:comparar", args=["a,b"])).status_code == 403


def test_usuario_normal_no_actualiza_base(client, entrada):
    ejecucion = _ejecutar(client, entrada)
    respuesta = client.post(reverse("gestion:actualizar_base", args=[ejecucion.pk]), {"solucion": 0})
    assert respuesta.status_code == 403


def test_administrador_actualiza_base(client, administrador):
    rango = m.RangoFrecuencia.objects.get(pk=3)
    inst = construccion.construir(2, 13, rango, {6: 1, 12: 2})
    entrada = m.EntradaXML.objects.create(usuario=administrador, nombre="real", datos=inst.a_dict())
    assert es_administrador(administrador)
    ejecucion = _ejecutar(client, entrada)
    pagina = client.get(reverse("gestion:salida", args=[ejecucion.pk]))
    assert pagina.context["puede_actualizar"] and pagina.context["ligada"]
    url = reverse("gestion:actualizar_base", args=[ejecucion.pk])
    client.post(url, {"solucion": 0})
    assert m.AsignacionDepartamental.objects.filter(lugar_id=13, asignacion__canal__rango=rango).count() == 3
    respuesta = client.post(url, {"solucion": 99})
    assert respuesta.status_code == 302


def test_administrador_rechaza_solucion_con_violaciones(client, administrador, entrada1):
    entrada = m.EntradaXML.objects.create(usuario=administrador, nombre="g", datos=entrada1.a_dict())
    ejecucion = m.Ejecucion.objects.create(
        usuario=administrador, entrada=entrada, nombre="g", aplicativo="genetico", instancia=entrada1.a_dict(),
        parametros={}, resultado={"soluciones": [{"violaciones": 2, "costos": {}, "asignacion": {}}]},
    )
    client.post(reverse("gestion:actualizar_base", args=[ejecucion.pk]), {"solucion": 0})
    assert m.Asignacion.objects.count() == 89


def test_administrador_con_entrada_sin_rango_en_la_base(client, administrador, entrada1):
    datos = entrada1.a_dict() | {"rango": 0, "banda": 0, "tipo_lugar": 0, "id_lugar": 0}
    entrada = m.EntradaXML.objects.create(usuario=administrador, nombre="tesis", datos=datos)
    ejecucion = _ejecutar(client, entrada)
    pagina = client.get(reverse("gestion:salida", args=[ejecucion.pk]))
    assert pagina.status_code == 200 and not pagina.context["ligada"]
    assert "se consulta, no se aplica" in pagina.content.decode()
    antes = m.Asignacion.objects.count()
    respuesta = client.post(reverse("gestion:actualizar_base", args=[ejecucion.pk]), {"solucion": 0}, follow=True)
    assert respuesta.status_code == 200
    assert "no corresponde a un rango de la base" in respuesta.content.decode()
    assert m.Asignacion.objects.count() == antes
