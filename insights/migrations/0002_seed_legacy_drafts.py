"""Formerly loaded the five article teasers from the old site as drafts.

The firm decided not to carry them over, so this migration now does nothing;
0003 removes them from databases where it already ran. Kept (empty) so the
migration history stays consistent.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("insights", "0001_initial"),
        ("core", "0004_seed_content"),
    ]

    operations = []
