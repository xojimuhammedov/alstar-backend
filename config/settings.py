"""Django settings for the ALSTAR backend.

Every value is read from the environment (`.env`) exactly once, here.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

# --------------------------------------------------------------------------
# Core
# --------------------------------------------------------------------------

APP_ENV = env.str("APP_ENV", default="development")
DEBUG = env.bool("DJANGO_DEBUG", default=APP_ENV == "development")

# A fallback keeps `manage.py` usable in development; production must supply
# its own key so that sessions and JWTs survive a restart.
SECRET_KEY = env.str("DJANGO_SECRET_KEY", default="")
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError(
            "DJANGO_SECRET_KEY majburiy (DEBUG=False). "
            '`python -c "import secrets;print(secrets.token_urlsafe(50))"` bilan yarating.'
        )
    SECRET_KEY = "django-insecure-development-only-key-do-not-use-in-production"

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["*"] if DEBUG else [])
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------

INSTALLED_APPS = [
    # Unfold must precede django.contrib.admin — it overrides the admin
    # templates, and the first app in the list wins template resolution.
    # `BasicAppConfig`, not plain "unfold": the default config's ready() hook
    # overwrites `admin.site` with its own AdminSite, which would silently
    # discard AlstarAdminSite (and with it the dashboard).
    "unfold.apps.BasicAppConfig",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "config.admin.AlstarAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "rest_framework",
    "rest_framework_simplejwt",
    "drf_spectacular",
    "django_filters",
    "corsheaders",
    # Local
    "apps.common",
    "apps.accounts",
    "apps.core",
    "apps.catalog",
    "apps.projects",
    "apps.news",
    "apps.leads",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --------------------------------------------------------------------------
# Database (PostgreSQL)
# --------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": env.str("POSTGRES_HOST", default="localhost"),
        "PORT": env.int("POSTGRES_PORT", default=5432),
        "USER": env.str("POSTGRES_USER", default="postgres"),
        "PASSWORD": env.str("POSTGRES_PASSWORD", default=""),
        "NAME": env.str("POSTGRES_DB", default="alstar_db"),
        "CONN_MAX_AGE": env.int("POSTGRES_CONN_MAX_AGE", default=60),
        "CONN_HEALTH_CHECKS": True,
    }
}

# --------------------------------------------------------------------------
# Auth
# --------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/admin/"
LOGOUT_REDIRECT_URL = "/admin/login/"

# --------------------------------------------------------------------------
# REST framework
# --------------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    # The public site reads content anonymously; writes go through the admin.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.ItemsPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "leads": env.str("LEADS_THROTTLE_RATE", default="10/hour"),
    },
    # How many reverse proxies (nginx = 1) sit in front of Django. With the DRF
    # default (None) the client-controlled X-Forwarded-For header becomes the
    # throttle key, so anyone could bypass the lead limit by changing it.
    "NUM_PROXIES": env.int("NUM_PROXIES", default=0),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", default=60)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_DAYS", default=14)),
    "ROTATE_REFRESH_TOKENS": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "ALSTAR Backend API",
    "DESCRIPTION": (
        "ALSTAR alyuminiy kompozit panellar sayti uchun API. "
        "Barcha kontent so'rovlari `?lang=uz|ru|en` parametrini qabul qiladi: berilsa, "
        "`name_uz/name_ru/name_en` o'rniga bitta `name` maydoni qaytadi."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": "/api",
    "COMPONENT_SPLIT_REQUEST": True,
    "SORT_OPERATIONS": False,
    "SWAGGER_UI_SETTINGS": {"persistAuthorization": True},
}

CORS_ALLOW_ALL_ORIGINS = env.bool("CORS_ALLOW_ALL_ORIGINS", default=DEBUG)
CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:5173", "http://127.0.0.1:5173", "https://alstar.uz"],
)

# --------------------------------------------------------------------------
# Content languages (flat *_uz / *_ru / *_en columns, as in csrtravel-back)
# --------------------------------------------------------------------------

CONTENT_LANGUAGES = ("uz", "ru", "en")
DEFAULT_CONTENT_LANGUAGE = "uz"

# --------------------------------------------------------------------------
# Lead notifications (optional)
# --------------------------------------------------------------------------

TELEGRAM_BOT_TOKEN = env.str("TELEGRAM_BOT_TOKEN", default="")
TELEGRAM_CHAT_ID = env.str("TELEGRAM_CHAT_ID", default="")

# --------------------------------------------------------------------------
# Admin panel theme (django-unfold)
# --------------------------------------------------------------------------


def _sidebar_badge_new_leads(request) -> str | None:
    from apps.leads.models import Lead

    count = Lead.objects.filter(status=Lead.Status.NEW).count()
    return str(count) if count else None


UNFOLD = {
    "SITE_TITLE": "ALSTAR",
    "SITE_HEADER": "ALSTAR",
    "SITE_SUBHEADER": "Sayt boshqaruvi",
    "SITE_SYMBOL": "domain",
    "SITE_URL": env.str("FRONTEND_URL", default="https://alstar.uz"),
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "ENVIRONMENT": "config.admin.environment_callback",
    "DASHBOARD_CALLBACK": "config.admin.dashboard_callback",
    "COLORS": {
        # ALSTAR red (brand accent on the site).
        "primary": {
            "50": "oklch(97.1% 0.013 17.38)",
            "100": "oklch(93.6% 0.032 17.717)",
            "200": "oklch(88.5% 0.062 18.334)",
            "300": "oklch(80.8% 0.114 19.571)",
            "400": "oklch(70.4% 0.191 22.216)",
            "500": "oklch(63.7% 0.237 25.331)",
            "600": "oklch(57.7% 0.245 27.325)",
            "700": "oklch(50.5% 0.213 27.518)",
            "800": "oklch(44.4% 0.177 26.899)",
            "900": "oklch(39.6% 0.141 25.723)",
            "950": "oklch(25.8% 0.092 26.042)",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Boshqaruv",
                "separator": False,
                "items": [
                    {"title": "Dashboard", "icon": "dashboard", "link": "/admin/"},
                    {
                        "title": "Arizalar",
                        "icon": "inbox",
                        "link": "/admin/leads/lead/",
                        "badge": "config.settings._sidebar_badge_new_leads",
                    },
                ],
            },
            {
                "title": "Sayt kontenti",
                "separator": True,
                "items": [
                    {
                        "title": "Mahsulotlar",
                        "icon": "view_in_ar",
                        "link": "/admin/catalog/product/",
                    },
                    {
                        "title": "Tekstura turlari",
                        "icon": "palette",
                        "link": "/admin/catalog/finish/",
                    },
                    {
                        "title": "Ranglar",
                        "icon": "format_paint",
                        "link": "/admin/catalog/finishvariant/",
                    },
                    {"title": "Loyihalar", "icon": "apartment", "link": "/admin/projects/project/"},
                    {"title": "Yangiliklar", "icon": "newspaper", "link": "/admin/news/news/"},
                    {
                        "title": "Texnik markaz",
                        "icon": "description",
                        "link": "/admin/catalog/technicalsection/",
                    },
                    {
                        "title": "Texnik hujjatlar",
                        "icon": "attach_file",
                        "link": "/admin/catalog/technicaldocument/",
                    },
                    {
                        "title": "Sertifikatlar",
                        "icon": "workspace_premium",
                        "link": "/admin/catalog/certificate/",
                    },
                    {"title": "Savol-javob (FAQ)", "icon": "quiz", "link": "/admin/core/faq/"},
                ],
            },
            {
                "title": "Tizim",
                "separator": True,
                "items": [
                    {
                        "title": "Sayt sozlamalari",
                        "icon": "settings",
                        "link": "/admin/core/sitesettings/",
                    },
                    {"title": "Foydalanuvchilar", "icon": "group", "link": "/admin/accounts/user/"},
                    {"title": "API hujjatlari", "icon": "api", "link": "/api/docs/"},
                ],
            },
        ],
    },
}

# --------------------------------------------------------------------------
# Static & media
# --------------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# In development WhiteNoise serves straight from the app folders (no collectstatic).
WHITENOISE_USE_FINDERS = DEBUG
WHITENOISE_AUTOREFRESH = DEBUG
if DEBUG:
    STATIC_ROOT.mkdir(exist_ok=True)

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env.str("MEDIA_ROOT", default=str(BASE_DIR / "media")))

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# --------------------------------------------------------------------------
# Security (production)
# --------------------------------------------------------------------------

if not DEBUG:
    SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=True)
    CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=True)
    SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=False)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=0)
    SECURE_CONTENT_TYPE_NOSNIFF = True

# --------------------------------------------------------------------------
# Locale
# --------------------------------------------------------------------------

LANGUAGE_CODE = env.str("LANGUAGE_CODE", default="uz")
TIME_ZONE = env.str("TIME_ZONE", default="Asia/Tashkent")
USE_I18N = True
USE_TZ = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env.str("LOG_LEVEL", default="INFO")},
}
