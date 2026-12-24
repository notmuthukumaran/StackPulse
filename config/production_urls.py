from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_safe
from django.views.decorators.cache import never_cache
from .urls import urlpatterns as original_patterns


@never_cache
@require_safe
def healthz(request):
    """Minimal readiness check: no credentials, server details or user data."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


urlpatterns = [path("healthz/", healthz, name="healthz"), *original_patterns]
