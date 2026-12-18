# Okech K & Co Advocates: migration to Django + Unfold

**Implementation report, step 1 (review and plan)**
Date: 17 December 2026
Scope: review the current site, then plan the rebuild as a Django site with an Unfold admin dashboard and a redesigned public site with an Insights section. Target hosting: Vercel, with Supabase Postgres and R2 (or S3) for media.

---

## 1. Executive summary

The current site is a **Vite + React single-page app** built from a Manus AI template. It is deployed to **Cloudflare Workers as static assets only**. Its five pages hold hardcoded content. There is no database, no CMS and no working backend in production.

- **Nothing the site collects reaches the firm.** The contact form only pretends to submit. The "live chat" replies are scripted. The newsletter box does nothing. The profile-download form calls an API that is not deployed, so it fails.
- **Mobile visitors cannot navigate.** The menu links are hidden below the `md` breakpoint and there is no hamburger menu.
- **The fonts on screen are not the intended ones.** The page loads Playfair Display and Lora but never applies them, so browsers show Georgia/Times and the system sans-serif (see §2.3).
- **The design language works and is worth keeping:** editorial layout, midnight blue, burgundy, gold and cream, sharp corners. The new site should keep it and fix the issues above.

**Recommended approach:** Django 5.2 LTS with server-rendered templates, Tailwind CSS v4 reusing the **exact same colour tokens**, and HTMX/Alpine.js for small interactive parts. Unfold provides a branded admin dashboard where the firm manages Insights, team, practice areas, enquiries and leads. Deploy on Vercel's Python runtime, use Supabase Postgres through its connection pooler, and store media (images and PDFs) on Cloudflare R2.

---

## 2. Review of the current site

### 2.1 Stack and structure

| Item | Current state |
|---|---|
| Framework | React 19 SPA, Vite 7, wouter routing, Tailwind v4, shadcn/ui (about 50 Radix components, fewer than 10 used) |
| Origin | Manus template: `vite-plugin-manus-runtime`, Manus `allowedHosts`, unused `ManusDialog`, `Map` (Manus maps proxy), `getLoginUrl` OAuth helper |
| Pages | `/` Home, `/practice-areas`, `/team`, `/news-insights`, `/contact`, 404 |
| Content | All hardcoded in JSX (PracticeAreas.tsx alone is 648 lines) |
| Backend | `server/index.ts` Express + Mailgun with one endpoint, `POST /api/profile-download`. **Not deployed** (see 2.2) |
| Deploy | `wrangler.jsonc` serves `./dist` as static assets, with no Worker script and no SPA fallback |
| Assets | 6 photos at 1.2–1.6 MB each (unoptimised JPEG); `logo_final.png` is actually a 2048px **WebP**; `favicon.png` is 727 KB; **3 profile PDFs** of 6–7 MB each, of which only one is linked |
| Repo hygiene | **About 300 `*Zone.Identifier` files committed** (Windows download metadata, some with mangled names); `ideas.md` holds the design brief |

### 2.2 Functional defects (production today)

| # | Issue | Impact |
|---|---|---|
| F1 | Contact form handler does `await setTimeout(1500)` and then shows "Message sent successfully!" | **Enquiries are silently lost.** This is the most serious issue |
| F2 | `ChatWidget` shows "Online" and auto-replies "A legal representative will be with you shortly" | Misleading: nobody receives these messages |
| F3 | `/api/profile-download` does not exist on Cloudflare (static assets only). The server also would not compile: `server/index.ts:59` has an unterminated string literal, so `npm run build` fails at the esbuild step | Profile download always errors. The PDF is publicly reachable at `/Okech_K_and_Co_Advocates_Profile.pdf` anyway, so the "gate" does nothing |
| F4 | No SPA fallback in `wrangler.jsonc` (`not_found_handling`) | Refreshing or deep-linking `/team`, `/contact` and similar pages returns 404 |
| F5 | Newsletter input has no handler | Sign-ups are lost |
| F6 | No mobile navigation | Phone users can reach only the Contact button |
| F7 | Dead controls: "Our Expertise" hero button, "View All Sectors", "View Careers", footer `#contact`, Privacy and Terms (`href="#"`) | Broken journeys |
| F8 | Insights are four hardcoded cards plus one featured card with no detail pages; "Read Article" goes nowhere | No real publishing capability |
| F9 | Email HTML in `server/index.ts` interpolates raw user input | HTML injection into the firm's inbox (low risk; fix in the rebuild) |
| F10 | Umami script tag with unresolved `%VITE_ANALYTICS_ENDPOINT%` placeholders | 404 request on every page load; no analytics |

