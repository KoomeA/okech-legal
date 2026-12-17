from django import template

from leads.forms import ProfileDownloadForm

register = template.Library()


@register.simple_tag
def profile_form():
    """A fresh firm-profile form, for the download dialog on any page."""
    return ProfileDownloadForm(auto_id="profile_%s")
