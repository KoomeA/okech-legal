"""Carry the five article teasers from the old News & Insights page over as drafts.

The old site only had titles and summaries (no article text), so they are
created as drafts: an editor writes the body and publishes each one. Safe to
run again; an article that already exists (by slug) is left alone.
"""

from django.db import migrations

NOTE = (
    "<p><em>Carried over from the previous website, which only had this summary. "
    "Write the full article here, then publish.</em></p>"
)

ARTICLES = [
    {
        "slug": "future-of-digital-lending-in-kenya",
        "title": "The Future of Digital Lending in Kenya: Regulatory Frameworks and Consumer Protection",
        "excerpt": (
            "As the Central Bank of Kenya tightens regulations on digital credit providers, we explore the "
            "implications for fintech companies and borrowers alike: licensing requirements, data privacy "
            "concerns and the new consumer protection mandates."
        ),
        "author": False,
        "areas": ["real-estate-banking-finance"],
        "tags": ["Digital lending", "Fintech"],
        "featured": True,
    },
    {
        "slug": "finance-act-2024-impact-on-smes",
        "title": "The Impact of the Finance Act 2024 on SMEs in Kenya",
        "excerpt": (
            "An analysis of the new tax provisions introduced by the Finance Act 2024 and practical strategies "
            "for small and medium enterprises to stay compliant while optimising their tax position."
        ),
        "author": True,
        "areas": ["corporate-commercial-tax"],
        "tags": ["Finance Act", "Tax"],
    },
    {
        "slug": "data-protection-act-guide-for-employers",
        "title": "Navigating the Data Protection Act: A Guide for Employers",
        "excerpt": (
            "With the Office of the Data Protection Commissioner increasing enforcement, employers must understand "
            "their obligations regarding employee data. This guide outlines the key compliance steps."
        ),
        "author": True,
        "areas": ["corporate-commercial-tax"],
        "tags": ["Data protection", "Employment"],
    },
    {
        "slug": "understanding-the-sectional-properties-act-2020",
        "title": "Understanding the Sectional Properties Act 2020",
        "excerpt": (
            "The move from long-term leases to sectional titles is transforming property ownership in Kenya. "
            "What developers and buyers need to know about the conversion process."
        ),
        "author": True,
        "areas": ["real-estate-banking-finance"],
        "tags": ["Sectional titles", "Property"],
    },
    {
        "slug": "arbitration-vs-litigation",
        "title": "Dispute Resolution: Arbitration vs. Litigation",
        "excerpt": (
            "Choosing the right forum for a commercial dispute is critical. We compare the costs, timelines and "
            "enforceability of arbitration awards and court judgments in Kenya."
        ),
        "author": False,
        "areas": ["dispute-resolution"],
        "tags": ["Arbitration", "Litigation"],
    },
]


def seed(apps, schema_editor):
    Insight = apps.get_model("insights", "Insight")
    Tag = apps.get_model("insights", "Tag")
    PracticeArea = apps.get_model("firm", "PracticeArea")
    TeamMember = apps.get_model("firm", "TeamMember")
    founder = TeamMember.objects.filter(slug="okech-kennedy").first()

    for data in ARTICLES:
        if Insight.objects.filter(slug=data["slug"]).exists():
            continue
        insight = Insight.objects.create(
            slug=data["slug"],
            title=data["title"],
            excerpt=data["excerpt"],
            body=f"<p>{data['excerpt']}</p>{NOTE}",
            type="article",
            status="draft",
            is_featured=data.get("featured", False),
        )
        if data["author"] and founder:
            insight.authors.add(founder)
        insight.practice_areas.add(*PracticeArea.objects.filter(slug__in=data["areas"]))
        for name in data["tags"]:
            slug = name.lower().replace(" ", "-")
            tag, _ = Tag.objects.get_or_create(slug=slug, defaults={"name": name})
            insight.tags.add(tag)


class Migration(migrations.Migration):
    dependencies = [
        ("insights", "0001_initial"),
        ("core", "0004_seed_content"),
    ]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