### 2.3 Design system (to carry over **exactly**)

Colours, from `client/src/index.css`:

| Token | Role | Value |
|---|---|---|
| `--primary` | Midnight Blue: text, dark sections | `oklch(0.18 0.04 260)` ≈ `#0F172A` |
| `--secondary` | Burgundy/Merlot: CTAs, highlights | `oklch(0.25 0.12 25)` ≈ `#4A0404` |
| `--accent` | Gold/Bronze: eyebrows, icons, rules | `oklch(0.75 0.12 85)` ≈ `#C5A059` |
| `--background` | Paper/Cream | `oklch(0.98 0.01 85)` ≈ `#F9F7F2` |
| `--muted` | Darker cream | `oklch(0.94 0.01 85)` |
| `--muted-foreground` | Body grey-blue | `oklch(0.45 0.04 260)` |
| `--border` | Gold-tinted rule | `oklch(0.85 0.02 85)` |
| `--card` | White | `oklch(1 0 0)` |
| `--radius` | Sharp editorial corners | `0rem` |

Recurring motifs: small gold uppercase eyebrow labels with wide tracking, large bold serif headlines, an italic burgundy emphasis word, alternating cream/white/midnight sections, gold corner-bracket frames on images, and a burgundy left-rule blockquote.

**Font finding.** `index.html` loads **Playfair Display** and **Lora** from Google Fonts. `index.css` never maps them to Tailwind's `--font-serif` / `--font-sans`, so in practice:
- `font-serif` (headings, nav and most text) renders as **Georgia / Times New Roman**
- `<p>` (`font-sans`) renders as the **system sans-serif** (Segoe UI, San Francisco or Roboto)

The design brief in `ideas.md` names Playfair Display for headlines and Lora for body text. **Decision needed (§9, D1):** match what visitors see today, or what the brief intended. Recommendation: the intended fonts. Playfair Display for headings, Lora for long-form Insight text, and a clean sans (Inter) for UI and short body text, all self-hosted.

### 2.4 Content inconsistencies to resolve during migration

- Three email domains appear: `litigation@okechk.co.ke`, `info@okechkadvocates.com`, `okech@okechadvocates.com`. Which ones are real?
- Office address is Westlands (Pamstech House, "Woodvale **Groove**", probably *Grove*), but the map embed points to **Upper Hill**.
- The Team page uses `team_collaboration.jpg` as the founder's photo although `kennedy.jpeg` exists. Credentials differ between Home and Team (`CPS (K)`).
- The Home "Who We Are" paragraph repeats one sentence. The founder's letter is a single paragraph with the sign-off inline.
- Two different "Sectors" lists exist (Home: "Hospitality & Tourism"; Practice Areas: "Hospitality, Tourism & Conservation").
- Navigation is duplicated in every page file, with slightly different `sticky` and `fixed` behaviour.

---

## 3. Target architecture

```
                 ┌───────────────────────── Vercel ─────────────────────────┐
 Visitor ──HTTPS─▶ CDN (static: /static/* via collectstatic, cache headers)  │
                 │   │                                                       │
                 │   ▼                                                       │
                 │ Python function (Django 5.2, WSGI)                        │
                 │   ├─ Public site  (templates + Tailwind + HTMX/Alpine)    │
                 │   └─ /admin       (Unfold dashboard, Django auth)         │
                 └───┬─────────────────────────────┬────────────────────────┘
                     │ Postgres (pooler :6543)     │ S3 API
                     ▼                             ▼
            Supabase Postgres               Cloudflare R2
            (data only)                     ├─ public bucket → media.okechk.co.ke (images, public PDFs)
                                            └─ private bucket → firm profile PDF (presigned URLs)
                     Mailgun (via django-anymail): enquiry and lead notifications, newsletter confirmation
```

### 3.1 Stack choices

