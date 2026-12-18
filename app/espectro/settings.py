"""Configuracion de Django; todo lo sensible llega por variables de entorno."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
RAIZ_REPO = BASE_DIR.parent


def _bool(nombre: str, defecto: bool = False) -> bool:
    return os.environ.get(nombre, str(defecto)).strip().lower() in {"1", "true", "si", "yes", "on"}


def _lista(nombre: str, defecto: str = "") -> list[str]:
    return [v.strip() for v in os.environ.get(nombre, defecto).split(",") if v.strip()]


def _entero(nombre: str, defecto: int) -> int:
    return int(os.environ.get(nombre, defecto))


DEBUG = _bool("DJANGO_DEBUG")
# Demostración pública: cualquiera entra como visitante y los límites de abajo se bajan por entorno.
DEMO = _bool("DEMO")
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Defina DJANGO_SECRET_KEY o active DJANGO_DEBUG para desarrollo")
    from django.core.management.utils import get_random_secret_key

    SECRET_KEY = get_random_secret_key()

ALLOWED_HOSTS = _lista("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = _lista("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "gestion",
]

MIDDLEWARE = [
    "gestion.limites.LimiteDePeticiones",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "espectro.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "gestion.contexto.demo",
            ],
        },
    },
]

WSGI_APPLICATION = "espectro.wsgi.application"


def _base_de_datos() -> dict:
    motor = os.environ.get("DB_ENGINE", "postgresql")
    if motor == "sqlite":
        return {"ENGINE": "django.db.backends.sqlite3", "NAME": os.environ.get("DB_NAME", str(BASE_DIR / "db.sqlite3"))}
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "espectro"),
        "USER": os.environ.get("DB_USER", "espectro"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
    }


DATABASES = {"default": _base_de_datos()}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = Path(os.environ.get("DJANGO_STATIC_ROOT", BASE_DIR / "staticfiles"))
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

LOGIN_URL = "gestion:inicio" if DEMO else "login"
LOGIN_REDIRECT_URL = "gestion:inicio"
LOGOUT_REDIRECT_URL = "gestion:inicio"

SESSION_COOKIE_SECURE = _bool("DJANGO_SECURE_COOKIES")
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
SECURE_CONTENT_TYPE_NOSNIFF = True
if DEMO:
    # Cloud Run termina el HTTPS y avisa con esta cabecera.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 31_536_000
X_FRAME_OPTIONS = "DENY"

DATOS_DUMP = Path(os.environ.get("DATOS_DUMP", RAIZ_REPO / "datos" / "dump.sql"))
SOLVER_MINIZINC = os.environ.get("SOLVER_MINIZINC", "gecode")
MAX_ITERACIONES = _entero("MAX_ITERACIONES", 6)
MAX_TIEMPO_MS = _entero("MAX_TIEMPO_MS", 600_000)
MAX_EJECUCIONES = _entero("MAX_EJECUCIONES", 20)
# Operadores por canales de una entrada nueva; 0 es sin límite.
MAX_CELDAS = _entero("MAX_CELDAS", 0)
# Por dirección y minuto, y cálculos a la vez en todo el servidor; 0 es sin límite.
MAX_PETICIONES_MIN = _entero("MAX_PETICIONES_MIN", 0)
MAX_ENVIOS_MIN = _entero("MAX_ENVIOS_MIN", 0)
MAX_CALCULOS = _entero("MAX_CALCULOS", 0)
TAMANO_MAXIMO_XML = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = TAMANO_MAXIMO_XML

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO")},
}
