# Minimal detail pages so "View on site" works from the dashboard.
# Phase 4 adds the listing pages and the full page designs.
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_safe

from .models import PracticeArea, Sector, TeamMember


@require_safe
def practice_area_detail(request, slug):
    area = get_object_or_404(PracticeArea.objects.active().prefetch_related("services"), slug=slug)
    return render(request, "firm/practice_area_detail.html", {"area": area})


@require_safe
def sector_detail(request, slug):
    sector = get_object_or_404(Sector.objects.active(), slug=slug)
    return render(request, "firm/sector_detail.html", {"sector": sector})


@require_safe
def team_member_detail(request, slug):
    member = get_object_or_404(TeamMember.objects.active().prefetch_related("practice_areas"), slug=slug)
    return render(request, "firm/team_member_detail.html", {"member": member})