| Concern | Choice | Why |
|---|---|---|
| Framework | **Django 5.2 LTS**, Python 3.12 | LTS support until April 2028 |
| Admin | **django-unfold** | Modern Tailwind-based admin; brand colours, sidebar navigation, dashboard callback, charts, tabs, filters |
| Front-end | **Django templates + Tailwind v4** (via `django-tailwind-cli`, standalone binary, no Node at runtime) + **HTMX** (filters, form posts) + **Alpine.js** (mobile menu, dialogs) | Reuses the current Tailwind tokens with no SPA. Server-rendered HTML is better for SEO and faster on the first load |
| Components | `django-cotton` (or plain `{% include %}`) | Reusable partials for nav, footer, cards, eyebrow headings and so on, replacing the duplicated JSX |
| Rich text | **django-prose-editor** (Tiptap) + **nh3** sanitising | Clean HTML with headings, lists, quotes, links, tables and footnotes; no editor bloat |
| Database | **Supabase Postgres** via the *transaction pooler* (port 6543), `CONN_MAX_AGE=0`, `DISABLE_SERVER_SIDE_CURSORS=True` | Serverless-safe connection handling |
| Media | **django-storages** (S3 backend) → **Cloudflare R2** | Zero egress fees for the 6–7 MB PDFs; the firm already uses Cloudflare. Supabase Storage (S3-compatible) is the alternative if you prefer a single vendor (§9, D2) |
| Static | `collectstatic` at build time, served by Vercel CDN / WhiteNoise with hashed filenames | Long-term caching |
| Images | `django-imagekit` or Pillow pipeline: WebP/AVIF renditions at 3–4 widths on upload | Today's 1.5 MB hero images drop to about 150 KB |
| Email | `django-anymail[mailgun]` | Keeps the existing Mailgun account |
| Spam | Cloudflare **Turnstile** + honeypot on all public forms | Turnstile works on any host, not only Cloudflare |
| Settings | `django-environ`; single-record site settings with `django-solo` | Phones, emails, address and WhatsApp number become editable in the dashboard |
| Quality | pytest-django, ruff, GitHub Actions CI | |

### 3.2 Vercel and Supabase specifics (pitfalls to design for)

1. **Read-only, ephemeral filesystem:** every upload must go to R2. Never use `MEDIA_ROOT` on disk.
2. **Migrations do not run in the Vercel build.** Run them from a GitHub Action (or manually) against the Supabase **direct/session** connection, before promoting a deployment.
3. **Connection pooling:** use the pooler URL for the app and the direct URL for migrations, as two env vars (`DATABASE_URL` and `DATABASE_URL_DIRECT`).
4. **Supabase Data API exposure:** Django creates tables in `public`, which Supabase's REST API exposes to the anon key by default. **Disable the Data API (or remove `public` from exposed schemas)**, or put Django in a dedicated schema through `search_path`. Otherwise Supabase's security advisor flags RLS-disabled tables, and enquiry data could be readable through the anon key.
5. **Cold starts:** keep dependencies lean. Cache public pages at the CDN with `Cache-Control: s-maxage=300, stale-while-revalidate=86400`, and never cache `/admin`, forms or previews.
6. **Scheduled publishing needs no cron.** Public querysets filter `status=published AND published_at <= now()`.
7. **Secrets** (`SECRET_KEY`, DB URLs, R2 keys, Mailgun key, Turnstile secret) live in Vercel project env vars only.

---

## 4. Data model

```
SiteSettings (singleton)   phones, emails, address, map_embed_url, whatsapp_number, hero copy, social links, firm profile file
PracticeArea               name, slug, icon, summary, body, order, hero_image, is_active
  └─ Service               practice_area FK, name, description, order
Sector                     name, slug, summary, body, icon, order
TeamMember                 name, slug, role, photo, credentials, bio (rich), email, phone, linkedin,
                           practice_areas M2M, order, is_active
Insight                    title, slug, type [Article | Legal Alert | Publication | Case Note | Firm News | Event],
                           excerpt, body (rich, sanitised), key_takeaways (list), hero_image, image_credit,
                           attachment (PDF, optional), authors M2M TeamMember, practice_areas M2M, sectors M2M,
                           tags, status [draft | in_review | scheduled | published | archived], published_at,
                           is_featured, reading_time (computed), seo_title, seo_description, og_image,
                           created_by, updated_by, created_at, updated_at
Enquiry                    name, email, phone, subject, message, practice_area FK?, source page, status
                           [new | in_progress | closed], assigned_to FK User, notes, ip_hash, created_at
ProfileDownload            name, email, phone, organisation, message, created_at (lead capture)
Subscriber                 email, name, status [pending | confirmed | unsubscribed], token, interests M2M PracticeArea
Redirect                   old_path → new_path (for /news-insights and similar)
```

