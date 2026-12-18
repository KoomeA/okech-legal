"""Phase 3: content models, roles, the admin, previews, redirects and the dashboard."""

import datetime
from unittest import mock

import pytest
from django.contrib import admin
from django.contrib.auth.models import Group, User
from django.core import signing
from django.urls import reverse
from django.utils import timezone

from core.models import Redirect
from core.roles import ROLES
from firm.models import PracticeArea, TeamMember
from insights import preview
from insights.models import Insight
from leads.models import Enquiry, ProfileDownload, Subscriber

pytestmark = pytest.mark.django_db


# -- fixtures ------------------------------------------------------------------
@pytest.fixture
def superuser(db):
    return User.objects.create_superuser("boss", "boss@example.com", "pw-123456789")


def staff_in(group_name, username):
    user = User.objects.create_user(username, f"{username}@example.com", "pw-123456789", is_staff=True)
    user.groups.add(Group.objects.get(name=group_name))
    return user


@pytest.fixture
def editor(db):
    return staff_in("Editors", "editor")


@pytest.fixture
def contributor(db):
    return staff_in("Contributors", "writer")


@pytest.fixture
def client_care(db):
    return staff_in("Client care", "frontdesk")


@pytest.fixture
def area(db):
    return PracticeArea.objects.create(name="Corporate & Commercial", slug="corporate", summary="Deals.")


def make_insight(**kwargs):
    defaults = {"title": "A note", "slug": "a-note", "excerpt": "Summary.", "body": "<p>Text</p>"}
    return Insight.objects.create(**{**defaults, **kwargs})


# -- models --------------------------------------------------------------------
def test_reading_time_and_publish_date_are_derived():
    insight = make_insight(body="<p>" + "word " * 1000 + "</p>", status=Insight.Status.PUBLISHED)
    assert insight.reading_time == 5  # 1000 words at 220 wpm, rounded up
    assert insight.published_at is not None
    assert insight.is_live


def test_reading_time_is_saved_with_update_fields():
    insight = make_insight()
    insight.body = "<p>" + "word " * 700 + "</p>"
    insight.save(update_fields=["body"])
    insight.refresh_from_db()
    assert insight.reading_time == 4


def test_published_queryset_excludes_drafts_and_future_posts():
    now = timezone.now()
    live = make_insight(slug="live", status=Insight.Status.PUBLISHED, published_at=now - datetime.timedelta(hours=1))
    future = make_insight(slug="future", status=Insight.Status.PUBLISHED, published_at=now + datetime.timedelta(days=1))
    make_insight(slug="draft")
    assert list(Insight.objects.published()) == [live]
    assert list(Insight.objects.scheduled()) == [future]
    assert future.display_status == "Scheduled"


def test_takeaways_split_lines_and_strip_bullets():
    insight = make_insight(key_takeaways="- First\n\n• Second\n  Third  ")
    assert insight.takeaways == ["First", "Second", "Third"]


def test_subscriber_gets_a_unique_token():
    a = Subscriber.objects.create(email="a@example.com")
    b = Subscriber.objects.create(email="b@example.com")
    assert a.token and b.token and a.token != b.token


def test_public_detail_pages(client, area):
    member = TeamMember.objects.create(name="Jane Wanjiru", slug="jane-wanjiru", role="Associate")
    hidden = PracticeArea.objects.create(name="Hidden", slug="hidden", summary="x", is_active=False)
    assert client.get(area.get_absolute_url()).status_code == 200
    assert client.get(member.get_absolute_url()).status_code == 200
    assert client.get(hidden.get_absolute_url()).status_code == 404


def test_insight_detail_shows_only_published(client):
    draft = make_insight(slug="draft")
    live = make_insight(slug="live", status=Insight.Status.PUBLISHED, key_takeaways="Point one")
    assert client.get(reverse("insights:detail", args=[draft.slug])).status_code == 404
    response = client.get(reverse("insights:detail", args=[live.slug]))
    assert response.status_code == 200
    assert b"Point one" in response.content


# -- rich text -----------------------------------------------------------------
def test_body_html_is_sanitised(superuser, client):
    client.force_login(superuser)
    response = client.post(
        reverse("admin:insights_insight_add"),
        {
            "title": "Unsafe",
            "slug": "unsafe",
            "type": Insight.Type.ARTICLE,
            "excerpt": "x",
            "body": '<p onclick="steal()">Hi<script>alert(1)</script></p>',
            "status": Insight.Status.DRAFT,
        },
    )
    assert response.status_code == 302, response.content
    body = Insight.objects.get(slug="unsafe").body
    assert "script" not in body
    assert "onclick" not in body
    assert "Hi" in body


