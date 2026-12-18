"""Helpers for showing an insight: heading anchors, contents list, citation, sharing."""

import datetime
import re
from urllib.parse import quote, urlencode

from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe
from django.utils.text import slugify

H2 = re.compile(r"<h2(?P<attrs>\s[^>]*)?>(?P<inner>.*?)</h2>", re.IGNORECASE | re.DOTALL)
ID_ATTR = re.compile(r"\s+id\s*=\s*(\"[^\"]*\"|'[^']*'|\S+)", re.IGNORECASE)
# Anchors already used by the page layout.
RESERVED_IDS = {"main", "content", "contents", "top"}


def with_contents(body):
    """Give every h2 in `body` a stable id and return (html, contents).

    `contents` is a list of {"id", "title"} for the "In this article" list.
    The body was sanitised when it was saved, so it is safe to mark safe.
    """
    contents = []
    used = set(RESERVED_IDS)

    def anchor(match):
        title = " ".join(strip_tags(match["inner"]).split())
        if not title:
            return match[0]
        base = slugify(title)[:60].strip("-") or "section"
        slug, n = base, 2
        while slug in used:
            slug, n = f"{base}-{n}", n + 1
        used.add(slug)
        contents.append({"id": slug, "title": title})
        attrs = ID_ATTR.sub("", match["attrs"] or "")
        return f'<h2 id="{slug}"{attrs}>{match["inner"]}</h2>'

    html = H2.sub(anchor, body or "")
    return mark_safe(html), contents  # noqa: S308 - body is sanitised on save


def citation(insight, url, firm_name, today):
    """An OSCOLA-style citation, e.g.
    Okech Kennedy, 'Title' (Okech K & Co Advocates, 15 October 2024) <url> accessed 17 December 2026
    """
    authors = [a.name for a in insight.authors.all()]
    who = f"{' and '.join(authors)}, " if authors else ""
    published = f", {_long_date(insight.published_at)}" if insight.published_at else ""
    return f"{who}'{insight.title}' ({firm_name}{published}) <{url}> accessed {_long_date(today)}"


def _long_date(value):
    if isinstance(value, datetime.datetime):
        value = timezone.localtime(value)
    return f"{value.day} {value:%B %Y}"


def share_links(url, title):
    return [
        {
            "label": "LinkedIn",
            "icon": "linkedin",
            "href": "https://www.linkedin.com/sharing/share-offsite/?" + urlencode({"url": url}),
        },
        {
            "label": "X",
            "icon": "x-social",
            "href": "https://twitter.com/intent/tweet?" + urlencode({"url": url, "text": title}),
        },
        {
            "label": "WhatsApp",
            "icon": "whatsapp",
            "href": "https://wa.me/?" + urlencode({"text": f"{title} {url}"}),
        },
        {
            "label": "Email",
            "icon": "mail",
            "href": f"mailto:?subject={quote(title)}&body={quote(url)}",
        },
    ]
