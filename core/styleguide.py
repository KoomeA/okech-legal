"""Sample content for the internal design-system page (/styleguide/).

Tailwind scans this file (see assets/css/site.css), so classes named here are built.
"""

STYLEGUIDE_SWATCHES = [
    {"name": "Midnight", "value": "oklch(0.18 0.04 260)", "role": "Primary, text", "css": "bg-midnight"},
    {"name": "Merlot", "value": "oklch(0.25 0.12 25)", "role": "Calls to action", "css": "bg-merlot"},
    {"name": "Gold", "value": "oklch(0.75 0.12 85)", "role": "Accents on dark", "css": "bg-gold"},
    {"name": "Gold ink", "value": "oklch(0.52 0.10 78)", "role": "Small gold text", "css": "bg-accent-ink"},
    {"name": "Paper", "value": "oklch(0.98 0.01 85)", "role": "Background", "css": "bg-paper"},
    {"name": "Slate", "value": "oklch(0.45 0.04 260)", "role": "Muted text", "css": "bg-muted-foreground"},
]

STYLEGUIDE_AREAS = [
    {
        "icon": "briefcase",
        "title": "Corporate & Commercial",
        "text": "Structuring, transactions and governance for growing businesses.",
    },
    {
        "icon": "gavel",
        "title": "Litigation & Dispute Resolution",
        "text": "Strategic representation before courts, tribunals and arbitral bodies.",
    },
    {
        "icon": "landmark",
        "title": "Real Estate & Conveyancing",
        "text": "Acquisitions, leases and title work handled with precision.",
    },
]

STYLEGUIDE_INSIGHTS = [
    {
        "category": "Tax",
        "title": "What the Finance Act means for digital businesses",
        "minutes": 6,
        "excerpt": "A practical summary of the changes and the steps companies should take this quarter.",
    },
    {
        "category": "Employment",
        "title": "Remote work contracts: five clauses to review",
        "minutes": 4,
        "excerpt": "Hybrid working is here to stay. Make sure your employment contracts keep up.",
    },
    {
        "category": "Data protection",
        "title": "Registering as a data controller in Kenya",
        "minutes": 5,
        "excerpt": "Who needs to register with the ODPC, what it costs and how long it takes.",
    },
]
