import logging
import secrets

from django.conf import settings
from django.db import DatabaseError
from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect

from .models import Redirect

logger = logging.getLogger(__name__)


class RedirectFallbackMiddleware:
    """On a 404, look up the path (with and without a trailing slash) in Redirects."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code != 404:
            return response
        path = request.path
        candidates = {path, path.rstrip("/") or "/", path if path.endswith("/") else f"{path}/"}
        try:
            redirect = Redirect.objects.filter(old_path__in=candidates).first()
        except DatabaseError:
            logger.exception("Redirect lookup failed")
            return response
        if redirect is None or redirect.new_path == path:
            return response
        response_class = HttpResponsePermanentRedirect if redirect.is_permanent else HttpResponseRedirect
        return response_class(redirect.new_path)


class SecurityHeadersMiddleware:
    """Content Security Policy and Permissions-Policy for the public site.

    Each request gets a nonce (`request.csp_nonce`) for inline scripts. The
    admin (Unfold) ships its own inline scripts, so it keeps the other
    headers but no CSP.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        response = self.get_response(request)
        response.setdefault("Permissions-Policy", settings.PERMISSIONS_POLICY)
        is_html = response.get("Content-Type", "").startswith("text/html")
        if is_html and not request.path.startswith("/admin/") and "Content-Security-Policy" not in response:
            response["Content-Security-Policy"] = self.policy(request.csp_nonce)
        return response

    @staticmethod
    def policy(nonce):
        directives = {
            "default-src": ["'self'"],
            "script-src": ["'self'", f"'nonce-{nonce}'", "'unsafe-eval'"],
            "style-src": ["'self'", "'unsafe-inline'"],
            "img-src": ["'self'", "data:", *settings.CSP_IMG_HOSTS],
            "font-src": ["'self'"],
            "connect-src": ["'self'"],
            "frame-src": settings.CSP_FRAME_HOSTS,
            "form-action": ["'self'"],
            "frame-ancestors": ["'none'"],
            "base-uri": ["'self'"],
            "object-src": ["'none'"],
        }
        policy = "; ".join(f"{name} {' '.join(values)}" for name, values in directives.items())
        return policy if settings.DEBUG else f"{policy}; upgrade-insecure-requests"
