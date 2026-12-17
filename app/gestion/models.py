"""Modelo entidad relacion del trabajo de grado (seccion 5.4.2 y anexo de la pagina 73).

Los nombres de tabla son los del volcado de PostgreSQL de 2012.
"""

from django.conf import settings
from django.db import models

from .servicios.instancia import ESTRATEGIAS, MOTORES, TIPOS_LUGAR


class DivisionTerritorial(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_Territorial_Division")
    nombre = models.CharField(max_length=128, db_column="Territorial_Division_Name")

    class Meta:
        db_table = "territorial_divisions"
        verbose_name = "división territorial"
        verbose_name_plural = "divisiones territoriales"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.nombre


class Departamento(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_departament")
    nombre = models.CharField(max_length=128, db_column="departament_name")
    division = models.ForeignKey(
        DivisionTerritorial, on_delete=models.PROTECT, related_name="departamentos",
        db_column="ID_Territorial_Division", verbose_name="división territorial",
    )

    class Meta:
        db_table = "departaments"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Municipio(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_cities")
    nombre = models.CharField(max_length=128, db_column="city_name")
    departamento = models.ForeignKey(
        Departamento, on_delete=models.PROTECT, related_name="municipios", db_column="ID_departament",
    )

    class Meta:
        db_table = "cities"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.departamento})"


class BandaFrecuencia(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_frequency_bands")
    nombre = models.CharField(max_length=128, blank=True, db_column="frequency_bands_name")
    rango = models.CharField(max_length=128, blank=True, db_column="frequency_bands_range")
    longitud_onda = models.CharField("longitud de onda", max_length=128, blank=True, db_column="frequency_bands_wavelength")

    class Meta:
        db_table = "frequency_bands"
        verbose_name = "banda de frecuencia"
        verbose_name_plural = "bandas de frecuencia"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.nombre


class Servicio(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_service")
    nombre = models.CharField(max_length=128, db_column="services_name")
    descripcion = models.TextField("descripcion", max_length=1024, blank=True, db_column="services_description")

    class Meta:
        db_table = "services"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class RangoFrecuencia(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_frequency_ranks")
    nombre = models.CharField(max_length=128, db_column="frequency_ranks_name")
    banda = models.ForeignKey(
        BandaFrecuencia, on_delete=models.PROTECT, related_name="rangos", db_column="ID_frequency_bands",
    )
    descripcion = models.TextField(max_length=512, blank=True, db_column="frequency_ranks_description")
    tope = models.PositiveIntegerField(
        "tope por operador", db_column="max_channels_per_operator",
        help_text="Máximo de canales que puede tener un operador en el rango.",
    )
    frecuencia_inicio_hz = models.BigIntegerField("frecuencia inicial (Hz)", null=True, blank=True, db_column="frequency_begin_Hz")
    frecuencia_fin_hz = models.BigIntegerField("frecuencia final (Hz)", null=True, blank=True, db_column="frequency_end_Hz")
    numero_canales = models.PositiveIntegerField("número de canales", db_column="channels_number")
    separacion = models.PositiveIntegerField(
        "separación mínima", default=0, db_column="channel_separation",
        help_text="Separación mínima de canales entre operadores distintos.",
    )
    servicios = models.ManyToManyField(Servicio, through="ServicioPorRango", related_name="rangos")

    class Meta:
        db_table = "frequency_ranks"
        verbose_name = "rango de frecuencia"
        verbose_name_plural = "rangos de frecuencia"
        ordering = ["banda_id", "id"]

    def __str__(self) -> str:
        return self.nombre


class Canal(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_channels")
    rango = models.ForeignKey(RangoFrecuencia, on_delete=models.PROTECT, related_name="canales", db_column="ID_frequency_ranks")
    descripcion = models.CharField(max_length=128, blank=True, db_column="channel_description")
    numero = models.PositiveIntegerField("número de canal", db_column="channel_number")
    frecuencia_tx = models.BigIntegerField("frecuencia de transmisión (Hz)", null=True, blank=True, db_column="TxFrequency")
    frecuencia_rx = models.BigIntegerField("frecuencia de recepción (Hz)", null=True, blank=True, db_column="RxFrequency")
    reservado = models.BooleanField(default=False, db_column="reserved")
    inutilizable = models.BooleanField(default=False, db_column="disabled")

    class Meta:
        db_table = "channels"
        verbose_name_plural = "canales"
        ordering = ["rango_id", "numero"]
        constraints = [models.UniqueConstraint(fields=["rango", "numero"], name="canal_unico_por_rango")]

    def __str__(self) -> str:
        return f"{self.rango} canal {self.numero}"


class Operador(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_Operator")
    nombre = models.CharField(max_length=128, db_column="operators_name")
    servicios = models.ManyToManyField(Servicio, through="ServicioPorOperador", related_name="operadores")

    class Meta:
        db_table = "operators"
        verbose_name_plural = "operadores"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class ServicioPorRango(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_Service_by_Frequency_Rank")
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE, db_column="ID_service")
    rango = models.ForeignKey(RangoFrecuencia, on_delete=models.CASCADE, db_column="ID_frequency_ranks")

    class Meta:
        db_table = "services_by_frequency_ranks"
        verbose_name = "servicio por rango"
        verbose_name_plural = "servicios por rango"


class ServicioPorOperador(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="ID_Services_by_Operator")
    operador = models.ForeignKey(Operador, on_delete=models.CASCADE, db_column="ID_Operator")
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE, db_column="ID_service")

    class Meta:
        db_table = "services_by_operator"
        verbose_name = "servicio por operador"
        verbose_name_plural = "servicios por operador"
        constraints = [models.UniqueConstraint(fields=["operador", "servicio"], name="servicio_unico_por_operador")]


class Asignacion(models.Model):
    """Par (operador, canal); se especializa en nacional, territorial, departamental o municipal."""

    id = models.AutoField("ID", primary_key=True, db_column="id_channels_assignations")
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, related_name="asignaciones", db_column="ID_Operator")
    canal = models.ForeignKey(Canal, on_delete=models.PROTECT, related_name="asignaciones", db_column="ID_channels")

    class Meta:
        db_table = "channels_assignations"
        verbose_name = "asignacion"
        verbose_name_plural = "asignaciones"

    def __str__(self) -> str:
        return f"{self.operador} en {self.canal} ({self.ambito()})"

    def ambito(self) -> str:
        if hasattr(self, "nacional"):
            return "Nacional"
        for relacion in ("territorial", "departamental", "municipal"):
            if hasattr(self, relacion):
                return str(getattr(self, relacion).lugar)
        return "sin lugar"


class AsignacionNacional(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="id_channels_assignations_national")
    asignacion = models.OneToOneField(Asignacion, on_delete=models.CASCADE, related_name="nacional", db_column="id_channels_assignations")

    class Meta:
        db_table = "channel_assignations_national"
        verbose_name = "asignación nacional"
        verbose_name_plural = "asignaciones nacionales"

    @property
    def lugar(self) -> str:
        return "Nacional"


class AsignacionTerritorial(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="id_channels_assignations_per_territorialdivision")
    asignacion = models.OneToOneField(Asignacion, on_delete=models.CASCADE, related_name="territorial", db_column="id_channels_assignations")
    lugar = models.ForeignKey(DivisionTerritorial, on_delete=models.PROTECT, db_column="ID_Territorial_Division", verbose_name="división territorial")

    class Meta:
        db_table = "channel_assignations_per_territorialdivision"
        verbose_name = "asignación territorial"
        verbose_name_plural = "asignaciones territoriales"


class AsignacionDepartamental(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="id_channels_assignations_per_departament")
    asignacion = models.OneToOneField(Asignacion, on_delete=models.CASCADE, related_name="departamental", db_column="id_channels_assignations")
    lugar = models.ForeignKey(Departamento, on_delete=models.PROTECT, db_column="ID_departament", verbose_name="departamento")

    class Meta:
        db_table = "channel_assignations_per_departament"
        verbose_name = "asignación departamental"
        verbose_name_plural = "asignaciones departamentales"


class AsignacionMunicipal(models.Model):
    id = models.AutoField("ID", primary_key=True, db_column="id_channels_assignations_per_city")
    asignacion = models.OneToOneField(Asignacion, on_delete=models.CASCADE, related_name="municipal", db_column="id_channels_assignations")
    lugar = models.ForeignKey(Municipio, on_delete=models.PROTECT, db_column="ID_cities", verbose_name="municipio")

    class Meta:
        db_table = "channel_assignations_per_city"
        verbose_name = "asignación municipal"
        verbose_name_plural = "asignaciones municipales"


class EntradaXML(models.Model):
    """Entrada del modelo guardada por un usuario (Gestión de entradas XML)."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="entradas", null=True, blank=True)
    nombre = models.CharField(max_length=120)
    datos = models.JSONField()
    ejemplo = models.BooleanField(default=False, help_text="Entrada de ejemplo del trabajo de grado, visible para todos los usuarios.")
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "entrada XML"
        verbose_name_plural = "entradas XML"
        ordering = ["-creada"]

    def __str__(self) -> str:
        return self.nombre

    @property
    def tipo_lugar_nombre(self) -> str:
        return TIPOS_LUGAR.get(self.datos.get("tipo_lugar"), "?")


class Ejecucion(models.Model):
    """Una iteración del aplicativo por restricciones o del genético (Gestión de salidas XML)."""

    RESTRICCIONES = "restricciones"
    GENETICO = "genetico"
    APLICATIVOS = [(RESTRICCIONES, "Programación por restricciones"), (GENETICO, "Algoritmo genético")]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ejecuciones", null=True, blank=True)
    entrada = models.ForeignKey(EntradaXML, on_delete=models.SET_NULL, null=True, blank=True, related_name="ejecuciones")
    nombre = models.CharField(max_length=120)
    aplicativo = models.CharField(max_length=20, choices=APLICATIVOS)
    iteracion = models.PositiveSmallIntegerField(default=1)
    instancia = models.JSONField()
    parametros = models.JSONField()
    resultado = models.JSONField(null=True, blank=True)
    error = models.TextField(blank=True)
    ejemplo = models.BooleanField(default=False, help_text="Solución de ejemplo del trabajo de grado, visible para todos los usuarios.")
    referencia_tesis = models.JSONField(
        default=dict, blank=True,
        help_text="Tabla de la tesis que reproduce, costo reportado y nota (solo en ejemplos).",
    )
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "salida XML"
        verbose_name_plural = "salidas XML"
        ordering = ["-creada", "iteracion"]

    def __str__(self) -> str:
        return f"{self.nombre} iteración {self.iteracion}"

    @property
    def soluciones(self) -> list:
        return (self.resultado or {}).get("soluciones", [])

    @property
    def mejor(self) -> dict | None:
        return self.soluciones[0] if self.soluciones else None

    def motor_nombre(self) -> str:
        return MOTORES.get(self.parametros.get("motor"), "")

    def estrategia_nombre(self) -> str:
        return ESTRATEGIAS.get(self.parametros.get("estrategia"), "")

    def comparacion(self) -> dict | None:
        """Costo de la tesis frente al obtenido, para los ejemplos con referencia."""
        ref = self.referencia_tesis or {}
        if not ref:
            return None
        obtenido = self.mejor["costos"]["total"] if self.mejor else None
        tesis = ref.get("costo_tesis")
        if ref.get("sin_soluciones"):
            veredicto = "coincide" if obtenido is None else "difiere"
        elif ref.get("cifra_dudosa"):
            veredicto = "dudosa"
        elif tesis is None or obtenido is None:
            veredicto = ""
        elif obtenido == tesis:
            veredicto = "coincide"
        elif obtenido < tesis:
            veredicto = "mejora"
        else:
            veredicto = "peor"
        dif = obtenido - tesis if obtenido is not None and tesis is not None else None
        return {**ref, "obtenido": obtenido, "veredicto": veredicto, "dif": f"{dif:+d}" if dif is not None else "",
                "optimo_obtenido": bool((self.resultado or {}).get("optima")),
                "por_cota": bool((self.resultado or {}).get("optima_por_cota")),
                "por_construccion": bool((self.resultado or {}).get("construccion"))}
