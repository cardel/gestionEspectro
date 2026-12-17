import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse

from gestion import models as m
from gestion.servicios import ejemplos as ej

from .conftest import hay_solver

pytestmark = pytest.mark.django_db
PEQUENAS = ["entrada1", "tg-e1", "tg-f1"]


def test_catalogo_cubre_los_dzn():
    claves = {e["clave"] for e in ej.EJEMPLOS}
    assert claves == {p.stem for p in ej.DIRECTORIO_DATOS.glob("*.dzn")}
    assert ej.TOTAL == len(claves) + 1


def test_lector_dzn_reconstruye_entrada1():
    inst, opciones = ej.instancia_y_opciones(ej.DIRECTORIO_DATOS / "entrada1.dzn", ej.LUGARES["entrada1"])
    assert inst.canales == 10 and inst.operadores == [6, 12, 1, 4]
    assert inst.requerimientos == {6: 1, 12: 2} and inst.id_lugar == 13
    assert opciones.peso_bloque_libre == 34 and opciones.motor == 2


@pytest.mark.skipif(not hay_solver("cp-sat"), reason="falta cp-sat")
def test_cargar_ejemplos_pequenos_e_idempotente(binario_genetico):
    call_command("cargar_ejemplos", instancias=PEQUENAS + ["genetico-entrada1"], tiempo_ms=5000, verbosity=0)
    ejecuciones = m.Ejecucion.objects.filter(ejemplo=True)
    assert ejecuciones.count() == 4
    assert all(e.usuario is None for e in ejecuciones)
    por_clave = {e.referencia_tesis["clave"]: e for e in ejecuciones}
    e1 = por_clave["tg-e1"].comparacion()
    assert e1["obtenido"] == 429 and e1["costo_tesis"] == 429 and e1["veredicto"] == "coincide" and e1["optimo_obtenido"]
    assert por_clave["entrada1"].mejor["costos"]["total"] == 369
    f1 = por_clave["tg-f1"].comparacion()
    assert f1["obtenido"] is None and f1["veredicto"] == "coincide"
    assert por_clave["genetico-entrada1"].aplicativo == m.Ejecucion.GENETICO
    assert m.EntradaXML.objects.filter(ejemplo=True).count() == 3
    call_command("cargar_ejemplos", instancias=PEQUENAS + ["genetico-entrada1"], tiempo_ms=5000, verbosity=0)
    assert m.Ejecucion.objects.filter(ejemplo=True).count() == 4
    assert m.EntradaXML.objects.filter(ejemplo=True).count() == 3


def test_si_incompleto_no_hace_nada_si_estan_todos(capsys):
    for k in range(ej.TOTAL):
        m.Ejecucion.objects.create(nombre=f"e{k}", aplicativo="restricciones", instancia={}, parametros={},
                                   ejemplo=True, referencia_tesis={"clave": f"c{k}"})
    call_command("cargar_ejemplos", si_incompleto=True)
    assert "ya están cargados" in capsys.readouterr().out


@pytest.fixture
def ejemplo(entrada1):
    from gestion.servicios import solver
    from gestion.servicios.instancia import Opciones

    opciones = Opciones(tiempo_ms=3000)
    resultado = solver.resolver(entrada1, opciones)
    ref = {"clave": "entrada1", "tabla": "Tabla 9.2", "costo_tesis": 429, "optimo_tesis": False,
           "sin_soluciones": False, "nota": "Nota de prueba.", "descripcion": "E1"}
    return m.Ejecucion.objects.create(
        nombre="Ejemplo de prueba", aplicativo="restricciones", instancia=entrada1.a_dict(), parametros={"motor": 2},
        resultado=resultado, ejemplo=True, referencia_tesis=ref)


@pytest.mark.skipif(not hay_solver("cp-sat"), reason="falta cp-sat")
def test_vistas_muestran_comparacion_y_filtro(client, ejemplo):
    client.force_login(User.objects.create_user("otro", password="clave-segura-123"))
    inicio = client.get(reverse("gestion:inicio")).content.decode()
    assert "Soluciones de ejemplo" in inicio and "Tabla 9.2" in inicio
    lista = client.get(reverse("gestion:salidas"), {"ver": "ejemplos"}).content.decode()
    assert "Ejemplo" in lista and "Ejemplo de prueba" in lista
    assert "Ejemplo de prueba" not in client.get(reverse("gestion:salidas"), {"ver": "propias"}).content.decode()
    r = client.get(reverse("gestion:salida", args=[ejemplo.pk]))
    texto = r.content.decode()
    assert r.status_code == 200
    assert "Comparación con el trabajo de grado" in texto and "429" in texto and "Cost1 bloques" in texto
    assert client.post(reverse("gestion:salida_borrar", args=[ejemplo.pk])).status_code == 404
    assert client.get(reverse("gestion:salida_xml", args=[ejemplo.pk])).status_code == 200


