import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from gestion import models as m

pytestmark = pytest.mark.django_db

MODELOS = [
    "divisionterritorial", "departamento", "municipio", "bandafrecuencia", "operador", "servicio",
    "rangofrecuencia", "canal", "asignacion", "entradaxml", "ejecucion",
]


@pytest.fixture
def superusuario(client):
    u = User.objects.create_superuser("root", "root@example.com", "clave-segura-123")
    client.force_login(u)
    return u


def test_login_admin(client):
    assert client.get("/admin/login/").status_code == 200


@pytest.mark.parametrize("modelo", MODELOS)
def test_listados(client, superusuario, modelo):
    assert client.get(reverse(f"admin:gestion_{modelo}_changelist")).status_code == 200


def test_detalles(client, superusuario):
    asig = m.Asignacion.objects.first()
    assert client.get(reverse("admin:gestion_asignacion_change", args=[asig.pk])).status_code == 200
    assert client.get(reverse("admin:gestion_operador_change", args=[1])).status_code == 200
    assert client.get(reverse("admin:gestion_rangofrecuencia_change", args=[3])).status_code == 200


def test_no_se_borran_operadores_servicios_ni_rangos(client, superusuario):
    for nombre, pk in (("operador", 1), ("servicio", 1), ("rangofrecuencia", 3)):
        assert client.get(reverse(f"admin:gestion_{nombre}_delete", args=[pk])).status_code == 403


def test_crear_rango_crea_canales(client, superusuario):
    datos = {
        "nombre": "Rango de prueba", "banda": 4, "descripcion": "", "tope": 3, "frecuencia_inicio_hz": 1000,
        "frecuencia_fin_hz": 2000, "numero_canales": 4, "separacion": 1, "descripcion_canal": "Portadora",
        "base_tx": 1000, "multiplicador_tx": 100, "divisor_tx": 1, "multiplicador1_rx": 1, "divisor1_rx": 1,
        "multiplicador2_rx": 1, "corrimiento_rx": 50, "divisor2_rx": 1,
        "servicioporrango_set-TOTAL_FORMS": 0, "servicioporrango_set-INITIAL_FORMS": 0,
        "servicioporrango_set-MIN_NUM_FORMS": 0, "servicioporrango_set-MAX_NUM_FORMS": 1000,
    }
    respuesta = client.post(reverse("admin:gestion_rangofrecuencia_add"), datos)
    assert respuesta.status_code == 302, respuesta.content.decode()[:2000]
    rango = m.RangoFrecuencia.objects.get(nombre="Rango de prueba")
    canales = list(rango.canales.order_by("numero"))
    assert [c.frecuencia_tx for c in canales] == [1100, 1200, 1300, 1400]
    assert [c.frecuencia_rx for c in canales] == [1050, 1100, 1150, 1200]
