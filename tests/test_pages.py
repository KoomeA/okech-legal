"""Phase 4: public pages, migrated content, contact form and the firm-profile gate."""

import time
from unittest import mock

import pytest
from django.core import mail, signing
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.urls import reverse

from core.models import Page, SiteSettings
from firm.models import PracticeArea, Sector, TeamMember
from insights.models import Insight
from leads import spam
from leads.models import Enquiry, ProfileDownload

pytestmark = pytest.mark.django_db


def human_ts():
    """A form timestamp from long enough ago to pass the minimum fill time."""
    return spam.timestamp_token(time.time() - 30)


# -- migrated content ----------------------------------------------------------
def test_legacy_content_is_migrated():
    assert PracticeArea.objects.count() == 4
    dispute = PracticeArea.objects.get(slug="dispute-resolution")
    assert [s.name for s in dispute.services.all()][0] == "Civil & Commercial Litigation"
    assert "Supreme Court." in dispute.services.first().points[0]
    assert Sector.objects.count() == 7
    founder = TeamMember.objects.get(slug="okech-kennedy")
    assert founder.portrait_url.endswith("img/team/okech-kennedy.webp")
    site = SiteSettings.get_solo()
    assert site.founder == founder
    assert "engineer solutions" in site.founder_message
    assert set(Page.objects.values_list("slug", flat=True)) == {"privacy", "terms", "disclaimer", "careers"}


def test_highlights_parse_value_and_label():
    site = SiteSettings(highlights="15+ | Years\nbad line\n4|Departments")
    assert site.highlight_items == [{"value": "15+", "label": "Years"}, {"value": "4", "label": "Departments"}]


def test_map_falls_back_to_address_search():
    site = SiteSettings(address="Pamstech House\nNairobi")
    assert site.map_url == "https://www.google.com/maps?q=Pamstech+House%2C+Nairobi&output=embed"
    site.map_embed_url = "https://www.google.com/maps/embed?pb=x"
    assert site.map_url == "https://www.google.com/maps/embed?pb=x"


# -- public pages ----------------------------------------------------------------
@pytest.mark.parametrize(
    "url",
    [
        "/",
        "/practice-areas/",
        "/practice-areas/dispute-resolution/",
        "/sectors/",
        "/sectors/banking-fintech/",
        "/team/",
        "/team/okech-kennedy/",
        "/insights/",
        "/contact/",
        "/firm-profile/",
        "/privacy/",
        "/terms/",
        "/disclaimer/",
        "/careers/",
    ],
)
def test_public_pages_render(client, url):
    response = client.get(url)
    assert response.status_code == 200
    html = response.content.decode()
    assert html.count("<h1") == 1, "exactly one h1 per page"
    assert "Privacy notice" in html  # footer legal links


def test_home_shows_firm_content(client):
    html = client.get("/").content.decode()
    for text in ["Redefining Legal Partnership", "Dispute Resolution", "Banking &amp; Fintech", "Okech Kennedy"]:
        assert text in html
    assert '"@type": "LegalService"' in html


def test_home_lists_latest_published_insights(client):
    Insight.objects.create(title="Live note", slug="live", excerpt="x", body="<p>x</p>", status="published")
    Insight.objects.create(title="Draft note", slug="draft", excerpt="x", body="<p>x</p>")
    html = client.get("/").content.decode()
    assert "Live note" in html
    assert "Draft note" not in html


def test_hidden_content_is_not_public(client):
    PracticeArea.objects.filter(slug="private-client").update(is_active=False)
    Page.objects.filter(slug="careers").update(is_published=False)
    assert client.get("/practice-areas/private-client/").status_code == 404
    assert client.get("/careers/").status_code == 404
    assert "Private Client" not in client.get("/practice-areas/").content.decode()


def test_team_member_without_photo_shows_initials(client):
    TeamMember.objects.create(name="Jane Wanjiru", slug="jane-wanjiru", role="Associate")
    html = client.get("/team/jane-wanjiru/").content.decode()
    assert ">JW<" in html


def test_sitemap_and_robots(client):
    xml = client.get("/sitemap.xml").content.decode()
    for path in ["/practice-areas/dispute-resolution/", "/team/okech-kennedy/", "/privacy/", "/contact/"]:
        assert path in xml
    robots = client.get("/robots.txt").content.decode()
    assert "Sitemap: http://testserver/sitemap.xml" in robots


def test_old_news_url_redirects(client):
    response = client.get("/news-insights")
    assert response.status_code == 301
    assert response["Location"] == "/insights/"


# -- contact form ----------------------------------------------------------------
def enquiry_data(**overrides):
    data = {
        "name": "Jane Wanjiru",
        "email": "jane@example.com",
        "phone": "+254 700 000 000",
        "message": "We need help with a lease.",
        "practice_area": PracticeArea.objects.get(slug="real-estate-banking-finance").pk,
        "consent": "on",
        "ts": human_ts(),
        "website": "",
    }
    return {**data, **overrides}