def test_cota_banda_vacia_de_e7_y_sin_cota_con_presentes():
    inst, op = ej.instancia_y_opciones(ej.DIRECTORIO_DATOS / "tg-e7.dzn")
    assert ej.cota_banda_vacia(inst, op) == 660
    inst, op = ej.instancia_y_opciones(ej.DIRECTORIO_DATOS / "entrada1.dzn")
    assert ej.cota_banda_vacia(inst, op) is None


def test_cifra_dudosa_de_e10_no_se_marca_como_peor():
    e10 = next(e for e in ej.EJEMPLOS if e["clave"] == "tg-e10")
    ejecucion = m.Ejecucion(nombre="E10", aplicativo="restricciones", instancia={}, parametros={},
                            resultado={"soluciones": [{"costos": {"total": 2838}}]}, referencia_tesis=ej.referencia(e10))
    assert ejecucion.comparacion()["veredicto"] == "dudosa"


@pytest.mark.parametrize(("clave", "cota"), [("tg-e10", 2838), ("tg-e12", 5676), ("tg-e9", 2112)])
def test_construccion_alcanza_la_cota_con_los_costos_de_la_app(clave, cota):
    from gestion.servicios import costos

    inst, op = ej.instancia_y_opciones(ej.DIRECTORIO_DATOS / f"{clave}.dzn")
    sol, motivo = ej.solucion_por_construccion(inst, op)
    assert motivo == "" and sol["costos"]["total"] == cota
    x = {int(o): fila for o, fila in sol["asignacion"].items()}
    assert costos.violaciones(inst, op, x) == []


def test_construccion_se_descarta_sin_hipotesis_de_la_cota():
    inst, op = ej.instancia_y_opciones(ej.DIRECTORIO_DATOS / "entrada1.dzn")
    assert ej.solucion_por_construccion(inst, op)[0] is None


def test_e9_y_e10_llevan_el_distintivo_de_error_de_copia():
    for clave in ("tg-e9", "tg-e10"):
        e = next(e for e in ej.EJEMPLOS if e["clave"] == clave)
        assert e["costo_tesis"] == 2508 and e["cifra_dudosa"] and "error de copia" in e["nota"]
        ejecucion = m.Ejecucion(nombre=clave, aplicativo="restricciones", instancia={}, parametros={},
                                resultado={"soluciones": [{"costos": {"total": 2112}}]}, referencia_tesis=ej.referencia(e))
        assert ejecucion.comparacion()["veredicto"] == "dudosa"


def test_comando_agrega_construccion_y_rehacer_recalcula(monkeypatch):
    from gestion.servicios import solver

    def falso(inst, opciones, solver="cp-sat"):
        return {"estado": "SATISFIED", "optima": False, "solver": solver, "cabecera": {}, "objetivo": None,
                "soluciones": [{"costos": {"total": 2871}, "asignacion": {}}]}

    monkeypatch.setattr(solver, "resolver", falso)
    call_command("cargar_ejemplos", instancias=["tg-e10"], verbosity=0)
    e = m.Ejecucion.objects.get(ejemplo=True)
    assert e.mejor["costos"]["total"] == 2838 and e.mejor["origen"] == "construccion"
    assert e.resultado["optima"] and e.resultado["construccion"]
    cmp = e.comparacion()
    assert cmp["por_construccion"] and cmp["veredicto"] == "dudosa"
    pk = e.pk
    call_command("cargar_ejemplos", instancias=["tg-e10"], rehacer=True, verbosity=0)
    assert m.Ejecucion.objects.filter(ejemplo=True).count() == 1
    assert not m.Ejecucion.objects.filter(pk=pk).exists()


def test_paleta_de_operadores_no_choca_con_los_estados():
    from gestion.servicios.franjas import color

    prohibidos = {"#dc3545", "#ffc107", "#adb5bd", "#fff"}
    colores = [color(k) for k in range(20)]
    assert len(set(colores)) == 20 and not prohibidos & {c.lower() for c in colores}
