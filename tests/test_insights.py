"""Phase 5: the Insights index (filters, htmx, topic and author pages), the article
page, feeds and the newsletter double opt-in."""

import datetime
import json
import re
import time

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from firm.models import PracticeArea, Sector, TeamMember
from insights.content import citation, with_contents
from insights.models import Insight, Tag
from insights.views import PER_PAGE
from leads import spam
from leads.models import Subscriber

pytestmark = pytest.mark.django_db

HTMX = {"HTTP_HX_REQUEST": "true", "HTTP_HX_TARGET": "insights-results"}


def human_ts():
    return spam.timestamp_token(time.time() - 30)


def publish(slug, days_ago=1, **kwargs):
    defaults = {
        "title": slug.replace("-", " ").title(),
        "excerpt": f"Summary of {slug}.",
        "body": "<p>Text</p>",
        "status": Insight.Status.PUBLISHED,
        "published_at": timezone.now() - datetime.timedelta(days=days_ago),
    }
    return Insight.objects.create(slug=slug, **{**defaults, **kwargs})


@pytest.fixture
def founder():
    return TeamMember.objects.get(slug="okech-kennedy")


@pytest.fixture
def dispute():
    return PracticeArea.objects.get(slug="dispute-resolution")


# -- old-site drafts removed ---------------------------------------------------
def test_no_old_site_drafts_are_loaded():
    assert not Insight.objects.exists()
    assert not Tag.objects.exists()


def test_removal_migration_keeps_edited_articles():
    import importlib

    from django.apps import apps

    removal = importlib.import_module("insights.migrations.0003_remove_legacy_drafts")
    placeholder = "<p>Summary</p><p><em>Carried over from the previous website, which only had this summary.</em></p>"
    untouched = Insight.objects.create(slug="arbitration-vs-litigation", title="A", excerpt="x", body=placeholder)
    edited = Insight.objects.create(slug="finance-act-2024-impact-on-smes", title="B", excerpt="x", body="<p>Real</p>")
    live = Insight.objects.create(
        slug="understanding-the-sectional-properties-act-2020",
        title="C",
        excerpt="x",
        body=placeholder,
        status=Insight.Status.PUBLISHED,
    )
    orphan = Tag.objects.create(name="Arbitration", slug="arbitration")
    used = Tag.objects.create(name="Tax", slug="tax")
    edited.tags.add(used)
    removal.remove(apps, None)
    assert not Insight.objects.filter(pk=untouched.pk).exists()
    assert Insight.objects.filter(pk__in=[edited.pk, live.pk]).count() == 2
    assert not Tag.objects.filter(pk=orphan.pk).exists()
    assert Tag.objects.filter(pk=used.pk).exists()


# -- contents helper -------------------------------------------------------------
def test_with_contents_anchors_h2_headings():
    html, contents = with_contents(
        '<p>Intro</p><h2 id="old">What <em>changed</em></h2><p>x</p><h2>What changed</h2><h2>Main</h2><h2> </h2>'
    )
    assert contents == [
        {"id": "what-changed", "title": "What changed"},
        {"id": "what-changed-2", "title": "What changed"},
        {"id": "main-2", "title": "Main"},  # "main" is the page's own skip-link target
    ]
    assert '<h2 id="what-changed">What <em>changed</em></h2>' in html
    assert 'id="old"' not in html


def test_citation_is_oscola_style(founder):
    insight = publish("cite-me", title="Cite Me")
    insight.published_at = timezone.make_aware(datetime.datetime(2026, 3, 5, 10, 0))
    insight.authors.add(founder)
    text = citation(
        insight, "https://okechk.co.ke/insights/cite-me/", "Okech K & Co Advocates", datetime.date(2026, 12, 1)
    )
    assert text == (
        "Okech Kennedy, 'Cite Me' (Okech K & Co Advocates, 5 March 2026) "
        "<https://okechk.co.ke/insights/cite-me/> accessed 1 December 2026"
    )


