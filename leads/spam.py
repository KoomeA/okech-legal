"""Light-weight protection for public forms: honeypot, minimum fill time, rate limit."""

import hashlib
import time

from django import forms
from django.conf import settings
from django.core import signing
from django.utils import timezone

SALT = "leads.form-timestamp"
MIN_SECONDS = 2  # humans take longer than this to fill in a form
MAX_AGE = 60 * 60 * 24  # a form left open for a day must be reloaded
RATE_LIMIT = 5  # submissions per address per hour, per form


def timestamp_token(now=None):
    return signing.dumps(now if now is not None else time.time(), salt=SALT)


def client_ip(request):
    # Vercel sets X-Forwarded-For itself (any client-sent value is replaced).
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")


def ip_hash(request):
    """A salted one-way hash: lets us rate-limit without storing IP addresses."""
    return hashlib.sha256(f"{settings.SECRET_KEY}:{client_ip(request)}".encode()).hexdigest()


def over_rate_limit(model, request):
    since = timezone.now() - timezone.timedelta(hours=1)
    return model.objects.filter(ip_hash=ip_hash(request), created_at__gte=since).count() >= RATE_LIMIT


class SpamProtectedForm(forms.Form):
    """Mixin form: adds a hidden honeypot and a signed render time.

    Bots that fill in the honeypot or post too fast are flagged with
    `is_spam`; views then pretend to succeed without saving anything.
    """

    website = forms.CharField(required=False, label="Leave this field empty")
    ts = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.initial["ts"] = timestamp_token()
        self.fields["website"].widget.attrs.update({"tabindex": "-1", "autocomplete": "off"})

    @property
    def is_spam(self):
        data = self.cleaned_data
        if data.get("website"):
            return True
        try:
            rendered = signing.loads(data.get("ts") or "", salt=SALT, max_age=MAX_AGE)
        except signing.BadSignature:
            return True
        return time.time() - float(rendered) < MIN_SECONDS
