import os
import shutil
import subprocess
from pathlib import Path

import pytest
from django.core.management import call_command

RAIZ = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
BINARIO_GENETICO = RAIZ / "genetico" / "genetico"


def pytest_configure(config):
    os.environ.setdefault("GENETICO_BIN", str(BINARIO_GENETICO))


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("cargar_datos", verbosity=0)
        call_command("crear_roles", verbosity=0)


@pytest.fixture(scope="session")
def binario_genetico() -> Path:
    if not BINARIO_GENETICO.exists():
        if shutil.which("make") is None:
            pytest.skip("falta make para compilar el genetico")
        subprocess.run(["make", "-C", str(RAIZ / "genetico")], check=True, capture_output=True)
    return BINARIO_GENETICO


@pytest.fixture
def entrada1():
    from gestion.servicios.xml_compat import leer_entrada

    return leer_entrada((FIXTURES / "entrada1.xml").read_bytes())


def hay_solver(nombre: str) -> bool:
    import minizinc

    try:
        minizinc.Solver.lookup(nombre)
    except LookupError:
        return False
    return True
