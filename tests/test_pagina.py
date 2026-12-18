"""La página calcula en JavaScript lo mismo que los servicios de la aplicación."""

import json
import shutil
import subprocess

import pytest

from gestion.servicios import costos
from gestion.servicios import ejemplos as ej

from .conftest import RAIZ

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="falta node")
DZN = sorted(ej.DIRECTORIO_DATOS.glob("*.dzn"))


@pytest.fixture(scope="module")
def pagina():
    orden = ["node", str(RAIZ / "tests" / "pagina.mjs"), *map(str, DZN)]
    return json.loads(subprocess.run(orden, check=True, capture_output=True, text=True).stdout)


@pytest.mark.parametrize("ruta", DZN, ids=lambda r: r.stem)
def test_misma_instancia_costos_y_cota(pagina, ruta, tmp_path):
    js = pagina["instancias"][str(ruta)]
    copia = tmp_path / "copia.dzn"
    copia.write_text(js["dzn"], encoding="utf-8")
    inst, opciones = ej.instancia_y_opciones(ruta)
    assert ej.instancia_y_opciones(copia) == (inst, opciones)
    for prueba in js["pruebas"]:
        c = costos.calcular(inst, opciones, dict(zip(inst.operadores, prueba["x"])))
        assert prueba["partes"] == [c.bloques, c.dif_bloque_libre, c.inutilizados]
        assert prueba["total"] == c.total
    assert js["cota"] == ej.cota_banda_vacia(inst, opciones)
    if js["cota"] is not None:
        x = dict(zip(inst.operadores, js["pruebas"][0]["x"]))
        assert x == ej.construccion_banda_vacia(inst, opciones)
        if js["motivo"] is None:
            assert costos.violaciones(inst, opciones, x) == []


def test_motivo_solo_en_las_infactibles(pagina):
    con_motivo = {ruta.stem for ruta in DZN if pagina["instancias"][str(ruta)]["motivo"]}
    assert con_motivo == {e["clave"] for e in ej.EJEMPLOS if e.get("sin_soluciones")}


def test_costos_de_la_tesis(pagina):
    tesis = {e["clave"]: None if e.get("cifra_dudosa") else e["costo_tesis"] for e in ej.EJEMPLOS}
    assert pagina["ejemplos"]
    for clave, _, costo in pagina["ejemplos"]:
        assert costo == tesis[clave]


def test_lista_de_canales(pagina):
    assert pagina["canales"] == ["", "3", "1-4, 9"]
    assert pagina["rechaza"] == ["0", "11", "4-2", "a"]
