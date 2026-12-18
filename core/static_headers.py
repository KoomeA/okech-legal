"""Cache headers for static files served by WhiteNoise on Vercel.

WhiteNoise marks hashed files (e.g. site.3f2a9c.css) immutable for browsers,
but Vercel's CDN only stores a function response that says so explicitly.
Kept free of Django imports: settings.py imports it.
"""

ONE_YEAR = 60 * 60 * 24 * 365


def add_cdn_cache_headers(headers, path, url):
    if "immutable" in headers.get("Cache-Control", ""):
        headers["Vercel-CDN-Cache-Control"] = f"max-age={ONE_YEAR}"
