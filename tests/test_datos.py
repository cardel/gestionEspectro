from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from gestion import models as m
from gestion.servicios.volcado import leer_bloques

pytestmark = pytest.mark.django_db

FILAS = {
    m.DivisionTerritorial: 6, m.Departamento: 33, m.Municipio: 1098, m.BandaFrecuencia: 8,
    m.RangoFrecuencia: 108, m.Canal: 7386, m.Operador: 76, m.Servicio: 42, m.ServicioPorRango: 1106,
    m.ServicioPorOperador: 184, m.Asignacion: 89, m.AsignacionNacional: 32, m.AsignacionTerritorial: 16,
    m.AsignacionDepartamental: 17, m.AsignacionMunicipal: 24,
}


@pytest.mark.parametrize(("modelo", "filas"), FILAS.items(), ids=lambda v: getattr(v, "__name__", str(v)))
def test_filas_por_tabla(modelo, filas):
    assert modelo.objects.count() == filas


def test_datos_de_referencia():
    assert m.Departamento.objects.get(pk=13).nombre == "Chocó"
    rango = m.RangoFrecuencia.objects.get(pk=3)
    assert (rango.nombre, rango.banda_id, rango.numero_canales, rango.tope) == ("6501-6522 kHz", 4, 8, 5)
    assert rango.canales.count() == 8
    assert m.Operador.objects.get(pk=4).nombre == "Olimpica Stereo"


def test_cada_asignacion_tiene_un_solo_lugar():
    for asig in m.Asignacion.objects.select_related("nacional", "territorial", "departamental", "municipal"):
        lugares = [hasattr(asig, r) for r in ("nacional", "territorial", "departamental", "municipal")]
        assert sum(lugares) == 1
        assert asig.ambito() != "sin lugar"


def test_textos_sin_relleno():
    assert not m.Operador.objects.filter(nombre__endswith=" ").exists()
    assert str(m.Municipio.objects.get(pk=1)) == "Medellín (Antioquia)"


def test_str_de_modelos():
    canal = m.Canal.objects.select_related("rango").get(rango_id=3, numero=1)
    assert str(canal).endswith("canal 1")
    asig = m.Asignacion.objects.select_related("nacional").filter(nacional__isnull=False).first()
    assert "Nacional" in str(asig)
    assert str(m.BandaFrecuencia.objects.get(pk=1)).startswith("Very Low")
    assert str(m.DivisionTerritorial.objects.get(pk=1))
    assert str(m.Servicio.objects.first())
    assert m.AsignacionNacional.objects.first().lugar == "Nacional"


def test_carga_es_idempotente():
    salida = StringIO()
    call_command("cargar_datos", stdout=salida)
    assert "ya tiene datos" in salida.getvalue()


def test_recarga_y_secuencias():
    call_command("cargar_datos", "--reiniciar", stdout=StringIO())
    assert m.Canal.objects.count() == 7386
    nuevo = m.Operador.objects.create(nombre="Operador de prueba")
    assert nuevo.pk > 76


def test_archivo_inexistente(tmp_path):
    with pytest.raises(CommandError):
        call_command("cargar_datos", "--reiniciar", archivo=tmp_path / "no.sql")


def test_volcado_con_escapes(tmp_path):
    archivo = tmp_path / "v.sql"
    archivo.write_text("COPY t (a, b) FROM stdin;\n1\tuno\\tdos\n2\t\\N\n\\.\n", encoding="utf-8")
    assert leer_bloques(archivo) == {"t": [{"a": "1", "b": "uno\tdos"}, {"a": "2", "b": None}]}


def test_volcado_con_columnas_de_mas(tmp_path):
    archivo = tmp_path / "v.sql"
    archivo.write_text("COPY t (a) FROM stdin;\n1\t2\n\\.\n", encoding="utf-8")
    with pytest.raises(ValueError):
        leer_bloques(archivo)


def test_crear_roles():
    salida = StringIO()
    call_command("crear_roles", stdout=salida)
    assert "Administrador del espectro" in salida.getvalue()
