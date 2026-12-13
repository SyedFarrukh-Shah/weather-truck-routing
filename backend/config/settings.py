"""Django settings. No database: the app is stateless and proxies third-party APIs."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or ("dev-only-insecure-key" if DEBUG else "")
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is not 1")

ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "trips",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# No models, so no database. Django falls back to a dummy backend.
DATABASES = {}

# DRF imports django.contrib.auth objects unless these are explicitly disabled.
# Needed only to render the Swagger UI page.
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": os.environ.get("API_THROTTLE_RATE", "120/min")},
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Weather-Aware Truck Routing API",
    "DESCRIPTION": "Compare truck routes by the weather the driver will meet, with a 0-48 h corridor forecast.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_AUTHENTICATION": [],
    "TAGS": [
        {"name": "Trips", "description": "Route planning and the corridor forecast."},
        {"name": "Places", "description": "Place search."},
        {"name": "System", "description": "Service status."},
    ],
}

# Static files: the built React app (frontend/dist) is collected under /static/
# and served by WhiteNoise. Vite's production `base` must equal STATIC_URL.
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.exists() else []
STORAGES = {
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Third-party services
TOMTOM_API_KEY = os.environ.get("TOMTOM_API_KEY", "")
GEOCODE_COUNTRY_SET = os.environ.get("GEOCODE_COUNTRY_SET", "US,CA")
WEATHER_CACHE_TTL_S = int(os.environ.get("WEATHER_CACHE_TTL_S", "1800"))

# Accepted departure window, relative to "now". Departure + 48h of heatmap
# must stay inside the 14 days we request from Open-Meteo.
DEPARTURE_PAST_HOURS = 1
DEPARTURE_FUTURE_DAYS = 11

# Empty tractor and trailer. Routing needs the whole vehicle's weight; the risk
# load rules use the cargo weight alone.
TRUCK_TARE_LBS = int(os.environ.get("TRUCK_TARE_LBS", "35000"))

# Most locations one plan (checkpoints plus heatmap) may ask the weather service
# for. Open-Meteo's free tier allows 600 per minute.
WEATHER_LOCATION_BUDGET = int(os.environ.get("WEATHER_LOCATION_BUDGET", "450"))

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}
