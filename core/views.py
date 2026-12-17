import datetime

from django.conf import settings
from django.db import connection
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .styleguide import STYLEGUIDE_AREAS, STYLEGUIDE_INSIGHTS, STYLEGUIDE_SWATCHES


@require_safe
def home(request):
    # Temporary holding page until the redesigned site lands (Phase 4).
    return render(request, "core/home.html")


@never_cache
@require_safe
def healthz(request):
    """Liveness + database check, used to verify each deployment."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:  # noqa: BLE001 - report any DB failure as unhealthy
        return JsonResponse({"status": "error", "database": "unreachable"}, status=503)
    return JsonResponse({"status": "ok", "database": connection.vendor})


@require_safe
def robots_txt(request):
    lines = ["User-agent: *", "Disallow: /admin/", "Disallow: /styleguide/", ""]
    return HttpResponse("\n".join(lines), content_type="text/plain")


@require_safe
def styleguide(request):
    """Internal component gallery. Staff, DEBUG, or DJANGO_STYLEGUIDE_PUBLIC only."""
    allowed = settings.DEBUG or settings.STYLEGUIDE_PUBLIC or request.user.is_staff
    if not allowed:
        raise Http404
    today = datetime.date.today()
    insights = [{**item, "date": today - datetime.timedelta(days=9 * i)} for i, item in enumerate(STYLEGUIDE_INSIGHTS)]
    context = {"swatches": STYLEGUIDE_SWATCHES, "sample_areas": STYLEGUIDE_AREAS, "sample_insights": insights}
    response = render(request, "core/styleguide.html", context)
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
