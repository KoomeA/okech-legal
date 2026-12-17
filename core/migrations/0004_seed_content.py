"""Content carried over from the previous (React) website, plus first drafts of the legal pages.

Every record is created only if it does not exist yet (matched by slug), and
site-settings text is only filled in where it is still empty, so running this
never overwrites anything edited in the dashboard.
"""

from django.db import migrations

PRACTICE_AREAS = [
    {
        "slug": "corporate-commercial-tax",
        "name": "Corporate, Commercial & Tax",
        "icon": "briefcase",
        "summary": "Legal infrastructure for sustainable growth for SMEs and established corporations.",
        "body": (
            "<p>From incorporation to complex transactions, we give businesses the legal structure they need "
            "to grow with confidence. We advise founders, boards and in-house teams on governance, contracts, "
            "tax and the protection of the ideas and data their businesses depend on.</p>"
        ),
        "services": [
            (
                "Corporate Structuring & Governance",
                [
                    "Incorporation of Private Limited Companies, Public Limited Companies (PLCs), and Limited "
                    "Liability Partnerships (LLPs).",
                    "Registration of Foreign Branches and subsidiaries for multinational entities.",
                    "Company Secretarial Services: Filing Annual Returns, Board Resolutions, and maintaining "
                    "statutory registers.",
                    "Advisory on Directors’ duties and liabilities.",
                ],
            ),
            (
                "Commercial Contracts & Joint Ventures",
                [
                    "Drafting and negotiation of complex commercial agreements including Shareholder Agreements, "
                    "Franchise Agreements, and Distribution Agreements.",
                    "Structuring Joint Ventures (JVs) for real estate and infrastructure projects.",
                    "Due diligence on mergers and acquisitions (M&A).",
                ],
            ),
            (
                "Tax Advisory & Compliance",
                [
                    "Guidance on tax obligations under the Income Tax Act, VAT Act, and Tax Procedures Act.",
                    "Representation before the Tax Appeals Tribunal (TAT).",
                    "Structuring transactions to ensure tax efficiency and compliance with KRA requirements.",
                ],
            ),
            (
                "Technology & Intellectual Property (IP)",
                [
                    "Protection of intangible assets through Trademarks, Patents, and Copyrights registration at "
                    "KIPI and KECOBO.",
                    "Drafting Software as a Service (SaaS) agreements and Technology Transfer contracts.",
                    "Data Protection Impact Assessments (DPIA) and compliance with the Data Protection Act, 2019.",
                ],
            ),
        ],
    },
    {
        "slug": "real-estate-banking-finance",
        "name": "Real Estate, Banking & Finance",
        "icon": "landmark",
        "summary": "End-to-end support in property and financial transactions, ensuring security of tenure.",
        "body": (
            "<p>Property and finance transactions are only as secure as the diligence behind them. We act for "
            "buyers, developers, lenders and borrowers, guiding each transaction from search and approval to "
            "registration and completion.</p>"
        ),
        "services": [
            (
                "Conveyancing & Real Estate Development",
                [
                    "Handling Sale Agreements, Transfers, and Long-term Leases for residential and commercial "
                    "properties.",
                    "Development Advisory: Guiding developers through Change of User, Amalgamation, Subdivision, "
                    "and obtaining approvals from County Governments and NCA.",
                    "Due Diligence: Conducting historical searches at the Land Registry and survey verifications "
                    "to detect fraud or encumbrances.",
                ],
            ),
            (
                "Banking & Securities Perfection",
                [
                    "Acting for Banks, Saccos, and Microfinance Institutions in the preparation and registration "
                    "of securities including Charges, Mortgages, and Debentures.",
                    "Advisory on the Moveable Property Security Rights Act, 2017.",
                    "Debt restructuring and loan syndication agreements.",
                ],
            ),
        ],
    },
    {
        "slug": "dispute-resolution",
        "name": "Dispute Resolution",
        "icon": "gavel",
        "summary": "Fearless advocacy for our clients’ rights across the Kenyan judicial hierarchy.",
        "body": (
            "<p>When disputes arise, we combine careful preparation with decisive advocacy. We represent clients "
            "at every level of the Kenyan courts and in arbitration and mediation, always weighing the cost of a "
            "fight against the value of a settlement that preserves the relationship.</p>"
        ),
        "services": [
            (
                "Civil & Commercial Litigation",
                [
                    "Representation in the Magistrates Courts, High Court, Court of Appeal, and Supreme Court.",
                    "Handling complex commercial disputes, breach of contract suits, and insurance claims.",
                    "Constitutional Petitions and Judicial Review applications.",
                ],
            ),
            (
                "Employment & Labour Relations",
                [
                    "Representation in the Employment and Labour Relations Court (ELRC).",
                    "Defense against Unfair Termination and Wrongful Dismissal claims.",
                    "Advisory on Redundancy procedures, restructuring, and Collective Bargaining Agreements (CBAs).",
                ],
            ),
            (
                "Environment & Land Court (ELC)",
                [
                    "Resolving boundary disputes, trespass claims, and adverse possession suits.",
                    "Litigation regarding Compulsory Acquisition and compensation by the State.",
                ],
            ),
            (
                "Alternative Dispute Resolution (ADR)",
                [
                    "Representation in Arbitration proceedings.",
                    "Court-Annexed Mediation and private negotiation settlements to preserve business relationships.",
                ],
            ),
        ],
    },
    {
        "slug": "private-client",
        "name": "Private Client & Specialised Services",
        "icon": "users",
        "summary": "Handling personal legal matters with discretion, empathy, and professionalism.",
        "body": (
            "<p>Some of the most important legal matters are personal ones. We help individuals and families plan "
            "for the future, resolve family disputes, move across borders and respond to investigations, with "
            "the discretion these matters deserve.</p>"
        ),
        "services": [
            (
                "Family Law, Succession & Trusts",
                [
                    "Estate Planning: Drafting of Wills, Codicils, and the creation of private Family Trusts.",
                    "Probate: Petitioning for Grants of Letters of Administration (Intestate) and Grants of "
                    "Probate (Testate).",
                    "Family Litigation: Divorce proceedings, Division of Matrimonial Property, and Child Custody "
                    "disputes.",
                ],
            ),
            (
                "Immigration & Global Mobility",
                [
                    "Processing of Class D (Employment) and Class G (Investor) Work Permits.",
                    "Applications for Permanent Residence and Kenya Citizenship.",
                    "Appeals to the Kenya Citizenship and Immigration Services (KCIS) regarding rejected permits.",
                ],
            ),
            (
                "Environmental Compliance",
                [
                    "Advisory on compliance with NEMA regulations and the Environmental Management and "
                    "Co-ordination Act (EMCA).",
                    "Defense in environmental prosecution and Tribunal matters.",
                ],
            ),
            (
                "Criminal Defense",
                [
                    "Representation in white-collar crime investigations (Anti-Corruption, Fraud).",
                    "Bail and Bond applications and criminal trial defense.",
                ],
            ),
        ],
    },
]