# -- index -----------------------------------------------------------------------
def test_index_front_page_has_lead_alerts_and_publications(client):
    publish("older", days_ago=9)
    publish("lead-story", days_ago=20, is_featured=True)
    publish("alert-one", days_ago=2, type=Insight.Type.ALERT)
    publish("guide", days_ago=3, type=Insight.Type.PUBLICATION)
    publish("newest", days_ago=1)
    body = client.get("/insights/").content.decode()
    assert re.search(r'id="lead-story"[^>]*><a href="/insights/lead-story/"', body)  # featured wins over newer
    assert "Legal alerts" in body and "Guides and briefings" in body
    assert body.count("/insights/lead-story/") == 1  # not repeated in the grid
    assert 'name="type" value="alert"' in body  # tabs only for published types
    assert 'value="case_note"' not in body
    assert 'id="newsletter"' in body


def test_first_run_index_has_an_empty_state(client):
    body = client.get("/insights/").content.decode()
    assert "Our first insights are on their way" in body


def test_filters_by_type_area_sector_and_search(client, dispute):
    alert = publish("court-ruling", type=Insight.Type.ALERT)
    alert.practice_areas.add(dispute)
    sector = Sector.objects.first()
    alert.sectors.add(sector)
    article = publish("tax-guide", body="<p>Withholding tax explained</p>")
    article.tags.add(Tag.objects.create(name="Finance Act", slug="finance-act"))

    def slugs(query):
        response = client.get(f"/insights/?{query}")
        assert response.status_code == 200
        return set(re.findall(r'href="/insights/([a-z-]+)/"', response.content.decode())) & {
            "court-ruling",
            "tax-guide",
        }

    assert slugs("type=alert") == {"court-ruling"}
    assert slugs("area=dispute-resolution") == {"court-ruling"}
    assert slugs(f"sector={sector.slug}") == {"court-ruling"}
    assert slugs("q=withholding") == {"tax-guide"}
    assert slugs("q=finance+act") == {"tax-guide"}  # tags are searched
    assert slugs("area=no-such-area&type=bogus") == {"court-ruling", "tax-guide"}  # bad values ignored


def test_filtered_pages_are_noindex(client):
    publish("one")
    assert b"noindex" not in client.get("/insights/").content
    assert b'content="noindex, follow"' in client.get("/insights/?q=one").content


def test_htmx_request_returns_only_the_results(client):
    publish("only-one", type=Insight.Type.ALERT)
    response = client.get("/insights/?type=alert", **HTMX)
    body = response.content.decode()
    assert "<html" not in body
    assert 'id="results-status" hx-swap-oob="innerHTML">1 insight found' in body
    assert "/insights/only-one/" in body
    assert "HX-Request" in response["Vary"]


def test_history_restore_gets_the_full_page(client):
    response = client.get("/insights/", HTTP_HX_REQUEST="true", HTTP_HX_HISTORY_RESTORE_REQUEST="true")
    assert b"<html" in response.content


def test_load_more_returns_the_next_cards(client):
    for i in range(PER_PAGE + 5):  # 3 go to the front page, then two pages of cards
        publish(f"item-{i:02d}", days_ago=i + 1)
    first = client.get("/insights/").content.decode()
    assert 'id="load-more"' in first and "?page=2" in first
    more = client.get("/insights/?page=2", HTTP_HX_REQUEST="true", HTTP_HX_TARGET="load-more").content.decode()
    assert "<html" not in more and "Latest insights" not in more
    assert more.count('class="card card-interactive') == 2
    assert 'id="load-more"' not in more  # last page


def test_topic_and_author_pages(client, dispute, founder):
    mine = publish("by-founder")
    mine.authors.add(founder)
    mine.practice_areas.add(dispute)
    publish("someone-else")
    topic = client.get(reverse("insights:topic", args=[dispute.slug])).content.decode()
    assert "<h1" in topic and dispute.name in topic
    assert "/insights/by-founder/" in topic and "/insights/someone-else/" not in topic
    assert 'name="area"' not in topic  # the topic is fixed
    author = client.get(reverse("insights:author", args=[founder.slug])).content.decode()
    assert "Insights by" in author and "/insights/someone-else/" not in author
    assert client.get("/insights/topic/no-such-area/").status_code == 404
    hidden = TeamMember.objects.create(name="Gone", slug="gone", role="x", is_active=False)
    assert client.get(reverse("insights:author", args=[hidden.slug])).status_code == 404


