from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_safe

from insights.models import Insight

from .models import PracticeArea, Sector, TeamMember

RELATED_INSIGHTS = 3


def _latest_insights(queryset):
    return queryset.published().prefetch_related("authors").order_by("-published_at")[:RELATED_INSIGHTS]


def _active_members():
    return TeamMember.objects.active()


@require_safe
def practice_area_list(request):
    areas = PracticeArea.objects.active().prefetch_related("services")
    sectors = Sector.objects.active()
    return render(request, "firm/practice_area_list.html", {"areas": areas, "sectors": sectors})


@require_safe
def practice_area_detail(request, slug):
    area = get_object_or_404(
        PracticeArea.objects.active().prefetch_related(
            "services", Prefetch("team_members", queryset=_active_members())
        ),
        slug=slug,
    )
    context = {
        "area": area,
        "insights": _latest_insights(area.insights),
        "other_areas": PracticeArea.objects.active().exclude(pk=area.pk),
    }
    return render(request, "firm/practice_area_detail.html", context)


@require_safe
def sector_list(request):
    return render(request, "firm/sector_list.html", {"sectors": Sector.objects.active()})


@require_safe
def sector_detail(request, slug):
    sector = get_object_or_404(Sector.objects.active(), slug=slug)
    context = {
        "sector": sector,
        "insights": _latest_insights(sector.insights),
        "other_sectors": Sector.objects.active().exclude(pk=sector.pk),
        "areas": PracticeArea.objects.active(),
    }
    return render(request, "firm/sector_detail.html", context)


@require_safe
def team_list(request):
    members = _active_members().prefetch_related(Prefetch("practice_areas", queryset=PracticeArea.objects.active()))
    return render(request, "firm/team_list.html", {"members": members})


@require_safe
def team_member_detail(request, slug):
    member = get_object_or_404(
        _active_members().prefetch_related(Prefetch("practice_areas", queryset=PracticeArea.objects.active())),
        slug=slug,
    )
    insights = Insight.objects.filter(authors=member).published().order_by("-published_at")[:6]
    return render(request, "firm/team_member_detail.html", {"member": member, "insights": insights})