SECTORS = [
    (
        "real-estate-construction",
        "Real Estate & Construction",
        "building-2",
        "Serving Developers, Contractors, Landowners, and REITs.",
        [
            "Project Structuring: JV models and SPVs.",
            "Construction Law: FIDIC & JBC contracts.",
            "Regulatory Approvals: NCA & NEMA compliance.",
            "Off-Plan Sales: Letters of Offer & Sale Agreements.",
        ],
    ),
    (
        "banking-fintech",
        "Banking & Fintech",
        "landmark",
        "Serving Banks, Microfinance, Saccos, and Digital Lenders.",
        [
            "Lending Documentation & Syndicated Loans.",
            "Fintech Regulation & Digital Credit Provider licensing.",
            "Recoveries, Insolvency & Debt Realization.",
            "AML & CFT Regulatory Audits.",
        ],
    ),
    (
        "technology-media",
        "Technology & Media (TMT)",
        "search",
        "Serving Startups, Software Companies, and Creative Agencies.",
        [
            "Startup Fundraising (SAFE notes, Convertible notes).",
            "IP Commercialization & SaaS Agreements.",
            "Data Governance & DPIAs.",
            "E-Commerce Terms & Privacy Policies.",
        ],
    ),
    (
        "transport-logistics",
        "Transport & Logistics",
        "briefcase",
        "Serving Haulage Companies, Freight Forwarders, and Importers.",
        [
            "Cargo Claims (Lost/Damaged goods).",
            "Regulatory Compliance (KRA Customs, SGR).",
            "Warehousing Leases & Fleet Management.",
            "Goods in Transit (GIT) Insurance disputes.",
        ],
    ),
    (
        "manufacturing-fmcg",
        "Manufacturing & FMCG",
        "shield",
        "Serving Factories, EPZ Enterprises, and Distributors.",
        [
            "Supply Chain Contracts & Distribution Agreements.",
            "EPZ & SEZ Advisory for tax incentives.",
            "Product Liability Defense & KEBS Standards.",
            "Occupational Health & Safety Audits.",
        ],
    ),
    (
        "ngos-civil-society",
        "NGOs & Civil Society",
        "users",
        "Serving Charities, Foundations, and Religious Institutions.",
        [
            "Registration of NGOs, Trusts, and Societies.",
            "Income Tax & VAT Exemptions processing.",
            "Compliance filing & Immigration for expatriates.",
            "Grant Agreement reviews & Donor compliance.",
        ],
    ),
    (
        "hospitality-tourism-conservation",
        "Hospitality, Tourism & Conservation",
        "book-open",
        "Serving Hotels, Lodges, and Conservancies.",
        [
            "Advisory on licensing, land use, and operational compliance within the tourism sector.",
            "Drafting Management Agreements for hotels and lodges.",
            "Conservancy Leases and Community Land agreements.",
            "Employment & Labor compliance for hospitality staff.",
        ],
    ),
]

