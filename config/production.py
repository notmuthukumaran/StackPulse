"""Production-only settings. Local manage.py still uses config.settings."""
import os

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F401,F403

DEBUG = False

if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("REPLACE_") or SECRET_KEY in {
    "local-development-only-change-me", "replace-with-local-random-secret"
}:
    raise ImproperlyConfigured("Set a unique SECRET_KEY of at least 50 characters.")
if not os.getenv("DATABASE_URL", "").startswith(("postgres://", "postgresql://")):
    raise ImproperlyConfigured("A PostgreSQL DATABASE_URL is required in production.")

DATABASES = {"default": dj_database_url.parse(os.environ["DATABASE_URL"], conn_max_age=0)}
db_options = DATABASES["default"].setdefault("OPTIONS", {})
if db_options.get("sslmode") not in {"require", "verify-ca", "verify-full"}:
    db_options["sslmode"] = "require"
db_options.setdefault("connect_timeout", 10)

# Explicit domains only. Render injects its own web hostname automatically.
ALLOWED_HOSTS = [
    host.strip() for host in os.getenv("ALLOWED_HOSTS", "").split(",") if host.strip()
]
render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
if render_host and render_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(render_host)
if not ALLOWED_HOSTS or any(host.startswith(".") or "*" in host or "://" in host for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Set exact ALLOWED_HOSTS or use Render's injected web hostname.")

# Deployment is a trusted-user demo, not an unrestricted multi-tenant service.
ALLOW_PUBLIC_SIGNUP = False
MONITOR_RESTRICT_HOSTS = True
if not MONITOR_ALLOWED_HOSTS:
    raise ImproperlyConfigured("Set MONITOR_ALLOWED_HOSTS to approved public hostnames.")

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
# Only enable when the frontend proxy sets and sanitizes this header.
if os.getenv("TRUST_PROXY_SSL_HEADER", "false").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]
SECURE_HSTS_SECONDS = int(os.getenv("HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
INSTALLED_APPS = list(INSTALLED_APPS) + ["drf_spectacular_sidecar"]
SPECTACULAR_SETTINGS = dict(SPECTACULAR_SETTINGS)
SPECTACULAR_SETTINGS.update(
    SWAGGER_UI_DIST="SIDECAR",
    SWAGGER_UI_FAVICON_HREF="SIDECAR",
    REDOC_DIST="SIDECAR",
)
ROOT_URLCONF = "config.production_urls"
