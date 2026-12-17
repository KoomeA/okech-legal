from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from firm.models import PracticeArea, Sector, TeamMember
from insights.models import Insight

from .models import Page


class StaticSitemap(Sitemap):
    priority = 0.8

    def items(self):
        return ["core:home", "firm:practice_areas", "firm:sectors", "firm:team", "insights:index", "leads:contact"]

    def location(self, item):
        return reverse(item)


class ActiveSitemap(Sitemap):
    model = None

    def items(self):
        return self.model.objects.active()

    def lastmod(self, obj):
        return obj.updated_at


class PracticeAreaSitemap(ActiveSitemap):
    model = PracticeArea
    priority = 0.7


class SectorSitemap(ActiveSitemap):
    model = Sector
    priority = 0.6


class TeamSitemap(ActiveSitemap):
    model = TeamMember
    priority = 0.6


class InsightSitemap(Sitemap):
    priority = 0.7

    def items(self):
        return Insight.objects.published().order_by("-published_at")

    def lastmod(self, obj):
        return obj.updated_at


class PageSitemap(Sitemap):
    priority = 0.3

    def items(self):
        return Page.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


SITEMAPS = {
    "static": StaticSitemap,
    "practice-areas": PracticeAreaSitemap,
    "sectors": SectorSitemap,
    "team": TeamSitemap,
    "insights": InsightSitemap,
    "pages": PageSitemap,
}