# -- article page ----------------------------------------------------------------
def test_article_page(client, founder, dispute):
    insight = publish(
        "big-ruling",
        title="Big </script> ruling",
        body="<p>Opening</p><h2>Background</h2><p>x</p><h2>The decision</h2><p>y</p>",
        key_takeaways="First point\nSecond point",
    )
    insight.authors.add(founder)
    insight.practice_areas.add(dispute)
    related = publish("same-area", days_ago=5)
    related.practice_areas.add(dispute)
    publish("unrelated", days_ago=2)

    response = client.get(insight.get_absolute_url())
    body = response.content.decode()
    assert body.count("<h1") == 1
    assert '<h2 id="background">Background</h2>' in body
    assert 'href="#the-decision"' in body
    assert "Key takeaways" in body and "Second point" in body
    assert "prose-dropcap" in body
    assert "linkedin.com/sharing" in body and "wa.me" in body
    assert "Okech Kennedy, &#x27;Big &lt;/script&gt; ruling&#x27;" in body  # citation, escaped
    assert "/contact/?subject=Re%3A+Big" in body and "area=dispute-resolution" in body
    assert "not legal advice" in body
    # Related: same practice area first, then topped up with the latest.
    assert body.index("/insights/same-area/") < body.index("/insights/unrelated/")

    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)[1])
    assert data["@type"] == "Article"
    assert data["headline"] == "Big </script> ruling"
    assert data["author"][0]["name"] == "Okech Kennedy"
    assert "</script>" not in re.search(r'ld\+json">(.*?)</script>', body, re.S)[1]  # escaped inside the tag


def test_alert_without_author_or_contents(client):
    alert = publish("quick-alert", type=Insight.Type.ALERT, body="<p>Short</p><h2>Only one</h2>")
    body = client.get(alert.get_absolute_url()).content.decode()
    data = json.loads(re.search(r'ld\+json">(.*?)</script>', body, re.S)[1])
    assert data["@type"] == "NewsArticle"
    assert data["author"][0]["@type"] == "Organization"
    assert "In this article" not in body  # a single heading gets no contents list
    assert "prose-dropcap" not in body


def test_preview_still_renders_drafts(client):
    from insights.preview import make_token

    draft = Insight.objects.create(slug="work-in-progress", title="WIP", excerpt="x", body="<p>x</p>")
    response = client.get(reverse("insights:preview", args=[make_token(draft)]))
    assert response.status_code == 200
    assert b"not visible to the public" in response.content
    assert b"ld+json" not in response.content


# -- feeds -----------------------------------------------------------------------
def test_rss_and_atom_feeds(client, founder):
    item = publish("in-the-feed")
    item.authors.add(founder)
    Insight.objects.create(slug="secret-draft", title="Draft", excerpt="x")
    rss = client.get("/insights/feed/")
    assert rss["Content-Type"].startswith("application/rss+xml")
    assert b"/insights/in-the-feed/" in rss.content and b"Okech Kennedy" in rss.content
    assert b"secret-draft" not in rss.content  # drafts excluded
    atom = client.get("/insights/feed/atom/")
    assert atom["Content-Type"].startswith("application/atom+xml")
    assert b'<link rel="alternate" type="application/rss+xml"' in client.get("/").content


# -- newsletter ------------------------------------------------------------------
def signup(client, **overrides):
    data = {"email": "Reader@Example.com", "name": "Reader", "consent": "on", "ts": human_ts(), **overrides}
    return client.post("/newsletter/", data)


def confirm_link():
    return re.search(r"http://testserver(/newsletter/confirm/[^/\s]+/)", mail.outbox[-1].body)[1]


def test_newsletter_double_opt_in(client, dispute):
    response = signup(client, interests=[dispute.pk])
    assert response.status_code == 302 and response["Location"] == reverse("leads:newsletter_sent")
    subscriber = Subscriber.objects.get()
    assert subscriber.email == "reader@example.com"
    assert subscriber.status == Subscriber.Status.PENDING
    assert subscriber.consent and subscriber.ip_hash
    assert list(subscriber.interests.all()) == [dispute]
    assert len(mail.outbox) == 1 and mail.outbox[0].alternatives

    url = confirm_link()
    page = client.get(url)  # opening the link alone does not confirm (mail scanners)
    assert b"Confirm subscription" in page.content
    subscriber.refresh_from_db()
    assert subscriber.status == Subscriber.Status.PENDING

    assert client.post(url).status_code == 302
    subscriber.refresh_from_db()
    assert subscriber.status == Subscriber.Status.CONFIRMED and subscriber.confirmed_at
    assert b"You are subscribed" in client.get(url).content