FOUNDER = {
    "slug": "okech-kennedy",
    "name": "Okech Kennedy",
    "role": "Founding Partner",
    "credentials": "LL.M (UoN), LL.B (UoN), Dip. Law (KSL), CPS (K)",
    "summary": (
        "Founding Partner, with over 15 years of experience in high-stakes commercial litigation and "
        "corporate structuring."
    ),
    "bio": (
        "<p>Okech Kennedy is the Founding Partner of the firm. With over 15 years of experience in high-stakes "
        "commercial litigation and corporate structuring, he has successfully represented leading financial "
        "institutions and multinational corporations.</p>"
        "<p>He holds a Master of Laws (LL.M) in International Trade &amp; Investment Law from the University of "
        "Nairobi, and is an Advocate of the High Court of Kenya.</p>"
    ),
    "areas": ["corporate-commercial-tax", "dispute-resolution", "real-estate-banking-finance"],
}

ABOUT_BODY = (
    "<p>Okech K &amp; Co Advocates is a progressive, full-service law firm based in Nairobi, Kenya. In a legal "
    "landscape often characterized by opacity and delay, our firm distinguishes itself through a commitment to "
    "speed, discretion, and value-addition. We do not merely offer legal opinions; we provide strategic business "
    "solutions that mitigate risk and facilitate growth.</p>"
    "<p>Founded by Okech Kennedy, an advocate with extensive experience in corporate and commercial law, our firm "
    "leverages deep industry knowledge to serve a diverse clientele ranging from startups to multinational "
    "corporations. Our approach is rooted in understanding the unique challenges faced by businesses today, "
    "allowing us to tailor our services to meet specific needs effectively.</p>"
)

FOUNDER_MESSAGE = (
    "<p>Welcome to Okech K &amp; Co Advocates. When we established this firm, our vision was clear: to build a "
    "legal practice that bridges the gap between rigid legal theory and the dynamic needs of modern business.</p>"
    "<p>Our firm is built on a foundation of Technical Excellence. We understand that in high-stakes transactions "
    "and litigation, details matter. This is why we have cultivated a culture of rigorous analysis and precision. "
    "We do not just handle files; we engineer solutions.</p>"
    "<p>We are also deeply committed to Integrity. In an industry where trust is paramount, we pledge total "
    "transparency. Whether we are advising a startup on intellectual property or defending a multinational "
    "corporation in court, our advice is always honest, direct, and geared towards your long-term success.</p>"
)

