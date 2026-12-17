"""Signed, expiring links that show an unpublished insight exactly as it will appear."""

from django.core import signing
from django.urls import reverse

SALT = "insights.preview"
MAX_AGE = 60 * 60 * 24 * 7  # one week


def make_token(insight):
    return signing.dumps(insight.pk, salt=SALT, compress=True)


def read_token(token):
    """Return the insight pk, or None if the token is invalid or expired."""
    try:
        return signing.loads(token, salt=SALT, max_age=MAX_AGE)
    except signing.BadSignature:
        return None


def preview_url(insight):
    return reverse("insights:preview", kwargs={"token": make_token(insight)})
