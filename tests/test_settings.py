import os
import subprocess
import sys
from pathlib import Path

import pytest

# Vercel's Django builder imports the settings module *without* django.setup()
# and JSON-serialises it. Anything that resolves URLs or touches the app
# registry at import time breaks the deploy, so reproduce that here.
VERCEL_LIKE_READ = """
import importlib, json
mod = importlib.import_module("config.settings")
json.dumps({k: getattr(mod, k) for k in dir(mod) if k.isupper()}, default=str)
"""


def test_settings_load_without_django_setup():
    env = {**os.environ, "DJANGO_SECRET_KEY": "test", "DJANGO_SETTINGS_MODULE": "config.settings"}
    result = subprocess.run(
        [sys.executable, "-c", VERCEL_LIKE_READ],
        cwd=Path(__file__).resolve().parent.parent,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "value",
    ["pub-abc.r2.dev", "https://pub-abc.r2.dev", "https://pub-abc.r2.dev/", " http://pub-abc.r2.dev// "],
)
def test_public_media_domain_accepts_a_pasted_url(value):
    from config.settings import bare_host

    assert bare_host(value) == "pub-abc.r2.dev"