All public content is managed in the dashboard. Nothing remains hardcoded except layout.

---

## 5. Unfold admin dashboard

### 5.1 Branding (same palette)

- `UNFOLD["COLORS"]["primary"]`: a 50–950 OKLCH scale built from the **burgundy** brand hue (≈ hue 25). Buttons and active states read as a vibrant merlot, with the 950 shade matching `#4A0404`.
- `UNFOLD["COLORS"]["base"]`: neutrals tinted toward the **midnight blue** hue (≈ 260). The sidebar and dark mode use midnight blue, not generic grey.
- Gold (`#C5A059`) for chart series, "featured" badges and focus rings through `UNFOLD["STYLES"]` custom CSS.
- Headings in Playfair Display through custom CSS; UI text stays in Unfold's sans for legibility.
- `SITE_LOGO` / `SITE_ICON` / `SITE_FAVICONS` use the firm's logo (light and dark variants), `SITE_TITLE` "Okech K & Co, Dashboard", plus an environment badge (Production / Preview).

### 5.2 Dashboard home (`DASHBOARD_CALLBACK`)

- **KPI cards:** new enquiries (7 days, with change against the prior period), profile downloads (30 days), confirmed subscribers, published insights, drafts awaiting review.
- **Charts:** enquiries and downloads per week (12 weeks); insights published per practice area.
- **Action lists:** latest unassigned enquiries (one-click "Assign to me" / "Mark handled"); drafts in review; scheduled posts with publish dates.
- **Quick actions:** "New Insight", "View site", "Download leads CSV".

### 5.3 Sidebar navigation

`Dashboard` · **Insights** (All, Drafts, Scheduled, Publications) · **Firm** (Practice Areas, Sectors, Team) · **Leads** (Enquiries [badge with new count], Profile Downloads, Subscribers) · **Settings** (Site Settings, Redirects, Users & Groups)

### 5.4 Insight editor

