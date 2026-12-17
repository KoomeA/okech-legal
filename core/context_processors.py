import logging

from django.db import DatabaseError

from .models import SiteSettings

logger = logging.getLogger(__name__)

# Primary navigation. Paths are fixed here until each section's app exists
# (Phase 3-5); `match` is the path prefix that marks the item as current.
NAVIGATION = [
    {"label": "Home", "href": "/", "match": "/"},
    {"label": "Practice Areas", "href": "/practice-areas/", "match": "/practice-areas/"},
    {"label": "Our Team", "href": "/team/", "match": "/team/"},
    {"label": "Insights", "href": "/insights/", "match": "/insights/"},
    {"label": "Contact", "href": "/contact/", "match": "/contact/"},
]


def site(request):
    """Expose the firm's site settings to every template as `site`.

    If the database is unreachable, fall back to the built-in defaults so
    public pages still show the firm's contact details (/healthz/ reports
    the outage).
    """
    try:
        settings_obj = SiteSettings.get_solo()
    except DatabaseError:
        logger.exception("Site settings unavailable; using defaults")
        settings_obj = SiteSettings()
    return {"site": settings_obj}


def navigation(request):
    path = request.path
    items = []
    for item in NAVIGATION:
        current = path == "/" if item["match"] == "/" else path.startswith(item["match"])
        items.append({**item, "current": current})
    return {"nav_items": items}
