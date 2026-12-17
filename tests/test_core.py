import pytest
from django.db import connection
from django.urls import reverse

from core.models import SiteSettings
from core.supabase import lock_down_data_api

pytestmark = pytest.mark.django_db


def test_home_shows_firm_details(client):
    response = client.get(reverse("core:home"))
    assert response.status_code == 200
    body = response.content.decode()
    assert "Pamstech House, 5th Floor" in body
    assert "litigation@okechk.co.ke" in body


def test_home_reflects_site_settings_edits(client):
    settings_obj = SiteSettings.get_solo()
    settings_obj.primary_phone = "+254 700 000 001"
    settings_obj.save()
    assert "+254 700 000 001" in client.get(reverse("core:home")).content.decode()


def test_healthz_reports_database(client):
    response = client.get(reverse("core:healthz"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": connection.vendor}
    assert "no-cache" in response["Cache-Control"]


def test_robots_blocks_admin(client):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert "Disallow: /admin/" in response.content.decode()


def test_admin_requires_login(client):
    response = client.get(reverse("admin:index"))
    assert response.status_code == 302
    assert reverse("admin:login") in response["Location"]


def test_admin_dashboard_and_site_settings_render(admin_client):
    assert admin_client.get(reverse("admin:index")).status_code == 200
    response = admin_client.get(reverse("admin:core_sitesettings_change"))
    assert response.status_code == 200
    assert "Pamstech House" in response.content.decode()


@pytest.mark.skipif(connection.vendor != "postgresql", reason="Postgres only")
def test_supabase_lockdown_revokes_api_roles():
    with connection.cursor() as cursor:
        cursor.execute(
            "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') "
            "THEN CREATE ROLE anon NOLOGIN; END IF; END $$"
        )
        cursor.execute("GRANT SELECT ON auth_user TO anon")
        cursor.execute("ALTER TABLE auth_user DISABLE ROW LEVEL SECURITY")

    lock_down_data_api()

    with connection.cursor() as cursor:
        cursor.execute("SELECT has_table_privilege('anon', 'auth_user', 'SELECT')")
        assert cursor.fetchone()[0] is False
        cursor.execute("SELECT relrowsecurity FROM pg_class WHERE relname = 'auth_user'")
        assert cursor.fetchone()[0] is True


def test_http_redirects_to_https_in_production(client, settings):
    settings.SECURE_SSL_REDIRECT = True
    response = client.get(reverse("core:home"))
    assert response.status_code == 301
    assert response["Location"].startswith("https://")


def test_home_survives_database_outage(client, monkeypatch):
    from django.db import OperationalError

    def broken(cls):
        raise OperationalError("database down")

    monkeypatch.setattr(SiteSettings, "get_solo", classmethod(broken))
    response = client.get(reverse("core:home"))
    assert response.status_code == 200
    assert "Pamstech House" in response.content.decode()
