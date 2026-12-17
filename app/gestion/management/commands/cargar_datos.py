from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, models, transaction

from gestion import models as m
from gestion.servicios.volcado import leer_bloques

ORDEN = [
    m.DivisionTerritorial,
    m.Departamento,
    m.Municipio,
    m.BandaFrecuencia,
    m.Servicio,
    m.RangoFrecuencia,
    m.Canal,
    m.Operador,
    m.ServicioPorRango,
    m.ServicioPorOperador,
    m.Asignacion,
    m.AsignacionNacional,
    m.AsignacionTerritorial,
    m.AsignacionDepartamental,
    m.AsignacionMunicipal,
]


def _convertir(campo: models.Field, valor: str | None):
    if valor is None:
        return None
    if isinstance(campo, models.BooleanField):
        return valor.strip().lower() in {"t", "true", "1"}
    if isinstance(campo, (models.IntegerField, models.BigIntegerField, models.AutoField, models.ForeignKey)):
        valor = valor.strip()
        return int(valor) if valor else None
    return valor.strip()


class Command(BaseCommand):
    help = "Carga las tablas del espectro desde el volcado de PostgreSQL de 2012 (datos/dump.sql)."

    def add_arguments(self, parser):
        parser.add_argument("--archivo", type=Path, default=settings.DATOS_DUMP)
        parser.add_argument("--reiniciar", action="store_true", help="Borra los datos actuales antes de cargar.")

    def handle(self, *args, archivo: Path, reiniciar: bool, **opciones):
        if not archivo.is_file():
            raise CommandError(f"No existe el archivo {archivo}")
        if m.DivisionTerritorial.objects.exists() and not reiniciar:
            self.stdout.write("La base ya tiene datos; use --reiniciar para volver a cargar.")
            return
        bloques = leer_bloques(archivo)
        with transaction.atomic():
            if reiniciar:
                for modelo in reversed(ORDEN):
                    modelo.objects.all().delete()
            for modelo in ORDEN:
                tabla = modelo._meta.db_table
                if tabla not in bloques:
                    raise CommandError(f"El volcado no trae la tabla {tabla}")
                campos = {f.column: f for f in modelo._meta.concrete_fields}
                objetos = []
                for fila in bloques[tabla]:
                    datos = {}
                    for columna, valor in fila.items():
                        campo = campos.get(columna)
                        if campo is None:
                            raise CommandError(f"Columna desconocida {tabla}.{columna}")
                        datos[campo.attname] = _convertir(campo, valor)
                    objetos.append(modelo(**datos))
                modelo.objects.bulk_create(objetos, batch_size=1000)
                self.stdout.write(f"{tabla}: {len(objetos)} filas")
            sql = connection.ops.sequence_reset_sql(no_style(), ORDEN)
            if sql:
                with connection.cursor() as cursor:
                    for sentencia in sql:
                        cursor.execute(sentencia)
        self.stdout.write(self.style.SUCCESS("Datos cargados"))
