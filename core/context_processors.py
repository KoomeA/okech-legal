import logging

from django.db import DatabaseError

from .models import SiteSettings

logger = logging.getLogger(__name__)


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
