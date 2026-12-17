import logging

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