PRIVACY = """
<h2>Who we are</h2>
<p>Okech K &amp; Co Advocates (“the firm”, “we”, “us”) is a law firm based at Pamstech House, Westlands,
Nairobi. We are the data controller for the personal data described in this notice, which explains how we
collect and use personal data through this website in line with the Data Protection Act, 2019 and its
regulations.</p>

<h2>What we collect</h2>
<ul>
<li><strong>Enquiries:</strong> your name, email address, phone number, organisation and the details of your
message when you contact us through the website.</li>
<li><strong>Firm profile requests:</strong> your name, email address and, if you give them, your phone number
and organisation.</li>
<li><strong>Newsletter:</strong> your email address, name and the topics you choose, if you subscribe.</li>
<li><strong>Technical data:</strong> a one-way scrambled (hashed) form of your IP address, kept to protect our
forms from abuse, and the page you sent a form from.</li>
</ul>
<p>Please do not send confidential or sensitive details of a legal matter through the website. We will ask for
what we need once we have agreed to act for you.</p>

<h2>Why we use it</h2>
<ul>
<li>To respond to your enquiry and, where you ask us to, to take steps towards acting for you (your consent
and our legitimate interest in responding to people who contact us).</li>
<li>To send you the firm profile you requested and, occasionally, to follow up about our services (consent,
which you can withdraw at any time).</li>
<li>To send you the insights you subscribed to (consent).</li>
<li>To keep the website secure and to meet our legal and professional obligations (legal obligation and
legitimate interest).</li>
</ul>
<p>We do not sell personal data and we do not use it for automated decision-making.</p>

<h2>Who we share it with</h2>
<p>Only with service providers who help us run the website and our email, under contracts that require them to
protect it: website hosting, our database, file storage and email delivery. Some of these providers process data
outside Kenya; where they do, we rely on appropriate safeguards as required by the Act. We may also disclose data
where the law requires it.</p>

<h2>How long we keep it</h2>
<p>Enquiries that do not lead to an engagement and firm profile requests are kept for up to 24 months, then
deleted. Newsletter details are kept until you unsubscribe. If we act for you, your file is kept for the period
required by our professional rules.</p>

<h2>Your rights</h2>
<p>You may ask to be informed of how your data is used, to access it, to have it corrected or deleted, to object to
its use, and to withdraw consent at any time. Write to us using the details below. If you are not satisfied with
our response, you may complain to the Office of the Data Protection Commissioner.</p>

<h2>Cookies</h2>
<p>This website uses only the cookies it needs to work: a security cookie that protects our forms, and, for our
staff only, a sign-in cookie. We do not use advertising or tracking cookies.</p>

<h2>Contact</h2>
<p>For any question about this notice or your data, email us at the address shown on our
<a href="/contact/">contact page</a>, marked “Data protection”.</p>
"""

TERMS = """
<h2>Using this website</h2>
<p>This website is provided by Okech K &amp; Co Advocates for general information about the firm and its
services. By using it you agree to these terms. If you do not agree, please do not use the website.</p>

<h2>No legal advice</h2>
<p>Nothing on this website is legal advice. Content is general in nature, may not reflect recent changes in the
law and should not be relied on for any particular matter. Please speak to an advocate about your own
circumstances.</p>

<h2>No advocate–client relationship</h2>
<p>Using this website, sending us a message or downloading material from it does not create an advocate–client
relationship. That relationship begins only once we have confirmed in writing that we will act for you.</p>

<h2>Intellectual property</h2>
<p>The content, design and logo of this website belong to the firm. You may share links to our pages and quote
short extracts of our insights with acknowledgement. Any other use needs our written permission.</p>

<h2>Links to other websites</h2>
<p>We are not responsible for the content of external websites we link to.</p>

<h2>Liability</h2>
<p>We take care to keep this website accurate and available, but we do not guarantee that it is complete, current
or free of errors, and we are not liable for loss arising from reliance on its content, to the extent the law
allows.</p>

<h2>Governing law</h2>
<p>These terms are governed by the laws of Kenya, and the courts of Kenya have jurisdiction over any dispute about
them.</p>
"""

