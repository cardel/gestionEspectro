import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from .conftest import FIXTURES

pytestmark = pytest.mark.django_db


def test_sin_demo_no_hay_entrada_libre(client):
    assert client.post(reverse("gestion:entrar_demo")).status_code == 404
    assert not User.objects.exists()


def test_cada_visitante_tiene_su_usuario_sin_permisos(client, client_2, settings):
    settings.DEMO = True
    assert "Entrar a la demostración" in client.get(reverse("gestion:inicio")).content.decode()
    assert client.get(reverse("gestion:entrar_demo")).status_code == 405
    for c in (client, client, client_2):
        assert c.post(reverse("gestion:entrar_demo")).status_code == 302
    assert User.objects.count() == 2
    for u in User.objects.all():
        assert not (u.is_staff or u.is_superuser or u.has_usable_password() or u.groups.exists())
    assert client.get(reverse("gestion:salidas")).status_code == 200


@pytest.fixture
def client_2():
    from django.test import Client

    return Client()


@pytest.mark.parametrize("limite, entradas", [(0, 1), (40, 1), (39, 0)])
def test_limite_de_tamano(client, settings, limite, entradas):
    from gestion.models import EntradaXML

    settings.DEMO, settings.MAX_CELDAS = True, limite
    client.post(reverse("gestion:entrar_demo"))
    archivo = SimpleUploadedFile("e.xml", (FIXTURES / "entrada1.xml").read_bytes())
    client.post(reverse("gestion:entradas"), {"nombre": "mía", "archivo": archivo})
    assert EntradaXML.objects.filter(nombre="mía").count() == entradas
