"""
Django settings for the Okech K & Co Advocates site.

All environment-specific values come from environment variables (see
.env.example). Locally they can be placed in `.env.local`; on Vercel they are
set as project environment variables.
"""

import re
from pathlib import Path

import environ
from django.templatetags.static import static
from django.urls import reverse

from core.static_headers import add_cdn_cache_headers

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env.local", overwrite=False)

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
DEBUG = env.bool("DJANGO_DEBUG", default=False)
SECRET_KEY = env(
    "DJANGO_SECRET_KEY",
    default="django-insecure-local-dev-only" if DEBUG else environ.Env.NOTSET,
)

# Vercel sets VERCEL_ENV to "production", "preview" or "development".
VERCEL_ENV = env("VERCEL_ENV", default="")
SITE_DOMAIN = env("SITE_DOMAIN", default="okechk.co.ke")

ALLOWED_HOSTS = env.list(
    "DJANGO_ALLOWED_HOSTS",
    default=[SITE_DOMAIN, f"www.{SITE_DOMAIN}", ".vercel.app", "localhost", "127.0.0.1"],
)
CSRF_TRUSTED_ORIGINS = env.list(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    default=[f"https://{SITE_DOMAIN}", f"https://www.{SITE_DOMAIN}", "https://*.vercel.app"],
)

INSTALLED_APPS = [
    # Unfold must come before django.contrib.admin.
    "unfold",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "unfold.contrib.import_export",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    # Third party
    "solo",
    "storages",
    "anymail",
    "django_tailwind_cli",
    "django_prose_editor",
    "import_export",
    # Project
    "core",
    "firm",
    "insights",
    "leads",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.SecurityHeadersMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.RedirectFallbackMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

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
                "core.context_processors.site",
                "core.context_processors.navigation",
                "core.context_processors.footer",
            ],
        },
    },
]

# ---------------------------------------------------------------------------
# Database (Supabase Postgres)
#
# The app connects through Supabase's *transaction* pooler (port 6543), which
# suits serverless functions. That mode cannot keep server-side cursors or
# long-lived connections, so both are switched off. Migrations should use the
# direct/session connection instead (see .github/workflows/migrate.yml).
# ---------------------------------------------------------------------------
DATABASES = {
    "default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
}
_db = DATABASES["default"]
if _db["ENGINE"] == "django.db.backends.postgresql":
    _db["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=0)
    _db["CONN_HEALTH_CHECKS"] = True
    _db.setdefault("OPTIONS", {})
    _db["OPTIONS"].setdefault("sslmode", env("DB_SSLMODE", default="require" if not DEBUG else "prefer"))
    if env.bool("DB_TRANSACTION_POOLER", default=str(_db.get("PORT")) == "6543"):
        _db["DISABLE_SERVER_SIDE_CURSORS"] = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Staff sign in through /admin/; there is no public account area.
LOGIN_URL = "admin:login"
LOGIN_REDIRECT_URL = "admin:index"

LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files (built with collectstatic at deploy time, served by WhiteNoise
# with hashed, long-cached filenames)
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Let Vercel's CDN keep hashed static files for a year (core/static_headers.py).
WHITENOISE_ADD_HEADERS_FUNCTION = add_cdn_cache_headers
STATICFILES_DIRS = [BASE_DIR / "static"]

# ---------------------------------------------------------------------------
# Tailwind CSS (standalone CLI, no Node). `manage.py tailwind build` compiles
# assets/css/site.css into static/css/site.css before collectstatic. The
# binary lives outside the project so it never ends up in the Vercel function.
# ---------------------------------------------------------------------------
TAILWIND_CLI_VERSION = "4.3.5"
TAILWIND_CLI_SRC_CSS = "assets/css/site.css"
TAILWIND_CLI_DIST_CSS = "css/site.css"
TAILWIND_CLI_PATH = env("TAILWIND_CLI_PATH", default=str(Path.home() / ".cache" / "tailwindcss"))
TAILWIND_CLI_AUTOMATIC_DOWNLOAD = True

# Internal pages (component styleguide) are visible to staff, in DEBUG, or
# when this flag is set (e.g. on protected preview deployments).
STYLEGUIDE_PUBLIC = env.bool("DJANGO_STYLEGUIDE_PUBLIC", default=False)

# ---------------------------------------------------------------------------
# Media (Cloudflare R2 through its S3-compatible API)
#
# - "default": public bucket for images and public PDFs, served from
#   R2_PUBLIC_DOMAIN (e.g. media.okechk.co.ke) without signed URLs.
# - "private": private bucket for gated files such as the firm profile; files
#   are only reachable through short-lived presigned URLs.
# Without R2 credentials (local development) files go to MEDIA_ROOT on disk.
# ---------------------------------------------------------------------------
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

R2_ACCOUNT_ID = env("R2_ACCOUNT_ID", default="")


def bare_host(value):
    """Reduce a pasted URL such as "https://pub-x.r2.dev/" to its host name."""
    return re.sub(r"^https?://|/+$", "", value.strip())


R2_PUBLIC_DOMAIN = bare_host(env("R2_PUBLIC_DOMAIN", default=f"media.{SITE_DOMAIN}"))
STATIC_STORAGE = {
    "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    if not DEBUG
    else "django.contrib.staticfiles.storage.StaticFilesStorage",
}

if R2_ACCOUNT_ID:
    from botocore.config import Config as BotoConfig

    _r2_common = {
        "access_key": env("R2_ACCESS_KEY_ID"),
        "secret_key": env("R2_SECRET_ACCESS_KEY"),
        "endpoint_url": f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
        "region_name": "auto",
        "signature_version": "s3v4",
        "file_overwrite": False,
        # Only send checksums when an operation requires them (R2 compatibility).
        "client_config": BotoConfig(
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    }
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                **_r2_common,
                "bucket_name": env("R2_PUBLIC_BUCKET", default="okechk-media"),
                "custom_domain": R2_PUBLIC_DOMAIN,
                "querystring_auth": False,
                "object_parameters": {"CacheControl": "public, max-age=31536000, immutable"},
            },
        },
        "private": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                **_r2_common,
                "bucket_name": env("R2_PRIVATE_BUCKET", default="okechk-private"),
                "querystring_auth": True,
                "querystring_expire": 600,
            },
        },
        "staticfiles": STATIC_STORAGE,
    }
else:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "private": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {"location": BASE_DIR / "media-private", "base_url": "/media-private/"},
        },
        "staticfiles": STATIC_STORAGE,
    }

# ---------------------------------------------------------------------------
# Email (Mailgun via Anymail; console output when no API key is set)
# ---------------------------------------------------------------------------
if env("MAILGUN_API_KEY", default=""):
    EMAIL_BACKEND = "anymail.backends.mailgun.EmailBackend"
    ANYMAIL = {
        "MAILGUN_API_KEY": env("MAILGUN_API_KEY"),
        "MAILGUN_SENDER_DOMAIN": env("MAILGUN_DOMAIN", default=f"mg.{SITE_DOMAIN}"),
        # EU-hosted Mailgun domains use https://api.eu.mailgun.net/v3
        "MAILGUN_API_URL": env("MAILGUN_API_URL", default="https://api.mailgun.net/v3"),
    }
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default=f"Okech K & Co Advocates <no-reply@{SITE_DOMAIN}>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# Where enquiry and lead notifications go.
NOTIFY_EMAILS = env.list("NOTIFY_EMAILS", default=[f"litigation@{SITE_DOMAIN}"])

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

# Content Security Policy for the public site (core.middleware). Alpine.js
# evaluates its x-* expressions, hence 'unsafe-eval'; the one inline script
# carries a per-request nonce. Uploaded images come from R2's public domain.
CSP_IMG_HOSTS = [f"https://{R2_PUBLIC_DOMAIN}"] if R2_ACCOUNT_ID else []
CSP_FRAME_HOSTS = ["https://www.google.com", "https://maps.google.com"]
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()"
if not DEBUG:
    SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = env.int("DJANGO_HSTS_SECONDS", default=60 * 60 * 24 * 30)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False

# HSTS preload is a hard-to-undo commitment for the whole domain; opt in later
# once every subdomain is HTTPS-only.
SILENCED_SYSTEM_CHECKS = ["security.W021"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("DJANGO_LOG_LEVEL", default="INFO")},
}

# ---------------------------------------------------------------------------
# Unfold admin theme
#
# primary: merlot scale; 950 is the brand Burgundy (#4A0404, oklch 0.25 0.12 25)
# base:    neutrals tinted toward the brand Midnight Blue; 950 is #0F172A
# ---------------------------------------------------------------------------
_ENV_LABELS = {
    "production": None,
    "preview": ["Preview", "warning"],
    "development": ["Development", "info"],
}


def environment_callback(request):
    if DEBUG:
        return ["Local", "info"]
    return _ENV_LABELS.get(VERCEL_ENV)


