import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')
SECRET_KEY = os.getenv('SECRET_KEY', 'local-development-only-change-me')
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','rest_framework','monitors']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
if os.getenv('DB_NAME'):
    DATABASES['default'] = {'ENGINE':'django.db.backends.postgresql','NAME':os.environ['DB_NAME'],'USER':os.getenv('DB_USER','postgres'),'PASSWORD':os.getenv('DB_PASSWORD',''),'HOST':os.getenv('DB_HOST','127.0.0.1'),'PORT':os.getenv('DB_PORT','5432')}
AUTH_PASSWORD_VALIDATORS = [{'NAME':'django.contrib.auth.password_validation.'+n} for n in ['UserAttributeSimilarityValidator','MinimumLengthValidator','CommonPasswordValidator','NumericPasswordValidator']]
TIME_ZONE = 'Asia/Kolkata'
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

TEMPLATES[0]['OPTIONS']['context_processors'].append('monitors.notification_views.unread')
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND','django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST','smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT','587'))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS','True').lower() == 'true'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER','')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD','')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL',EMAIL_HOST_USER or 'stackpulse@example.com')
EMAIL_TIMEOUT = 10
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN','')

# Phase 5 REST API
INSTALLED_APPS.append('drf_spectacular')
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}
SPECTACULAR_SETTINGS = {'TITLE': 'StackPulse API', 'VERSION': '1.0.0', 'SERVE_INCLUDE_SCHEMA': False}


# Phase 7: trusted deployment defaults. Development remains unchanged.
ALLOW_PUBLIC_SIGNUP = os.getenv('ALLOW_PUBLIC_SIGNUP', str(DEBUG)).lower() == 'true'
MONITOR_RESTRICT_HOSTS = os.getenv('MONITOR_RESTRICT_HOSTS', str(not DEBUG)).lower() == 'true'
MONITOR_ALLOWED_HOSTS = {
    item.strip().rstrip('.').encode('idna').decode('ascii').lower()
    for item in os.getenv('MONITOR_ALLOWED_HOSTS', '').split(',') if item.strip()
}
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = ['rest_framework.throttling.UserRateThrottle']
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {'user': '120/min'}
if not DEBUG:
    from django.core.exceptions import ImproperlyConfigured
    if SECRET_KEY in ('local-development-only-change-me', 'replace-with-local-random-secret') or len(SECRET_KEY) < 50:
        raise ImproperlyConfigured('Set a unique, random SECRET_KEY of at least 50 characters in production.')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True

TEMPLATES[0]['OPTIONS']['context_processors'].append('monitors.security.template_policy')
SPECTACULAR_SETTINGS['SERVE_PERMISSIONS'] = ['rest_framework.permissions.IsAuthenticated']
