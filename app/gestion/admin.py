from django import forms
from django.contrib import admin
from django.db import transaction

from . import models as m


class SinBorrar:
    """El documento no permite eliminar operadores, servicios ni rangos (tabla 8.2)."""

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(m.DivisionTerritorial)
class DivisionTerritorialAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre")
    search_fields = ("nombre",)


@admin.register(m.Departamento)
class DepartamentoAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "division")
    list_filter = ("division",)
    search_fields = ("nombre",)


@admin.register(m.Municipio)
class MunicipioAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "departamento")
    list_filter = ("departamento__division",)
    search_fields = ("nombre", "departamento__nombre")
    list_select_related = ("departamento",)


@admin.register(m.BandaFrecuencia)
class BandaFrecuenciaAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "rango", "longitud_onda")


class ServicioPorOperadorInline(admin.TabularInline):
    model = m.ServicioPorOperador
    extra = 1
    autocomplete_fields = ("servicio",)


@admin.register(m.Operador)
class OperadorAdmin(SinBorrar, admin.ModelAdmin):
    list_display = ("id", "nombre")
    search_fields = ("nombre",)
    inlines = [ServicioPorOperadorInline]


@admin.register(m.Servicio)
class ServicioAdmin(SinBorrar, admin.ModelAdmin):
    list_display = ("id", "nombre")
    search_fields = ("nombre", "descripcion")


class ServicioPorRangoInline(admin.TabularInline):
    model = m.ServicioPorRango
    extra = 1
    autocomplete_fields = ("servicio",)


class RangoNuevoForm(forms.ModelForm):
    """Creacion de un rango con sus canales; formulas de insertFrecuencyRank.php."""

    descripcion_canal = forms.CharField(max_length=128, required=False, label="Descripción de los canales")
    base_tx = forms.IntegerField(label="Frecuencia base Tx (Hz)")
    multiplicador_tx = forms.IntegerField(label="Multiplicador Tx", initial=1)
    divisor_tx = forms.IntegerField(label="Divisor Tx", initial=1, min_value=1)
    multiplicador1_rx = forms.IntegerField(label="Multiplicador 1 Rx", initial=1)
    divisor1_rx = forms.IntegerField(label="Divisor 1 Rx", initial=1, min_value=1)
    multiplicador2_rx = forms.IntegerField(label="Multiplicador 2 Rx", initial=0)
    corrimiento_rx = forms.IntegerField(label="Corrimiento Rx (Hz)", initial=0)
    divisor2_rx = forms.IntegerField(label="Divisor 2 Rx", initial=1, min_value=1)

    class Meta:
        model = m.RangoFrecuencia
        fields = ["nombre", "banda", "descripcion", "tope", "frecuencia_inicio_hz", "frecuencia_fin_hz",
                  "numero_canales", "separacion"]

    def canales(self, rango: m.RangoFrecuencia) -> list[m.Canal]:
        d = self.cleaned_data
        lista = []
        for n in range(1, rango.numero_canales + 1):
            tx = d["base_tx"] + n * d["multiplicador_tx"] // d["divisor_tx"]
            rx = (d["multiplicador1_rx"] * d["base_tx"] // d["divisor1_rx"]
                  + n * d["multiplicador2_rx"] * d["corrimiento_rx"] // d["divisor2_rx"])
            lista.append(m.Canal(rango=rango, numero=n, descripcion=d["descripcion_canal"], frecuencia_tx=tx, frecuencia_rx=rx))
        return lista


@admin.register(m.RangoFrecuencia)
class RangoFrecuenciaAdmin(SinBorrar, admin.ModelAdmin):
    list_display = ("id", "nombre", "banda", "numero_canales", "separacion", "tope")
    list_filter = ("banda",)
    search_fields = ("nombre", "descripcion")
    inlines = [ServicioPorRangoInline]

    def get_form(self, request, obj=None, change=False, **kwargs):
        if obj is None:
            kwargs["form"] = RangoNuevoForm
        return super().get_form(request, obj, change=change, **kwargs)

    def get_readonly_fields(self, request, obj=None):
        return ("numero_canales",) if obj else ()

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and isinstance(form, RangoNuevoForm):
            m.Canal.objects.bulk_create(form.canales(obj))


@admin.register(m.Canal)
class CanalAdmin(admin.ModelAdmin):
    list_display = ("id", "rango", "numero", "frecuencia_tx", "frecuencia_rx", "reservado", "inutilizable")
    list_filter = ("reservado", "inutilizable", "rango__banda")
    list_editable = ("reservado", "inutilizable")
    search_fields = ("rango__nombre",)
    list_select_related = ("rango",)
    readonly_fields = ("rango", "numero")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class NacionalInline(admin.StackedInline):
    model = m.AsignacionNacional
    max_num = 1


class TerritorialInline(admin.StackedInline):
    model = m.AsignacionTerritorial
    max_num = 1


class DepartamentalInline(admin.StackedInline):
    model = m.AsignacionDepartamental
    max_num = 1


class MunicipalInline(admin.StackedInline):
    model = m.AsignacionMunicipal
    max_num = 1
    autocomplete_fields = ("lugar",)


@admin.register(m.Asignacion)
class AsignacionAdmin(admin.ModelAdmin):
    list_display = ("id", "operador", "canal", "ambito")
    list_filter = ("canal__rango__banda",)
    search_fields = ("operador__nombre", "canal__rango__nombre")
    autocomplete_fields = ("operador",)
    raw_id_fields = ("canal",)
    inlines = [NacionalInline, TerritorialInline, DepartamentalInline, MunicipalInline]
    list_select_related = ("operador", "canal__rango", "nacional", "territorial__lugar", "departamental__lugar", "municipal__lugar")


@admin.register(m.EntradaXML)
class EntradaXMLAdmin(admin.ModelAdmin):
    list_display = ("nombre", "usuario", "ejemplo", "creada")
    list_filter = ("ejemplo", "usuario")
    readonly_fields = ("datos",)


@admin.register(m.Ejecucion)
class EjecucionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "iteracion", "aplicativo", "usuario", "ejemplo", "creada")
    list_filter = ("aplicativo", "ejemplo", "usuario")
    readonly_fields = ("instancia", "parametros", "resultado", "error")
