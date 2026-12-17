import logging

from django.core import signing
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from core.models import SiteSettings
from firm.models import PracticeArea

from . import emails
from .forms import EnquiryForm, ProfileDownloadForm
from .models import Enquiry, ProfileDownload
from .spam import ip_hash, over_rate_limit

logger = logging.getLogger(__name__)

PROFILE_SALT = "leads.firm-profile"
PROFILE_LINK_AGE = 60 * 60 * 24 * 7  # one week
PROFILE_FILENAME = "Okech-K-and-Co-Advocates-Firm-Profile.pdf"
RATE_LIMITED = "You have sent several messages in a short time. Please call us instead, or try again later."


def _source_path(request, default):
    path = request.POST.get("next") or request.GET.get("from") or ""
    if path and url_has_allowed_host_and_scheme(path, allowed_hosts={request.get_host()}) and path.startswith("/"):
        return path[:300]
    return default


def _initial_enquiry(request):
    """Pre-fill from links such as /contact/?area=dispute-resolution&subject=..."""
    initial = {}
    if slug := request.GET.get("area"):
        initial["practice_area"] = PracticeArea.objects.active().filter(slug=slug).first()
    if subject := request.GET.get("subject"):
        initial["subject"] = subject[:200]
    return initial


@require_http_methods(["GET", "HEAD", "POST"])
def contact(request):
    if request.method == "POST":
        form = EnquiryForm(request.POST)
        if form.is_valid():
            if form.is_spam:
                logger.info("Discarded spam enquiry")
                return redirect("leads:contact_thanks")
            if over_rate_limit(Enquiry, request):
                form.add_error(None, RATE_LIMITED)
            else:
                enquiry = form.save(commit=False)
                enquiry.ip_hash = ip_hash(request)
                enquiry.source_path = _source_path(request, reverse("leads:contact"))
                enquiry.save()
                emails.enquiry_received(enquiry, request)
                return redirect("leads:contact_thanks")
    else:
        form = EnquiryForm(initial=_initial_enquiry(request))
    return render(request, "leads/contact.html", {"form": form, "source": _source_path(request, "")})


@require_safe
def contact_thanks(request):
    return render(request, "leads/contact_thanks.html")


def make_profile_token(download):
    return signing.dumps(download.pk, salt=PROFILE_SALT)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def firm_profile(request):
    if request.method == "POST":
        form = ProfileDownloadForm(request.POST)
        if form.is_valid():
            if form.is_spam:
                logger.info("Discarded spam profile request")
                raise Http404
            if over_rate_limit(ProfileDownload, request):
                form.add_error(None, RATE_LIMITED)
            else:
                download = form.save(commit=False)
                download.ip_hash = ip_hash(request)
                download.message = _source_path(request, "")
                download.save()
                url = request.build_absolute_uri(
                    reverse("leads:firm_profile_file", kwargs={"token": make_profile_token(download)})
                )
                available = bool(SiteSettings.get_solo().firm_profile)
                if available:
                    emails.profile_link(download, url)
                context = {"download": download, "url": url, "available": available}
                return render(request, "leads/profile_ready.html", context)
    else:
        form = ProfileDownloadForm()
    return render(request, "leads/profile.html", {"form": form})


@never_cache
@require_safe
def firm_profile_file(request, token):
    try:
        signing.loads(token, salt=PROFILE_SALT, max_age=PROFILE_LINK_AGE)
    except signing.BadSignature:
        return render(request, "leads/profile_expired.html", status=410)
    profile = SiteSettings.get_solo().firm_profile
    if not profile:
        raise Http404("The firm profile has not been uploaded yet.")
    storage = profile.storage
    if getattr(storage, "querystring_auth", False):
        # Private R2 bucket: hand out a short-lived signed URL.
        disposition = f'attachment; filename="{PROFILE_FILENAME}"'
        return redirect(storage.url(profile.name, parameters={"ResponseContentDisposition": disposition}))
    return FileResponse(profile.open("rb"), as_attachment=True, filename=PROFILE_FILENAME)