def test_newsletter_does_not_reveal_or_spam_existing_subscribers(client):
    signup(client)
    signup(client)  # again straight away: no second email
    assert len(mail.outbox) == 1
    Subscriber.objects.update(status=Subscriber.Status.CONFIRMED)
    response = signup(client, email="reader@example.com")
    assert response["Location"] == reverse("leads:newsletter_sent")  # same answer as a new address
    assert len(mail.outbox) == 1


def test_newsletter_resends_after_cooldown_and_resubscribes(client):
    signup(client)
    Subscriber.objects.update(confirmation_sent_at=timezone.now() - datetime.timedelta(hours=1))
    signup(client)
    assert len(mail.outbox) == 2
    Subscriber.objects.update(status=Subscriber.Status.UNSUBSCRIBED)
    signup(client)
    assert Subscriber.objects.get().status == Subscriber.Status.PENDING
    assert len(mail.outbox) == 3


def test_newsletter_needs_consent_and_drops_spam(client):
    response = signup(client, consent="")
    assert response.status_code == 200 and b'aria-invalid="true"' in response.content
    signup(client, website="http://spam.example")
    assert not Subscriber.objects.exists() and not mail.outbox


def test_newsletter_expired_and_invalid_links(client):
    signup(client)
    url = confirm_link()
    Subscriber.objects.update(confirmation_sent_at=timezone.now() - datetime.timedelta(days=8))
    assert b"This link has expired" in client.get(url).content
    client.post(url)
    assert Subscriber.objects.get().status == Subscriber.Status.PENDING
    assert client.get("/newsletter/confirm/not-a-token/").status_code == 404


def test_newsletter_unsubscribe(client):
    signup(client)
    subscriber = Subscriber.objects.get()
    subscriber.confirm()
    url = reverse("leads:newsletter_unsubscribe", args=[subscriber.token])
    assert b"Stop sending insights" in client.get(url).content
    client.post(url)
    subscriber.refresh_from_db()
    assert subscriber.status == Subscriber.Status.UNSUBSCRIBED and subscriber.unsubscribed_at
    assert b"You are unsubscribed" in client.get(url).content


# -- image optimisation ------------------------------------------------------------
@pytest.fixture
def local_media(tmp_path, monkeypatch):
    """Store uploads on disk for the test, whatever .env.local configures."""
    from django.core.files.storage import FileSystemStorage

    storage = FileSystemStorage(location=tmp_path, base_url="/media/")
    for model, name in ((Insight, "hero_image"), (Insight, "og_image"), (TeamMember, "photo")):
        monkeypatch.setattr(model._meta.get_field(name), "storage", storage)
    return storage


def jpeg_upload(width, height):
    from io import BytesIO

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    image = Image.new("RGB", (width, height), "navy")
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # camera make: metadata that must not survive
    buffer = BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    return SimpleUploadedFile("holiday photo.JPG", buffer.getvalue(), content_type="image/jpeg")


def test_uploads_are_resized_to_webp_with_a_card_copy(local_media):
    from PIL import Image

    insight = Insight(slug="pic", title="Pic", excerpt="x", hero_image=jpeg_upload(4000, 2000))
    insight.save()
    name = insight.hero_image.name
    assert name.startswith("insights/") and name.endswith(".webp") and "holiday" not in name
    with local_media.open(name) as fh:
        stored = Image.open(fh)
        assert stored.format == "WEBP" and stored.size == (2400, 1200)
        assert not stored.getexif()
    thumb = name.replace(".webp", ".w800.webp")
    with local_media.open(thumb) as fh:
        assert Image.open(fh).size == (800, 400)
    from core.templatetags.ui import thumb_url

    assert thumb_url(insight.hero_image) == f"/media/{thumb}"

    insight.title = "Renamed"  # saving again leaves the stored image alone
    insight.save()
    assert insight.hero_image.name == name


def test_small_portraits_are_not_enlarged(local_media):
    member = TeamMember.objects.create(name="New Hire", slug="new-hire", role="Associate", photo=jpeg_upload(600, 750))
    with local_media.open(member.photo.name) as fh:
        from PIL import Image

        assert Image.open(fh).size == (600, 750)