# -- roles ---------------------------------------------------------------------
def test_role_groups_exist_with_their_permissions():
    for name in ROLES:
        group = Group.objects.get(name=name)
        assert group.permissions.exists(), name
    editors = Group.objects.get(name="Editors")
    assert editors.permissions.filter(codename="publish_insight").exists()
    assert not Group.objects.get(name="Contributors").permissions.filter(codename="publish_insight").exists()


def test_role_sync_is_idempotent_and_keeps_manual_grants():
    from django.contrib.auth.models import Permission

    from core.roles import sync_roles

    contributors = Group.objects.get(name="Contributors")
    extra = Permission.objects.get(codename="view_enquiry")
    contributors.permissions.add(extra)
    before = contributors.permissions.count()
    sync_roles()
    sync_roles()
    assert contributors.permissions.count() == before
    assert contributors.permissions.filter(pk=extra.pk).exists()


def test_client_care_sees_leads_but_not_insights(client, client_care):
    client.force_login(client_care)
    assert client.get(reverse("admin:leads_enquiry_changelist")).status_code == 200
    assert client.get(reverse("admin:insights_insight_changelist")).status_code == 403


# -- admin pages ---------------------------------------------------------------
ADMIN_MODELS = [
    model for model in admin.site._registry if model._meta.app_label in {"core", "firm", "insights", "leads", "auth"}
]


