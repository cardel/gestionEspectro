import threading

import pytest
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import reverse

from gestion import limites

PEDIR = RequestFactory()


@pytest.fixture
def crear(settings, monkeypatch):
    reloj = [0.0]
    monkeypatch.setattr(limites.time, "time", lambda: reloj[0])

    def _crear(respuesta=lambda r: HttpResponse("ok"), peticiones=0, envios=0, calculos=0):
        settings.MAX_PETICIONES_MIN, settings.MAX_ENVIOS_MIN, settings.MAX_CALCULOS = peticiones, envios, calculos
        return limites.LimiteDePeticiones(respuesta), reloj

    return _crear


def test_sin_limites_no_se_usa(crear):
    with pytest.raises(limites.MiddlewareNotUsed):
        crear()


def test_por_direccion_y_minuto(crear):
    limite, reloj = crear(peticiones=2)
    pedir = lambda ip: limite(PEDIR.get("/", headers={"X-Forwarded-For": ip})).status_code  # noqa: E731
    assert [pedir("1.1.1.1") for _ in range(3)] == [200, 200, 429]
    assert pedir("9.9.9.9, 1.1.1.1") == 429
    assert pedir("2.2.2.2") == 200
    reloj[0] += limites.VENTANA_S
    assert pedir("1.1.1.1") == 200


def test_los_envios_tienen_su_propio_limite(crear):
    limite, _ = crear(envios=1)
    assert [limite(PEDIR.post("/demo/")).status_code for _ in range(2)] == [200, 429]
    assert limite(PEDIR.get("/")).status_code == 200


def test_calculos_simultaneos(crear):
    dentro, seguir = threading.Event(), threading.Event()

    def lenta(request):
        dentro.set()
        seguir.wait(5)
        return HttpResponse("ok")

    limite, _ = crear(lenta, calculos=1)
    ruta = reverse("gestion:restricciones")
    hilo = threading.Thread(target=limite, args=(PEDIR.post(ruta),))
    hilo.start()
    assert dentro.wait(5)
    rechazada = limite(PEDIR.post(ruta))
    assert rechazada.status_code == 429 and rechazada["Retry-After"] == "10"
    seguir.set()
    assert limite(PEDIR.get(ruta)).status_code == 200
    hilo.join()
    assert limite(PEDIR.post(ruta)).status_code == 200


def test_un_error_devuelve_el_turno(crear):
    def falla(request):
        raise RuntimeError

    limite, _ = crear(falla, calculos=1)
    for _ in range(2):
        with pytest.raises(RuntimeError):
            limite(PEDIR.post(reverse("gestion:genetico")))