- Unfold **change-form tabs:** *Content* (title, type, excerpt, body, key takeaways, hero image, attachment) · *Classification* (authors, practice areas, sectors, tags) · *Publishing* (status, publish date, featured) · *SEO* (meta, OG image, live search-result preview).
- "Preview" button opens a signed preview URL that renders the real public template for drafts.
- Bulk actions: publish, unpublish, feature, archive. Filters by status, type, practice area and author. Search by title and body.
- Roles: **Partner/Editor** can publish; **Contributor** can draft and submit for review. Uses Django groups and permissions.
- Import/export (CSV) for enquiries and subscribers (Unfold's `django-import-export` integration).

---

## 6. Public site redesign (same theme, more modern)

**Principles:** keep the palette, sharp corners and editorial voice. Modernise with more whitespace, a larger type scale, asymmetric grids, restrained motion (fade/slide on scroll, honouring `prefers-reduced-motion`), real photography treatment (duotone midnight overlays) and consistent components.

### 6.1 Global

- One shared `base.html`: sticky header that condenses on scroll, **mobile menu** (Alpine), "Book a consultation" burgundy CTA, and a gold active-link underline.
- Footer: practice-area links, latest three insights, office details from `SiteSettings`, newsletter form, real Privacy and Terms pages, plus the Advocates' professional-conduct disclaimer.
- WhatsApp button kept (single floating action). **Remove the fake live chat** (§9, D4).
- Accessibility: WCAG 2.2 AA contrast check on gold-on-cream (gold `#C5A059` on cream fails AA for small text; use it only for large eyebrow text or darken to about `oklch(0.60 0.12 85)` for small text), visible focus states, skip link, semantic headings (today pages have multiple `<h1>`).

### 6.2 Pages

| Page | URL | Key changes |
|---|---|---|
| Home | `/` | Split hero (headline + founder-quality photo), trust strip (years, matters, sectors), practice-area tiles, founder's message (properly paragraphed), **latest Insights row**, sectors band, CTA |
| Practice areas | `/practice-areas/`, `/practice-areas/<slug>/` | Data-driven index plus a **detail page per department** (services, related team, related insights, CTA) |
| Sectors | `/sectors/<slug>/` | Fixes the dead "View All Sectors" button |
| Team | `/team/`, `/team/<slug>/` | Real photos, profile pages (shareable, SEO) instead of modals, the author's insights listed |
| Insights | `/insights/` … | See §7 |
| Contact | `/contact/` | **Real form** → `Enquiry` + email to the firm + auto-acknowledgement; correct map; office hours |
| Firm profile | modal on any page | Lead form → `ProfileDownload` → time-limited **presigned R2 URL** (actually gated) |
| Legal | `/privacy/`, `/terms/`, `/disclaimer/` | Kenya Data Protection Act 2019-aligned privacy notice (consent on forms) |
| Careers | `/careers/` (optional) | Fixes "View Careers"; may stay a simple CMS page |

---

## 7. Insights section (centrepiece)

### 7.1 Index `/insights/`

- **Editorial masthead:** "Insights" in Playfair, gold eyebrow, one-line positioning statement.
- **Lead story block:** a large featured insight (image with midnight duotone, headline, excerpt, author avatar, date, reading time) beside **two secondary stories** stacked, in a magazine front-page layout.
- **Type tabs:** All · Articles · Legal Alerts · Publications · Case Notes · Firm News. Filter chips for practice area and sector, plus search. All are **HTMX-swapped** without a full reload and reflected in the URL, so they can be shared and indexed.
- **"Legal Alerts" ribbon:** time-sensitive updates (for example a new Finance Act or a court ruling) in a compact burgundy-accented list.
- **Publications shelf:** PDF publications shown as cover cards with "Download PDF".
- Card grid with paginated "Load more"; an empty state for each filter.
- Newsletter panel with interest selection by practice area.
- Topic landing pages: `/insights/topic/<practice-area>/`, `/insights/author/<team-member>/`.

### 7.2 Detail `/insights/<slug>/`

- Hero: type badge, title, excerpt, authors (linked to profiles), published and updated dates, reading time.
- Body with a comfortable reading width (about 68 characters) in **Lora**, a **drop cap** on the first paragraph (from the original brief), Playfair subheads, burgundy left-rule pull quotes and gold rules.
- **Sticky table of contents** generated from the `h2` headings (desktop) and a **reading-progress bar**.
- **Key takeaways** panel (gold-bordered) at the top for busy readers.
- PDF download (when an attachment exists), "Cite this" (copy formatted citation), share (LinkedIn, X, WhatsApp, email, copy link).
- Author card with "Contact the author" → pre-filled enquiry. Related insights (same practice area). Standard "not legal advice" disclaimer.
- **SEO:** `Article` JSON-LD, Open Graph and Twitter cards, canonical URL, `sitemap.xml`, **RSS/Atom feed** (`/insights/feed/`), print stylesheet.

---

## 8. Delivery plan

| Phase | Deliverable | Est. |
|---|---|---|
| 0. Decisions & content | Answers to §9; confirmed contact details, team bios and photos, and the final profile PDF | 1–2 d |
| 1. Foundation | Django project (`config/`, apps `core`, `firm`, `insights`, `leads`), env settings, Supabase and R2 wiring, Vercel deploy of a "hello" page, CI (ruff and pytest), migration workflow | 2 d |
| 2. Design system | Tailwind v4 config with the exact tokens, self-hosted fonts, base layout, header and mobile menu, footer, component partials, motion utilities | 2–3 d |
| 3. Models & Unfold | Models from §4, admin classes, Unfold theme, sidebar, dashboard KPIs and charts, roles, preview | 3–4 d |
| 4. Core pages | Home, Practice Areas (+detail), Sectors, Team (+detail), Contact (real), profile gate, legal pages; content migrated from the JSX via a data migration or fixture | 3–4 d |
| 5. Insights | Index, filters (HTMX), detail, TOC and progress, feeds, sitemap, JSON-LD, newsletter double opt-in; seed the five existing articles | 3–4 d |
| 6. Hardening & launch | Image renditions, caching headers, Lighthouse, a11y audit, security headers, 301s (`/news-insights` → `/insights/`), DNS cutover from Cloudflare to Vercel, retire the Worker | 2 d |

**Total: about 3–4 weeks** for one developer, including content entry.

**Repo approach:** build the Django project in this repository on the working branch. Move the React app to `legacy/` until cutover, then delete it, along with the 300 `Zone.Identifier` files, the unused PDFs and the Manus scaffolding.

---

## 9. Decisions needed

| # | Question | Recommendation |
|---|---|---|
| D1 | Fonts: keep what renders today (Georgia + system sans) or adopt the intended Playfair Display + Lora? | **Adopt Playfair + Lora** (with Inter for UI); it is the brief and reads as more premium |
| D2 | Media storage: Cloudflare R2 or Supabase Storage? | **R2** (zero egress, existing Cloudflare account); Supabase Storage is fine if you want one vendor |
| D3 | Gate the firm-profile PDF behind the lead form for real? | **Yes**, through a private bucket and presigned links |
| D4 | Live chat widget: remove, or integrate a real service (e.g. Tawk.to / Crisp)? | **Remove**; keep WhatsApp as the instant channel |
| D5 | Canonical domain and email addresses (§2.4) | Needed from the firm |
| D6 | Newsletter: send from Django (Mailgun) or hand subscribers to Mailchimp/Brevo? | Collect in Django and export/sync; campaign sending in a dedicated tool |
| D7 | Who publishes Insights (roles), and is review before publish required? | Partner approves; contributors draft |

---

### Confirmed (17 Dec 2026)

All recommendations above are accepted. Canonical domain **okechk.co.ke**. Office address: *Pamstech House, 5th Floor, Along Woodvale Groove, Westlands, P.O. Box 2196-00606, Sarit Centre, Nairobi* (editable in **Site settings**).

## 10. Status

| Phase | Status |
|---|---|
| 1. Foundation | **Done in code**: Django 5.2 + Unfold, env settings, Supabase/R2/Mailgun wiring, Supabase API lockdown, health check, CI, migrate workflow, holding page. Cloud accounts still to be connected (see `docs/DEPLOYMENT.md`). |
| 2. Design system | **Done in code**: Tailwind v4 (standalone CLI) with the exact brand tokens, self-hosted Playfair Display / Lora / Inter, base layout with sticky header, accessible mobile menu, footer, WhatsApp button, branded 404/500, component partials (section heading, page hero, feature, practice/insight cards, CTA band, form fields, article prose), scroll-reveal motion with reduced-motion support. Gallery at `/styleguide/`. |
| 3. Content model and dashboard | **Done in code**: practice areas (with services), sectors, team, insights (types, workflow, scheduling, key takeaways, PDF attachments, SEO fields, reading time), tags, enquiries, profile downloads, subscribers, redirects. Unfold admin with tabbed editors, sanitised rich text, drag ordering, filters, bulk and row actions, CSV/Excel export and subscriber import. Roles: Editors, Contributors (draft and submit for review only), Client care (leads only). Signed 7-day preview links for drafts. Dashboard with KPIs, 12-week activity chart, insights by practice area, and work queues (unassigned enquiries, awaiting review, scheduled). |
| 4. Public site and lead capture | **Done in code**: content from the old site moved into the database by a data migration (4 practice areas with 14 services, 7 sectors, the founder's profile, home-page copy). Pages: home (hero, highlights, who we are, practice areas, values, founder's message, sectors, latest insights, firm profile and call to action), practice areas and detail (services accordion, enquiry card, key contacts, related insights), sectors and detail, team and profile, a basic insights list, and editable legal pages (privacy, terms, disclaimer, careers). A working contact form that saves the enquiry and emails the firm and the visitor. The firm profile is behind a short form and a signed 7-day download link (redirects to a 10-minute signed R2 link). Spam protection: honeypot, signed time check and 5 per hour per IP (stored hashed). Consent is recorded on every form. Sitemap, robots.txt, JSON-LD (LegalService, Person) and a 301 from `/news-insights`. |
| 5. Insights | **Done in code**: magazine-style index (lead story, two secondary stories, legal-alerts ribbon, publications shelf, latest-insights grid) with type tabs, practice-area and sector filters and search, swapped in place with htmx (shareable URLs, "Load more", works without JavaScript). Topic pages `/insights/topic/<practice-area>/` and author pages `/insights/author/<team-member>/`. Article page with contents list from the headings, reading-progress bar, drop cap, pull quotes, key takeaways, share (LinkedIn, X, WhatsApp, email, copy link), "Cite this" (OSCOLA), print stylesheet, author card with "Contact the author", related insights and a not-legal-advice note. `Article` / `NewsArticle` JSON-LD and article meta tags. RSS (`/insights/feed/`) and Atom (`/insights/feed/atom/`) feeds. Newsletter double opt-in: sign-up with topic choice and consent, 7-day confirmation link (confirmed with a button press, so mail scanners cannot confirm), unsubscribe page; the form never reveals whether an address is subscribed. The five article teasers from the old site were loaded as drafts here and removed in Phase 6. |
| 6. Hardening | **Done in code** (domain cutover on hold, at the firm's request): the five old draft articles are removed (a migration deletes them only if still untouched drafts, plus their unused tags). Security headers on every page: a Content Security Policy with a per-request nonce, `frame-ancestors 'none'`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, HSTS, nosniff and a strict referrer policy; the admin keeps Django's defaults. Uploaded images are converted to WebP, rotated upright and scaled down (heroes 2,400 px with an 800 px card copy, portraits 1,200 px); `make_thumbnails` backfills card copies. Pages use `srcset`, lazy loading and `fetchpriority` for the main image; the body font is preloaded. Hashed static files are cached for a year by browsers and Vercel's CDN. Accessibility fixes from an axe audit: contrast of the practice-area numbers, heading order on the team, topic and author pages, and the contact details list. |

### Phase 6 results

Measured locally against the production settings (no CDN), Lighthouse 12:

| Page | Mobile (perf / a11y / best practice / SEO) | Desktop |
|---|---|---|
| Home | 95 / 100 / 100 / 100 | 100 / 100 / 100 / 100 |
| Insights | 96 / 100 / 96* / 100 | 100 / 100 / 96* / 100 |
| Article | 95 / 100 / 96* / 100 | 100 / 100 / 96* / 100 |
| Practice area | 97 / 100 / 100 / 100 | 100 / 100 / 100 / 100 |
| Contact | 98 / 100 / 100 / 100 | 100 / 100 / 100 / 100 |
| Team | 98 / 100 / 100 / 100 | 100 / 100 / 100 / 100 |

\* Only because local test images are not served without R2; not an issue on Vercel.
Layout shift is 0 on every page. axe-core finds no violations on 19 pages (desktop and
mobile), including the open mobile menu, the firm-profile dialog, form errors and an empty
insights search. Keyboard: the skip link is the first stop, the dialog traps and returns
focus, and the insight type tabs work with the arrow keys.

The policy allows `'unsafe-eval'` for scripts because Alpine.js needs it; all scripts are
still limited to this site's own files, and inline scripts need the nonce.

### Phase 5 content decisions to confirm

- **The five old articles** were removed in Phase 6, as requested. New insights are written under **Insights**.
- **Newsletter sending** stays in a dedicated tool (decision D6). Export confirmed subscribers from **Subscribers**; the export includes each person's topics.

### Phase 4 content decisions to confirm

- **Founder credentials**: the Team-page version, "LL.M (UoN), LL.B (UoN), Dip. Law (KSL), CPS (K)". The old about page omitted CPS (K).
- **Founder email**: left blank. The old site used an address on another domain.
- **Map**: now a search for the Westlands address. The old embed pointed to Upper Hill. An exact embed can be pasted in Site settings.
- **Legal pages**: privacy (aligned with the Data Protection Act 2019), terms, disclaimer and careers are drafts the firm must review before launch. Edit them under **Pages**.
- **Founder portrait**: served from the bundled image until a photo is uploaded on his profile.
- **Firm profile PDF**: must be uploaded in Site settings. Requests made before that are saved, and the visitor is told the firm will send it, so staff should follow them up from the dashboard.

## 11. Next step (original)

When the §9 decisions are confirmed, start Phase 1: scaffold the Django project and wire Supabase, R2 and Vercel, so a preview URL exists from day one and each later phase deploys to it.
