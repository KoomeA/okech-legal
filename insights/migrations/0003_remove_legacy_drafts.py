"""Remove the five old-site article teasers that 0002 used to load as drafts.

Only drafts whose body is still the untouched placeholder are deleted, so an
article an editor has started writing (or published) is kept. Tags that the
seed created and nothing else uses are removed too.
"""

from django.db import migrations

SLUGS = [
    "future-of-digital-lending-in-kenya",
    "finance-act-2024-impact-on-smes",
    "data-protection-act-guide-for-employers",
    "understanding-the-sectional-properties-act-2020",
    "arbitration-vs-litigation",
]
TAG_SLUGS = [
    "digital-lending",
    "fintech",
    "finance-act",
    "tax",
    "data-protection",
    "employment",
    "sectional-titles",
    "property",
    "arbitration",
    "litigation",
]
PLACEHOLDER = "Carried over from the previous website"


def remove(apps, schema_editor):
    Insight = apps.get_model("insights", "Insight")
    Tag = apps.get_model("insights", "Tag")
    Insight.objects.filter(slug__in=SLUGS, status="draft", body__contains=PLACEHOLDER).delete()
    Tag.objects.filter(slug__in=TAG_SLUGS, insights__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("insights", "0002_seed_legacy_drafts")]

    operations = [migrations.RunPython(remove, migrations.RunPython.noop)]
