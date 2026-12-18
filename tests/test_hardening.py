"""Phase 6: security headers, Content Security Policy and static caching."""

import re

import pytest
from django.contrib.auth.models import User

from core.static_headers import add_cdn_cache_headers

pytestmark = pytest.mark.django_db


def test_public_pages_send_a_csp_with_a_fresh_nonce(client):
    first = client.get("/")
    policy = first["Content-Security-Policy"]
    nonce = re.search(r"'nonce-([^']+)'", policy)[1]
    assert f'<script nonce="{nonce}">' in first.content.decode()  # the inline no-js script
    assert "frame-ancestors 'none'" in policy and "object-src 'none'" in policy
    assert "frame-src https://www.google.com" in policy  # the office map
    second = client.get("/")
    assert re.search(r"'nonce-([^']+)'", second["Content-Security-Policy"])[1] != nonce


def test_csp_allows_r2_images_when_configured(client, settings):
    settings.CSP_IMG_HOSTS = ["https://media.okechk.co.ke"]
    assert "img-src 'self' data: https://media.okechk.co.ke" in client.get("/")["Content-Security-Policy"]


def test_upgrade_insecure_requests_only_in_production(client, settings):
    settings.DEBUG = False
    assert "upgrade-insecure-requests" in client.get("/")["Content-Security-Policy"]
    settings.DEBUG = True
    assert "upgrade-insecure-requests" not in client.get("/")["Content-Security-Policy"]


def test_other_security_headers(client):
    response = client.get("/insights/")
    assert "camera=()" in response["Permissions-Policy"]
    assert response["X-Frame-Options"] == "DENY"
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response["Cross-Origin-Opener-Policy"] == "same-origin"
    assert response["X-Content-Type-Options"] == "nosniff"


def test_admin_keeps_headers_but_no_csp(client):
    User.objects.create_superuser("boss", "boss@example.com", "pw-123456789")
    client.login(username="boss", password="pw-123456789")
    response = client.get("/admin/")
    assert response.status_code == 200
    assert "Content-Security-Policy" not in response
    assert response["X-Frame-Options"] == "DENY"


def test_non_html_responses_have_no_csp(client):
    response = client.get("/robots.txt")
    assert "Content-Security-Policy" not in response


def test_hashed_static_files_are_cached_on_vercels_cdn():
    hashed = {"Cache-Control": "max-age=315360000, public, immutable"}
    add_cdn_cache_headers(hashed, "/x", "/static/css/site.3f2a.css")
    assert hashed["Vercel-CDN-Cache-Control"] == "max-age=31536000"
    plain = {"Cache-Control": "max-age=60, public"}
    add_cdn_cache_headers(plain, "/x", "/static/favicon.ico")
    assert "Vercel-CDN-Cache-Control" not in plain


def test_contact_details_are_a_list_with_headings(client):
    body = client.get("/contact/").content.decode()
    assert "<dl" not in body
    assert '<h3 class="font-serif text-lg font-semibold text-primary">Our office</h3>' in body
