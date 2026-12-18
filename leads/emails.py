"""Emails sent when visitors use the website forms.

Sending never blocks the visitor: the record is already saved, so a mail
failure is logged (and visible in the dashboard) rather than shown as an error.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

from core.models import SiteSettings

logger = logging.getLogger(__name__)


def _send(subject, to, template, context, reply_to=None, html=True):
    text_body = render_to_string(f"leads/email/{template}.txt", context)
    message = EmailMultiAlternatives(
        subject=subject, body=text_body, to=to, reply_to=reply_to or [], from_email=settings.DEFAULT_FROM_EMAIL
    )
    if html:
        message.attach_alternative(render_to_string(f"leads/email/{template}.html", context), "text/html")
    try:
        message.send()
    except Exception:  # noqa: BLE001 - any provider error must not lose the visitor's submission
        logger.exception("Could not send %s email", template)
        return False
    return True


def enquiry_received(enquiry, request):
    """Notify the firm, then acknowledge the visitor."""
    site = SiteSettings.get_solo()
    context = {
        "enquiry": enquiry,
        "site": site,
        "admin_url": request.build_absolute_uri(reverse("admin:leads_enquiry_change", args=[enquiry.pk])),
    }
    subject = f"New enquiry: {enquiry.subject or enquiry.name}"
    _send(subject, settings.NOTIFY_EMAILS, "enquiry_notification", context, reply_to=[enquiry.email], html=False)
    _send(
        f"We have received your message | {site.firm_name}",
        [enquiry.email],
        "enquiry_acknowledgement",
        context,
        reply_to=[site.primary_email],
    )


def profile_link(download, url):
    site = SiteSettings.get_solo()
    context = {"download": download, "site": site, "url": url}
    _send(
        f"Your copy of our firm profile | {site.firm_name}",
        [download.email],
        "profile_link",
        context,
        reply_to=[site.primary_email],
    )


def newsletter_confirmation(subscriber, request):
    site = SiteSettings.get_solo()
    context = {
        "subscriber": subscriber,
        "site": site,
        "confirm_url": request.build_absolute_uri(reverse("leads:newsletter_confirm", args=[subscriber.token])),
        "unsubscribe_url": request.build_absolute_uri(reverse("leads:newsletter_unsubscribe", args=[subscriber.token])),
        "days": subscriber.CONFIRMATION_DAYS,
    }
    _send(f"Please confirm your subscription | {site.firm_name}", [subscriber.email], "newsletter_confirm", context)
