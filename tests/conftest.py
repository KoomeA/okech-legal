import pytest


@pytest.fixture(autouse=True)
def _test_friendly_settings(settings):
    # Production settings redirect plain HTTP to HTTPS; the test client speaks
    # HTTP, so turn the redirect off (it has its own test).
    settings.SECURE_SSL_REDIRECT = False
    # The hashed-manifest storage needs `collectstatic` first; tests don't.
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
