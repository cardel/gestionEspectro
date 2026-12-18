from django import forms
from django.conf import settings
from django.db.models import Q

from .models import BandaFrecuencia, Departamento, DivisionTerritorial, EntradaXML, Municipio, Operador, RangoFrecuencia
from .servicios.instancia import (
    DEPARTAMENTAL,
    ESTRATEGIAS,
    MOTORES,
    MUNICIPAL,
    TERRITORIAL,
    TIPOS_LUGAR,
)
from .servicios.solver import SOLVERS


class Estilo:
    """Clases de Bootstrap para los widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            widget = campo.widget
            if isinstance(widget, forms.CheckboxInput):
                clase = "form-check-input"
            elif isinstance(widget, forms.Select):
                clase = "form-select"
            else:
                clase = "form-control"
            widget.attrs.setdefault("class", clase)


class LugarForm(Estilo, forms.Form):
    tipo_lugar = forms.TypedChoiceField(label="Zona geográfica", choices=list(TIPOS_LUGAR.items()), coerce=int)
    division = forms.ModelChoiceField(DivisionTerritorial.objects.all(), required=False, label="División territorial")
    departamento = forms.ModelChoiceField(Departamento.objects.all(), required=False)
    municipio = forms.ModelChoiceField(Municipio.objects.select_related("departamento"), required=False)

    def clean(self):
        datos = super().clean()
        tipo = datos.get("tipo_lugar")
        campo = {TERRITORIAL: "division", DEPARTAMENTAL: "departamento", MUNICIPAL: "municipio"}.get(tipo)
        if campo and not datos.get(campo):
            self.add_error(campo, "Seleccione el lugar para el tipo de zona elegido.")
        datos["id_lugar"] = datos[campo].pk if campo and datos.get(campo) else 0
        return datos


class GeneradorForm(LugarForm):
    nombre = forms.CharField(max_length=120, label="Nombre de la entrada")
    rango = forms.ModelChoiceField(RangoFrecuencia.objects.select_related("banda"), label="Rango de frecuencia")


class RequerimientoForm(Estilo, forms.Form):
    operador = forms.ModelChoiceField(Operador.objects.all(), required=False)
    canales = forms.IntegerField(min_value=1, max_value=10_000, required=False, label="Canales requeridos")

    def clean(self):
        datos = super().clean()
        if bool(datos.get("operador")) != bool(datos.get("canales")):
            raise forms.ValidationError("Indique operador y número de canales.")
        return datos


class BaseRequerimientos(forms.BaseFormSet):
    def clean(self):
        if any(self.errors):
            return
        vistos = set()
        for form in self.forms:
            operador = form.cleaned_data.get("operador")
            if operador is None:
                continue
            if operador.pk in vistos:
                raise forms.ValidationError(f"El operador {operador} aparece dos veces.")
            vistos.add(operador.pk)
        if not vistos:
            raise forms.ValidationError("Agregue al menos un requerimiento.")

    def requerimientos(self) -> dict[int, int]:
        return {
            f.cleaned_data["operador"].pk: f.cleaned_data["canales"]
            for f in self.forms
            if f.cleaned_data.get("operador")
        }


RequerimientosFormSet = forms.formset_factory(RequerimientoForm, formset=BaseRequerimientos, extra=4, max_num=50)


class SubirEntradaForm(Estilo, forms.Form):
    nombre = forms.CharField(max_length=120)
    archivo = forms.FileField(label="Archivo XML de entrada")

    def clean_archivo(self):
        archivo = self.cleaned_data["archivo"]
        if archivo.size > settings.TAMANO_MAXIMO_XML:
            raise forms.ValidationError("El archivo es demasiado grande.")
        return archivo


class EntradaUsuarioField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.nombre} ({obj.creada:%Y-%m-%d %H:%M})"


class ParametrosComunesForm(Estilo, forms.Form):
    entrada = EntradaUsuarioField(EntradaXML.objects.none(), label="Entrada XML")
    nombre = forms.CharField(max_length=120, label="Nombre de la salida")
    tiempo_ms = forms.IntegerField(label="Tiempo máximo (ms)", min_value=1, max_value=settings.MAX_TIEMPO_MS, initial=2000)
    soluciones = forms.IntegerField(label="Número máximo de soluciones", min_value=1, max_value=1000, initial=10)
    peso_bloques = forms.IntegerField(label="Peso número de bloques (pnb)", min_value=0, max_value=100, initial=33)
    peso_bloque_libre = forms.IntegerField(label="Peso mayor bloque libre (psm)", min_value=0, max_value=100, initial=34)
    peso_inutilizados = forms.IntegerField(label="Peso canales inutilizados (pnc)", min_value=0, max_value=100, initial=33)

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["entrada"].queryset = EntradaXML.objects.filter(Q(usuario=usuario) | Q(ejemplo=True))


class RestriccionesForm(ParametrosComunesForm):
    motor = forms.TypedChoiceField(label="Motor de búsqueda", choices=list(MOTORES.items()), coerce=int, initial=2)
    estrategia = forms.TypedChoiceField(label="Estrategia de distribución", choices=list(ESTRATEGIAS.items()), coerce=int, initial=1)
    solver = forms.ChoiceField(choices=[(s, s) for s in SOLVERS], initial="gecode")
    iteraciones = forms.IntegerField(label="Número de iteraciones", min_value=1, max_value=settings.MAX_ITERACIONES, initial=1)


class IteracionForm(Estilo, forms.Form):
    """Debilidad y flexibilidad de restricciones de una iteración."""

    sin_separacion = forms.BooleanField(required=False, label="No considerar separación")
    sin_tope = forms.BooleanField(required=False, label="No considerar tope")
    no_mantener = forms.BooleanField(required=False, label="No mantener asignación actual de quien solicita")
    operadores_por_canal = forms.IntegerField(min_value=1, max_value=1000, initial=1, required=False,
                                              label="Operadores por canal (R)")

    def clean_operadores_por_canal(self):
        return self.cleaned_data.get("operadores_por_canal") or 1


IteracionesFormSet = forms.formset_factory(
    IteracionForm, extra=settings.MAX_ITERACIONES, max_num=settings.MAX_ITERACIONES, validate_max=True
)


class GeneticoForm(ParametrosComunesForm):
    ejecuciones = forms.IntegerField(label="Número de ejecuciones (n)", min_value=1, max_value=settings.MAX_EJECUCIONES, initial=1)
    poblacion = forms.IntegerField(label="Población inicial (p)", min_value=2, max_value=1000, initial=30)
    cruce = forms.IntegerField(label="Probabilidad de cruce (ec, %)", min_value=0, max_value=100, initial=90)
    mutacion = forms.IntegerField(label="Probabilidad de mutación (em, %)", min_value=0, max_value=100, initial=2)


class ConsultaBandaForm(LugarForm):
    banda = forms.ModelChoiceField(BandaFrecuencia.objects.all(), label="Banda")


class ConsultaOperadorForm(Estilo, forms.Form):
    operador = forms.ModelChoiceField(Operador.objects.all())

