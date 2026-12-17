from django.core.management.base import BaseCommand

from gestion.roles import crear_roles


class Command(BaseCommand):
    help = "Crea el grupo Administrador del espectro con sus permisos."

    def handle(self, *args, **opciones):
        grupo = crear_roles()
        self.stdout.write(self.style.SUCCESS(f"Grupo {grupo.name} con {grupo.permissions.count()} permisos"))
