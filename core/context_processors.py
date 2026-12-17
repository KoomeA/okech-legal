from .models import SiteSettings


def site(request):
    """Expose the firm's site settings to every template as `site`."""
    return {"site": SiteSettings.get_solo()}
