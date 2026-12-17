import datetime

from django.conf import settings
from django.db import DatabaseError, connection
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from firm.models import PracticeArea, Sector
from insights.models import Insight

from .models import Page, SiteSettings
from .styleguide import STYLEGUIDE_AREAS, STYLEGUIDE_INSIGHTS, STYLEGUIDE_SWATCHES

# The four pillars from the previous site's "Our ethos" section.
VALUES = [
    {
        "icon": "scale",
        "title": "Technical Precision",
        "text": "Law is an exact science. We rely on rigorous research to ensure every opinion is legally sound.",
    },
    {
        "icon": "shield",
        "title": "Preventive Strategy",
        "text": "We are proactive, not reactive. We identify and neutralise risks before they escalate into disputes.",
    },
    {
        "icon": "clock",
        "title": "Commercial Agility",
        "text": "Business moves fast. We leverage technology to reduce turnaround times without compromising quality.",
    },
    {
        "icon": "gavel",
        "title": "Absolute Integrity",
        "text": "Trust is our currency. We operate with total transparency regarding fees, timelines, and prospects.",
    },
]

# "Who we are" commitments.
COMMITMENTS = [
    {
        "icon": "message-circle",
        "title": "Responsive Communication",
        "text": "Real-time updates and a “fast approach” policy to eliminate bureaucratic barriers.",
    },
    {
        "icon": "shield",
        "title": "Absolute Confidentiality",
        "text": "Strict information security protocols to safeguard sensitive commercial and personal data.",
    },
    {
        "icon": "book-open",
        "title": "Knowledge Partnership",
        "text": "Bespoke legal training and workshops to keep your business ahead of the legal curve.",
    },
]


@require_safe
def home(request):
    # Same fallback as the `site` context processor: an outage must not take
    # the home page (and the firm's contact details) down with it.
    try:
        site = SiteSettings.get_solo()
    except DatabaseError:
        site = SiteSettings()
    founder = site.founder if site.founder_id and site.founder.is_active else None
    context = {
        "areas": PracticeArea.objects.active().prefetch_related("services"),
        "sectors": Sector.objects.active(),
        "founder": founder,
        "insights": Insight.objects.published().prefetch_related("authors").order_by("-published_at")[:3],
        "values": VALUES,
        "commitments": COMMITMENTS,
    }
    return render(request, "core/home.html", context)


@require_safe
def page(request, slug):
    page_obj = get_object_or_404(Page, slug=slug, is_published=True)
    return render(request, "core/page.html", {"page": page_obj})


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
    sitemap = request.build_absolute_uri("/sitemap.xml")
    lines = ["User-agent: *", "Disallow: /admin/", "Disallow: /styleguide/", "Disallow: /insights/preview/"]
    lines += [f"Sitemap: {sitemap}", ""]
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
