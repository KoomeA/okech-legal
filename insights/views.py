# Insight index, detail and signed draft preview. Phase 5 adds filters,
# feeds and the full article and index designs.
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Insight
from .preview import read_token


def _related(queryset):
    return queryset.prefetch_related("authors", "practice_areas", "tags")


PER_PAGE = 12


@require_safe
def index(request):
    insights = Insight.objects.published().prefetch_related("authors").order_by("-published_at")
    page = Paginator(insights, PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "insights/index.html", {"page_obj": page})


@require_safe
def detail(request, slug):
    insight = get_object_or_404(_related(Insight.objects.published()), slug=slug)
    return render(request, "insights/detail.html", {"insight": insight})


@never_cache
@require_safe
def preview(request, token):
    pk = read_token(token)
    if pk is None:
        raise Http404("This preview link is invalid or has expired.")
    insight = get_object_or_404(_related(Insight.objects.all()), pk=pk)
    response = render(request, "insights/detail.html", {"insight": insight, "is_preview": True})
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