def test_contact_form_saves_enquiry_and_sends_emails(client, settings):
    settings.NOTIFY_EMAILS = ["partners@example.com"]
    response = client.post("/contact/", enquiry_data(next="/practice-areas/dispute-resolution/"))
    assert response.status_code == 302
    assert response["Location"] == "/contact/thank-you/"
    enquiry = Enquiry.objects.get()
    assert enquiry.consent
    assert enquiry.ip_hash and "127.0.0.1" not in enquiry.ip_hash
    assert enquiry.source_path == "/practice-areas/dispute-resolution/"
    assert len(mail.outbox) == 2
    notification, acknowledgement = mail.outbox
    assert notification.to == ["partners@example.com"]
    assert notification.reply_to == ["jane@example.com"]
    assert f"/admin/leads/enquiry/{enquiry.pk}/change/" in notification.body
    assert acknowledgement.to == ["jane@example.com"]
    assert acknowledgement.alternatives  # HTML version


def test_contact_requires_consent_and_message(client):
    response = client.post("/contact/", enquiry_data(consent="", message=""))
    assert response.status_code == 200
    assert not Enquiry.objects.exists()
    html = response.content.decode()
    assert "Please confirm you have read the privacy notice." in html
    assert 'aria-invalid="true"' in html


def test_contact_ignores_external_source_path(client):
    client.post("/contact/", enquiry_data(next="https://evil.example/"))
    assert Enquiry.objects.get().source_path == "/contact/"


@pytest.mark.parametrize(
    "overrides",
    [
        {"website": "http://spam.example"},  # honeypot filled
        {"ts": "now"},  # submitted instantly
        {"ts": "forged"},  # tampered timestamp
    ],
    ids=["honeypot", "too-fast", "bad-timestamp"],
)
def test_spam_is_dropped_silently(client, overrides):
    if overrides.get("ts") == "now":  # sign at run time, not at collection
        overrides = {"ts": spam.timestamp_token()}
    response = client.post("/contact/", enquiry_data(**overrides))
    assert response.status_code == 302  # looks like success to the bot
    assert not Enquiry.objects.exists()
    assert not mail.outbox


def test_contact_rate_limit(client):
    for _ in range(spam.RATE_LIMIT):
        client.post("/contact/", enquiry_data())
    response = client.post("/contact/", enquiry_data())
    assert response.status_code == 200
    assert "several messages in a short time" in response.content.decode()
    assert Enquiry.objects.count() == spam.RATE_LIMIT


def test_mail_failure_does_not_lose_the_enquiry(client):
    with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=OSError("down")):
        response = client.post("/contact/", enquiry_data())
    assert response.status_code == 302
    assert Enquiry.objects.count() == 1


def test_contact_link_prefills_practice_area(client):
    area = PracticeArea.objects.get(slug="dispute-resolution")
    response = client.get("/contact/?area=dispute-resolution&subject=Lease%20dispute")
    form = response.context["form"]
    assert form.initial["practice_area"] == area
    assert form.initial["subject"] == "Lease dispute"


# -- firm profile ----------------------------------------------------------------
def profile_data(**overrides):
    data = {"name": "Peter Otieno", "email": "peter@example.com", "consent": "on", "ts": human_ts(), "website": ""}
    return {**data, **overrides}


@pytest.fixture
def uploaded_profile(monkeypatch, tmp_path):
    # The field resolves its storage once, at import; point it at a temp folder.
    field = SiteSettings._meta.get_field("firm_profile")
    monkeypatch.setattr(field, "storage", FileSystemStorage(location=tmp_path))
    site = SiteSettings.get_solo()
    site.firm_profile.save("profile.pdf", ContentFile(b"%PDF-1.4 test"), save=True)
    return site


def test_profile_request_gives_a_working_download_link(client, uploaded_profile):
    response = client.post("/firm-profile/", profile_data())
    assert response.status_code == 200
    download = ProfileDownload.objects.get()
    assert download.consent
    url = response.context["url"]
    assert len(mail.outbox) == 1 and url in mail.outbox[0].body
    file_response = client.get(url)
    assert file_response.status_code == 200
    assert b"".join(file_response.streaming_content) == b"%PDF-1.4 test"
    assert "attachment" in file_response["Content-Disposition"]


def test_profile_link_on_r2_redirects_to_a_signed_url(client, uploaded_profile):
    client.post("/firm-profile/", profile_data())
    token = signing.dumps(ProfileDownload.objects.get().pk, salt="leads.firm-profile")
    storage = SiteSettings.get_solo().firm_profile.storage
    with (
        mock.patch.object(type(storage), "querystring_auth", True, create=True),
        mock.patch.object(type(storage), "url", return_value="https://r2.example/signed") as url,
    ):
        response = client.get(reverse("leads:firm_profile_file", args=[token]))
    assert response.status_code == 302
    assert response["Location"] == "https://r2.example/signed"
    assert "attachment" in url.call_args.kwargs["parameters"]["ResponseContentDisposition"]


def test_profile_links_expire_and_cannot_be_forged(client, uploaded_profile):
    token = signing.dumps(1, salt="leads.firm-profile")
    later = time.time() + 8 * 24 * 3600
    with mock.patch("django.core.signing.time.time", return_value=later):
        assert client.get(reverse("leads:firm_profile_file", args=[token])).status_code == 410
    forged = signing.dumps(1, salt="other")
    assert client.get(reverse("leads:firm_profile_file", args=[forged])).status_code == 410


def test_profile_request_before_upload_is_recorded(client):
    response = client.post("/firm-profile/", profile_data())
    assert response.status_code == 200
    assert not response.context["available"]
    assert ProfileDownload.objects.count() == 1
    assert not mail.outbox


def test_profile_dialog_is_on_the_home_page(client):
    html = client.get("/").content.decode()
    assert 'action="/firm-profile/"' in html
    assert 'name="website"' in html
