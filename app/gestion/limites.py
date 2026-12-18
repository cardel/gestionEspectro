"""Límite de peticiones de la demostración. Cuenta en memoria: vale porque corre un solo proceso."""

from __future__ import annotations

import threading
import time
from collections import Counter

from django.conf import settings
from django.core.exceptions import MiddlewareNotUsed
from django.http import HttpResponse
from django.urls import reverse

VENTANA_S = 60


def direccion(request) -> str:
    """Dirección del cliente. Cloud Run agrega la real al final; lo anterior lo escribe quien envía."""
    reenviada = request.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
    return reenviada or request.META.get("REMOTE_ADDR", "")


class LimiteDePeticiones:
    """Peticiones y envíos de formulario por dirección y minuto, y cálculos simultáneos en total."""

    def __init__(self, get_response):
        self.peticiones = settings.MAX_PETICIONES_MIN
        self.envios = settings.MAX_ENVIOS_MIN
        if not (self.peticiones or self.envios or settings.MAX_CALCULOS):
            raise MiddlewareNotUsed
        self.get_response = get_response
        self.cerrojo = threading.Lock()
        self.ventana = 0
        self.cuenta: Counter = Counter()
        self.turnos = threading.BoundedSemaphore(settings.MAX_CALCULOS) if settings.MAX_CALCULOS else None
        self.calculos = {reverse("gestion:restricciones"), reverse("gestion:genetico")}

    def _excede(self, clave: tuple[str, str], maximo: int) -> bool:
        if not maximo:
            return False
        with self.cerrojo:
            ventana = int(time.time() // VENTANA_S)
            if ventana != self.ventana:
                self.ventana = ventana
                self.cuenta.clear()
            self.cuenta[clave] += 1
            return self.cuenta[clave] > maximo

    @staticmethod
    def _rechazo(texto: str, espera: int) -> HttpResponse:
        return HttpResponse(texto, status=429, headers={"Retry-After": str(espera)}, content_type="text/plain; charset=utf-8")

    def __call__(self, request):
        ip = direccion(request)
        envio = request.method == "POST"
        if self._excede((ip, "todas"), self.peticiones) or (envio and self._excede((ip, "envios"), self.envios)):
            return self._rechazo("Demasiadas peticiones desde su red. Espere un minuto.", VENTANA_S)
        if self.turnos is None or not envio or request.path not in self.calculos:
            return self.get_response(request)
        if not self.turnos.acquire(blocking=False):
            return self._rechazo("El servidor está resolviendo otras entradas. Intente de nuevo en unos segundos.", 10)
        try:
            return self.get_response(request)
        finally:
            self.turnos.release()