@pytest.mark.parametrize("model", ADMIN_MODELS, ids=lambda m: m._meta.label)
def test_admin_changelist_and_add_pages_render(client, superuser, model):
    client.force_login(superuser)
    opts = model._meta
    if opts.model_name == "sitesettings":
        url = reverse("admin:core_sitesettings_change")
        assert client.get(url).status_code == 200
        return
    assert client.get(reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")).status_code == 200
    model_admin = admin.site._registry[model]
    request = mock.Mock(user=superuser)
    if model_admin.has_add_permission(request):
        assert client.get(reverse(f"admin:{opts.app_label}_{opts.model_name}_add")).status_code == 200


def test_admin_change_pages_render(client, superuser, area):
    client.force_login(superuser)
    insight = make_insight()
    insight.practice_areas.add(area)
    enquiry = Enquiry.objects.create(name="Jane", email="jane@example.com", message="Help")
    for name, obj in [("insights_insight", insight), ("firm_practicearea", area), ("leads_enquiry", enquiry)]:
        assert client.get(reverse(f"admin:{name}_change", args=[obj.pk])).status_code == 200, name


def test_export_and_import_pages_render(client, superuser):
    client.force_login(superuser)
    assert client.get(reverse("admin:leads_enquiry_export")).status_code == 200
    assert client.get(reverse("admin:leads_subscriber_import")).status_code == 200


# -- contributor workflow ------------------------------------------------------
def insight_form(**overrides):
    data = {"title": "Draft", "slug": "draft", "type": Insight.Type.ARTICLE, "excerpt": "x", "body": "<p>x</p>"}
    return {**data, **overrides}


def test_contributor_cannot_publish(client, contributor):
    client.force_login(contributor)
    url = reverse("admin:insights_insight_add")
    response = client.post(url, insight_form(status=Insight.Status.PUBLISHED))
    assert response.status_code == 200  # form re-rendered with an error
    assert not Insight.objects.filter(slug="draft").exists()
    response = client.post(url, insight_form(status=Insight.Status.IN_REVIEW))
    assert response.status_code == 302
    insight = Insight.objects.get(slug="draft")
    assert insight.created_by == contributor
    assert insight.status == Insight.Status.IN_REVIEW


def test_contributor_cannot_edit_published_insights(client, contributor):
    live = make_insight(status=Insight.Status.PUBLISHED)
    draft = make_insight(slug="mine")
    client.force_login(contributor)
    response = client.post(reverse("admin:insights_insight_change", args=[live.pk]), insight_form(slug=live.slug))
    assert response.status_code == 403 or Insight.objects.get(pk=live.pk).title == "A note"
    assert client.get(reverse("admin:insights_insight_change", args=[draft.pk])).status_code == 200


def test_publish_action_requires_publish_permission(client, editor, contributor):
    insight = make_insight(status=Insight.Status.IN_REVIEW)
    url = reverse("admin:insights_insight_changelist")
    payload = {"action": "publish_now", "_selected_action": [insight.pk]}

    client.force_login(contributor)
    client.post(url, payload)
    insight.refresh_from_db()
    assert insight.status == Insight.Status.IN_REVIEW

    client.force_login(editor)
    client.post(url, payload)
    insight.refresh_from_db()
    assert insight.status == Insight.Status.PUBLISHED
    assert insight.published_at <= timezone.now()
    assert insight.updated_by == editor


def test_publish_now_keeps_an_earlier_publish_date(client, editor):
    earlier = timezone.now() - datetime.timedelta(days=30)
    insight = make_insight(status=Insight.Status.ARCHIVED, published_at=earlier)
    client.force_login(editor)
    client.post(
        reverse("admin:insights_insight_changelist"), {"action": "publish_now", "_selected_action": [insight.pk]}
    )
    insight.refresh_from_db()
    assert insight.published_at == earlier


# -- preview links -------------------------------------------------------------
def test_preview_shows_a_draft_and_is_not_indexed(client):
    insight = make_insight(title="Secret draft")
    response = client.get(preview.preview_url(insight))
    assert response.status_code == 200
    assert b"Secret draft" in response.content
    assert response["X-Robots-Tag"] == "noindex, nofollow"
    assert "no-cache" in response["Cache-Control"] or "max-age=0" in response["Cache-Control"]


def test_preview_rejects_tampered_and_expired_tokens(client):
    insight = make_insight()
    token = preview.make_token(insight)
    assert client.get(reverse("insights:preview", args=[token + "x"])).status_code == 404
    forged = signing.dumps(insight.pk, salt="something-else", compress=True)
    assert client.get(reverse("insights:preview", args=[forged])).status_code == 404
    later = timezone.now().timestamp() + preview.MAX_AGE + 60
    with mock.patch("django.core.signing.time.time", return_value=later):
        assert client.get(reverse("insights:preview", args=[token])).status_code == 404


def test_admin_preview_action_redirects_to_signed_url(client, superuser):
    insight = make_insight()
    client.force_login(superuser)
    response = client.get(reverse("admin:insights_insight_open_preview", args=[insight.pk]))
    assert response.status_code == 302
    assert response["Location"].startswith("/insights/preview/")


# -- enquiries -----------------------------------------------------------------
def test_assign_to_me_moves_new_enquiry_in_progress(client, client_care):
    enquiry = Enquiry.objects.create(name="Jane", email="jane@example.com", message="Help")
    client.force_login(client_care)
    response = client.get(reverse("admin:leads_enquiry_assign_to_me_detail", args=[enquiry.pk]))
    assert response.status_code == 302
    enquiry.refresh_from_db()
    assert enquiry.assigned_to == client_care
    assert enquiry.status == Enquiry.Status.IN_PROGRESS


# -- redirects -----------------------------------------------------------------
@pytest.mark.parametrize("requested", ["/old-news", "/old-news/"])
def test_redirect_fallback_matches_with_or_without_slash(client, requested):
    Redirect.objects.create(old_path="/old-news", new_path="/insights/")
    response = client.get(requested)
    assert response.status_code == 301
    assert response["Location"] == "/insights/"


def test_temporary_redirect_and_existing_pages_untouched(client):
    Redirect.objects.create(old_path="/old", new_path="/new/", is_permanent=False)
    Redirect.objects.create(old_path="/", new_path="/elsewhere/")
    assert client.get("/old").status_code == 302
    assert client.get("/").status_code == 200  # only 404s are redirected


def test_redirect_paths_are_validated():
    from django.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        Redirect(old_path="https://evil.example/x", new_path="/").full_clean()


# -- dashboard -----------------------------------------------------------------
def test_dashboard_renders_kpis_and_lists(client, superuser, area):
    Enquiry.objects.create(name="Jane Wanjiru", email="j@example.com", message="Help", practice_area=area)
    ProfileDownload.objects.create(name="Visitor", email="v@example.com")
    make_insight(slug="review", title="Waiting for review", status=Insight.Status.IN_REVIEW)
    live = make_insight(slug="live", status=Insight.Status.PUBLISHED)
    live.practice_areas.add(area)
    client.force_login(superuser)
    response = client.get(reverse("admin:index"))
    assert response.status_code == 200
    html = response.content.decode()
    for text in ["New enquiries", "Jane Wanjiru", "Waiting for review", "Corporate &amp; Commercial"]:
        assert text in html, text
    assert response.context["kpis"][0]["value"] == 1


def test_dashboard_hides_leads_from_contributors(client, contributor):
    Enquiry.objects.create(name="Private Person", email="p@example.com", message="Help")
    client.force_login(contributor)
    html = client.get(reverse("admin:index")).content.decode()
    assert "Private Person" not in html
    assert "New enquiries" not in html
    assert "Export enquiries" not in html


def test_enquiry_badge_counts_new_only(rf):
    from core.dashboard import new_enquiries_badge

    Enquiry.objects.create(name="A", email="a@example.com", message="x")
    Enquiry.objects.create(name="B", email="b@example.com", message="x", status=Enquiry.Status.CLOSED)
    assert str(new_enquiries_badge(rf.get("/admin/"))) == "1"
