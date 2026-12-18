"""RSS and Atom feeds of published insights: /insights/feed/ and /insights/feed/atom/."""

from django.contrib.syndication.views import Feed
from django.urls import reverse
from django.utils.feedgenerator import Atom1Feed

from core.models import SiteSettings

from .models import Insight

ITEMS = 20


class LatestInsightsFeed(Feed):
    description = "Legal insights, alerts and publications from our advocates."

    def title(self):
        return f"Insights | {SiteSettings.get_solo().firm_name}"

    def link(self):
        return reverse("insights:index")

    def items(self):
        return (
            Insight.objects.published().prefetch_related("authors", "practice_areas").order_by("-published_at")[:ITEMS]
        )

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.excerpt

    def item_pubdate(self, item):
        return item.published_at

    def item_updateddate(self, item):
        return max(item.updated_at, item.published_at)

    def item_author_name(self, item):
        return ", ".join(a.name for a in item.authors.all()) or None

    def item_categories(self, item):
        return [item.get_type_display(), *(area.name for area in item.practice_areas.all())]


class LatestInsightsAtomFeed(LatestInsightsFeed):
    feed_type = Atom1Feed
    subtitle = LatestInsightsFeed.description
