"""Roles del documento (seccion 8): usuario normal y administrador del espectro."""

from django.contrib.auth.models import Group, Permission

ADMINISTRADOR = "Administrador del espectro"
MODELOS_EDITABLES = [
    "operador", "servicio", "rangofrecuencia", "canal", "servicioporoperador", "servicioporrango",
    "asignacion", "asignacionnacional", "asignacionterritorial", "asignaciondepartamental", "asignacionmunicipal",
]


def crear_roles() -> Group:
    grupo, _ = Group.objects.get_or_create(name=ADMINISTRADOR)
    permisos = Permission.objects.filter(content_type__app_label="gestion", content_type__model__in=MODELOS_EDITABLES)
    grupo.permissions.set(permisos)
    return grupo


def es_administrador(usuario) -> bool:
    return usuario.is_authenticated and (usuario.is_superuser or usuario.groups.filter(name=ADMINISTRADOR).exists())