DISCLAIMER = """
<p>The information on this website is published by Okech K &amp; Co Advocates, Advocates of the High Court of
Kenya, for general information only. It is not legal advice and is not a substitute for advice on your specific
circumstances.</p>
<p>Contacting the firm through this website does not create an advocate–client relationship, and information you
send before we have agreed to act for you may not be treated as confidential or privileged. Please do not send
confidential details of a matter until we have confirmed that we can act.</p>
<p>Insights and publications speak as at their date of publication. The law changes, and we do not undertake to
update past articles.</p>
"""

CAREERS = """
<p>We are always looking for exceptional legal talent to join our growing practice. If you share our commitment
to excellence and integrity, we would love to hear from you.</p>
<h2>How to apply</h2>
<p>Send your CV and a short cover letter to our email address on the <a href="/contact/">contact page</a>, with
“Careers” and the role you are interested in (for example advocate, pupil or intern) in the subject line. We
read every application and will contact shortlisted candidates.</p>
"""

PAGES = [
    ("privacy", "Privacy notice", "How we collect and use personal data, under the Data Protection Act, 2019.", PRIVACY),
    ("terms", "Terms of use", "The terms that apply when you use this website.", TERMS),
    ("disclaimer", "Disclaimer", "Important information about the content of this website.", DISCLAIMER),
    ("careers", "Careers", "Join a progressive practice built on excellence and integrity.", CAREERS),
]


def service_description(points):
    return "\n".join(points)


def seed(apps, schema_editor):
    PracticeArea = apps.get_model("firm", "PracticeArea")
    Service = apps.get_model("firm", "Service")
    Sector = apps.get_model("firm", "Sector")
    TeamMember = apps.get_model("firm", "TeamMember")
    SiteSettings = apps.get_model("core", "SiteSettings")
    Page = apps.get_model("core", "Page")
    Redirect = apps.get_model("core", "Redirect")

    for order, data in enumerate(PRACTICE_AREAS):
        area, created = PracticeArea.objects.get_or_create(
            slug=data["slug"],
            defaults={
                "name": data["name"],
                "icon": data["icon"],
                "summary": data["summary"],
                "body": data["body"],
                "order": order,
            },
        )
        if created:
            for service_order, (name, points) in enumerate(data["services"]):
                Service.objects.create(
                    practice_area=area, name=name, description=service_description(points), order=service_order
                )

    for order, (slug, name, icon, summary, points) in enumerate(SECTORS):
        items = "".join(f"<li>{point.replace('&', '&amp;')}</li>" for point in points)
        Sector.objects.get_or_create(
            slug=slug,
            defaults={"name": name, "icon": icon, "summary": summary, "body": f"<ul>{items}</ul>", "order": order},
        )

    founder, created = TeamMember.objects.get_or_create(
        slug=FOUNDER["slug"],
        defaults={key: FOUNDER[key] for key in ("name", "role", "credentials", "summary", "bio")},
    )
    if created:
        founder.practice_areas.set(PracticeArea.objects.filter(slug__in=FOUNDER["areas"]))

    settings, _ = SiteSettings.objects.get_or_create(pk=1)
    changed = False
    if not settings.about_body:
        settings.about_body = ABOUT_BODY
        changed = True
    if not settings.founder_message:
        settings.founder_message = FOUNDER_MESSAGE
        changed = True
    if settings.founder_id is None:
        settings.founder = founder
        changed = True
    if changed:
        settings.save()

    for slug, title, intro, body in PAGES:
        Page.objects.get_or_create(slug=slug, defaults={"title": title, "intro": intro, "body": body.strip()})

    Redirect.objects.get_or_create(old_path="/news-insights", defaults={"new_path": "/insights/"})


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0003_page_sitesettings_about_body_and_more"),
        ("firm", "0001_initial"),
    ]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
