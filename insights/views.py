"""Insights: the magazine-style index (with HTMX filters), topic and author pages,
the article page and signed draft previews."""

from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.views.decorators.vary import vary_on_headers

from core.models import SiteSettings
from firm.models import PracticeArea, TeamMember
from leads.forms import NewsletterForm

from .content import citation, share_links, with_contents
from .forms import InsightFilterForm
from .models import Insight
from .preview import read_token

PER_PAGE = 9
RELATED = 3
TYPE_LABELS = {
    Insight.Type.ARTICLE: "Articles",
    Insight.Type.ALERT: "Legal alerts",
    Insight.Type.PUBLICATION: "Publications",
    Insight.Type.CASE_NOTE: "Case notes",
    Insight.Type.NEWS: "Firm news",
    Insight.Type.EVENT: "Events",
}


def _related(queryset):
    return queryset.prefetch_related("authors", "practice_areas", "sectors", "tags")


def _published():
    return _related(Insight.objects.published()).order_by("-published_at", "-pk")


def _type_tabs():
    """Only offer tabs for types that have something published."""
    used = set(Insight.objects.published().values_list("type", flat=True).distinct())
    return [(value, TYPE_LABELS[value]) for value, _ in Insight.Type.choices if value in used]


def _is_htmx(request):
    return request.headers.get("HX-Request") == "true" and not request.headers.get("HX-History-Restore-Request")


@vary_on_headers("HX-Request", "HX-Target")
def _listing(request, *, topic=None, author=None):
    form = InsightFilterForm(request.GET, type_choices=_type_tabs())
    insights = _published()
    if topic:
        insights = insights.filter(practice_areas=topic)
    if author:
        insights = insights.filter(authors=author)
    insights = form.apply(insights)
    filtered = bool(form.filters)

    # The unfiltered index opens like a front page: a lead story and two
    # secondary stories, then the legal-alerts ribbon and publications shelf.
    front = {}
    rest = insights
    if not (filtered or topic or author):
        lead = insights.filter(is_featured=True).first() or insights.first()
        if lead:
            secondary = list(insights.exclude(pk=lead.pk)[:2])
            front = {
                "lead": lead,
                "secondary": secondary,
                "alerts": list(insights.filter(type=Insight.Type.ALERT)[:4]),
                "publications": list(insights.filter(type=Insight.Type.PUBLICATION)[:4]),
            }
            rest = insights.exclude(pk__in=[lead.pk, *(s.pk for s in secondary)])

    page = Paginator(rest, PER_PAGE).get_page(request.GET.get("page"))
    context = {
        "form": form,
        "filtered": filtered,
        "front": front if page.number == 1 else {},
        "page_obj": page,
        "total": insights.count(),
        "topic": topic,
        "author": author,
        "action": request.path,
    }
    context["is_htmx"] = _is_htmx(request)
    if context["is_htmx"]:
        template = (
            "insights/_page.html" if request.headers.get("HX-Target") == "load-more" else "insights/_results.html"
        )
        return render(request, template, context)
    if not topic and not author:
        context["newsletter_form"] = NewsletterForm(auto_id="newsletter_%s")
    return render(request, "insights/index.html", context)


@require_safe
def index(request):
    return _listing(request)


@require_safe
def topic(request, slug):
    area = get_object_or_404(PracticeArea.objects.active(), slug=slug)
    return _listing(request, topic=area)


@require_safe
def author(request, slug):
    member = get_object_or_404(TeamMember.objects.active(), slug=slug)
    return _listing(request, author=member)


def _related_insights(insight):
    """Up to three published insights sharing a practice area, topped up with the latest."""
    others = _published().exclude(pk=insight.pk)
    areas = [area.pk for area in insight.practice_areas.all()]
    related = list(others.filter(practice_areas__in=areas).distinct()[:RELATED]) if areas else []
    if len(related) < RELATED:
        related += list(others.exclude(pk__in=[r.pk for r in related])[: RELATED - len(related)])
    return related


def _structured_data(request, insight, url, site):
    def absolute(path):
        return request.build_absolute_uri(path)

    authors = [
        {"@type": "Person", "name": a.name, "url": absolute(a.get_absolute_url())} for a in insight.authors.all()
    ]
    data = {
        "@context": "https://schema.org",
        "@type": "NewsArticle" if insight.type == Insight.Type.ALERT else "Article",
        "headline": insight.title[:110],
        "description": insight.seo_description or insight.excerpt,
        "mainEntityOfPage": url,
        "articleSection": insight.get_type_display(),
        "author": authors or [{"@type": "Organization", "name": site.firm_name, "url": absolute("/")}],
        "publisher": {
            "@type": "Organization",
            "name": site.firm_name,
            "logo": {"@type": "ImageObject", "url": absolute(static("img/logo-full.webp"))},
        },
    }
    if insight.published_at:
        data["datePublished"] = insight.published_at.isoformat()
        data["dateModified"] = max(insight.updated_at, insight.published_at).isoformat()
    if insight.hero_image:
        data["image"] = [absolute(insight.hero_image.url)]
    if tags := [t.name for t in insight.tags.all()]:
        data["keywords"] = tags
    return data


def _render_detail(request, insight, *, is_preview=False):
    site = SiteSettings.get_solo()
    url = request.build_absolute_uri(insight.get_absolute_url())
    body, contents = with_contents(insight.body)
    authors = list(insight.authors.all())
    areas = list(insight.practice_areas.all())
    contact_query = {"subject": f"Re: {insight.title}"[:200]}
    if areas:
        contact_query["area"] = areas[0].slug
    updated = (
        insight.published_at
        and insight.updated_at
        and insight.updated_at - insight.published_at > timezone.timedelta(days=1)
    )
    context = {
        "insight": insight,
        "body": body,
        "contents": contents if len(contents) >= 2 else [],
        "authors": authors,
        "areas": areas,
        "show_updated": bool(updated),
        "related": [] if is_preview else _related_insights(insight),
        "share": share_links(url, insight.title),
        "share_url": url,
        "citation": citation(insight, url, site.firm_name, timezone.localdate()),
        "contact_url": f"{reverse('leads:contact')}?{urlencode(contact_query)}",
        "structured_data": _structured_data(request, insight, url, site),
        "is_preview": is_preview,
    }
    return render(request, "insights/detail.html", context)


@require_safe
def detail(request, slug):
    insight = get_object_or_404(_related(Insight.objects.published()), slug=slug)
    return _render_detail(request, insight)


@never_cache
@require_safe
def preview(request, token):
    pk = read_token(token)
    if pk is None:
        raise Http404("This preview link is invalid or has expired.")
    insight = get_object_or_404(_related(Insight.objects.all()), pk=pk)
    response = _render_detail(request, insight, is_preview=True)
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
