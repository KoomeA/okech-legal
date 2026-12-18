"""Small template helpers for the public site's design system."""

import json
import re
from functools import lru_cache
from pathlib import Path

from django import template
from django.conf import settings
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

ICON_DIR = Path(settings.BASE_DIR) / "templates" / "icons"
_ICON_NAME = re.compile(r"^[a-z0-9-]+$")


@lru_cache(maxsize=64)
def _icon_source(name: str) -> str:
    if not _ICON_NAME.match(name):
        raise template.TemplateSyntaxError(f"Invalid icon name: {name!r}")
    path = ICON_DIR / f"{name}.svg"
    if not path.is_file():
        raise template.TemplateSyntaxError(f"Unknown icon: {name!r}")
    return path.read_text(encoding="utf-8").strip()


@register.simple_tag
def icon(name, css_class="size-5", label=""):
    """Inline an SVG icon from templates/icons/.

    Icons are decorative (aria-hidden) unless a label is given, in which case
    they are exposed to assistive technology as an image with that name.
    """
    svg = _icon_source(name)
    if label:
        attrs = f'class="{escape(css_class)}" role="img" aria-label="{escape(label)}" focusable="false"'
    else:
        attrs = f'class="{escape(css_class)}" aria-hidden="true" focusable="false"'
    return mark_safe(svg.replace("<svg ", f"<svg {attrs} ", 1))  # noqa: S308 - trusted files, escaped attributes


@register.filter
def tel_href(number):
    """'+254 722 225 225' -> 'tel:+254722225225'."""
    digits = re.sub(r"[^\d+]", "", str(number or ""))
    return f"tel:{digits}" if digits else ""


_JSON_ESCAPES = {ord(">"): "\\u003E", ord("<"): "\\u003C", ord("&"): "\\u0026"}


@register.filter
def jsonld(data):
    """Serialise a dict for <script type="application/ld+json">, safe against </script>."""
    return mark_safe(json.dumps(data, ensure_ascii=False).translate(_JSON_ESCAPES))  # noqa: S308 - escaped above


@register.filter
def thumb_url(field_file):
    """URL of the card-size copy made when the image was uploaded (core.images)."""
    from core.images import thumb_name

    if not field_file:
        return ""
    return field_file.storage.url(thumb_name(field_file.name))