# Links are callables, not reverse_lazy(): Vercel's build reads (and
# serialises) settings before Django is set up, so nothing here may resolve
# URLs at import time.
def _nav(title, icon, app_label, model, query="", badge=None):
    """Sidebar link to a model's changelist, shown only to users who may view it.

    Links are callables (resolved per request) because Vercel's builder reads
    these settings before Django is set up, so URLs cannot be reversed here.
    """
    item = {
        "title": title,
        "icon": icon,
        "link": lambda request: reverse(f"admin:{app_label}_{model}_changelist") + query,
        "permission": lambda request: request.user.has_perm(f"{app_label}.view_{model}"),
    }
    if badge:
        item["badge"] = badge
    return item


UNFOLD = {
    "SITE_TITLE": "Okech K & Co Dashboard",
    "SITE_HEADER": "Okech K & Co",
    "SITE_SUBHEADER": "Advocates",
    "SITE_URL": "/",
    # A transparent/SVG logo replaces the symbol + text in Phase 3.
    "SITE_SYMBOL": "balance",
    "SITE_FAVICONS": [
        {"rel": "icon", "sizes": "any", "type": "image/x-icon", "href": lambda request: static("favicon.ico")},
    ],
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": True,
    "ENVIRONMENT": "config.settings.environment_callback",
    "BORDER_RADIUS": "4px",
    "COLORS": {
        "base": {
            "50": "oklch(98.5% 0.003 260)",
            "100": "oklch(96.5% 0.006 260)",
            "200": "oklch(92.5% 0.012 260)",
            "300": "oklch(87% 0.02 260)",
            "400": "oklch(70.5% 0.03 260)",
            "500": "oklch(55% 0.035 260)",
            "600": "oklch(45% 0.04 260)",
            "700": "oklch(37% 0.04 260)",
            "800": "oklch(28% 0.04 260)",
            "900": "oklch(21% 0.04 260)",
            "950": "oklch(18% 0.04 260)",
        },
        "primary": {
            "50": "oklch(97.1% 0.013 20)",
            "100": "oklch(93.6% 0.032 20)",
            "200": "oklch(88.5% 0.06 20)",
            "300": "oklch(78% 0.11 20)",
            "400": "oklch(66% 0.16 20)",
            "500": "oklch(54% 0.17 20)",
            "600": "oklch(45% 0.16 20)",
            "700": "oklch(38% 0.14 21)",
            "800": "oklch(32% 0.125 22)",
            "900": "oklch(28% 0.12 24)",
            "950": "oklch(25% 0.12 25)",
        },
    },
    "DASHBOARD_CALLBACK": "core.dashboard.dashboard_callback",
    "STYLES": [lambda request: static("admin/okech.css")],
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Overview",
                "items": [
                    {"title": "Dashboard", "icon": "dashboard", "link": lambda request: reverse("admin:index")},
                    {"title": "View website", "icon": "open_in_new", "link": "/", "active": False},
                ],
            },
            {
                "title": "Insights",
                "separator": True,
                "items": [
                    _nav("All insights", "article", "insights", "insight"),
                    _nav("Awaiting review", "rate_review", "insights", "insight", query="?status__exact=in_review"),
                    _nav("Drafts", "edit_note", "insights", "insight", query="?status__exact=draft"),
                    _nav("Tags", "sell", "insights", "tag"),
                ],
            },
            {
                "title": "Firm",
                "separator": True,
                "items": [
                    _nav("Practice areas", "balance", "firm", "practicearea"),
                    _nav("Sectors", "domain", "firm", "sector"),
                    _nav("Team", "groups", "firm", "teammember"),
                ],
            },
            {
                "title": "Leads",
                "separator": True,
                "items": [
                    _nav("Enquiries", "mail", "leads", "enquiry", badge="core.dashboard.new_enquiries_badge"),
                    _nav("Profile downloads", "download", "leads", "profiledownload"),
                    _nav("Subscribers", "mark_email_read", "leads", "subscriber"),
                ],
            },
            {
                "title": "Settings",
                "separator": True,
                "items": [
                    {
                        "title": "Site settings",
                        "icon": "tune",
                        "link": lambda request: reverse("admin:core_sitesettings_change"),
                        "permission": lambda request: request.user.has_perm("core.view_sitesettings"),
                    },
                    _nav("Pages", "article", "core", "page"),
                    _nav("Redirects", "alt_route", "core", "redirect"),
                    _nav("Users", "person", "auth", "user"),
                    _nav("Groups and roles", "badge", "auth", "group"),
                ],
            },
        ],
    },
}
