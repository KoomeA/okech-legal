# Okech K & Co Advocates — website & dashboard

Django 5.2 site with an [Unfold](https://unfoldadmin.com) admin dashboard, deployed on
Vercel with Supabase Postgres and Cloudflare R2 for media. The plan and design
decisions are in [`docs/IMPLEMENTATION_REPORT.md`](docs/IMPLEMENTATION_REPORT.md);
first-time cloud setup is in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

The previous React/Cloudflare site lives in `legacy/` for reference until cutover.

## Layout

```
config/      settings (all env-driven), urls, wsgi (Vercel entrypoint)
core/        site-wide pieces: SiteSettings, Pages (legal, careers), Redirects, roles,
             dashboard data, home page, sitemap, rich-text and upload helpers,
             image optimisation (images.py, make_thumbnails), security headers
             and CSP (middleware.py), static CDN headers (static_headers.py),
             health check, Supabase lockdown, content seed migration
firm/        practice areas (+ services), sectors, team; their public pages
insights/    articles, alerts, publications; workflow, signed draft previews;
             index with htmx filters, topic/author pages, article page, RSS/Atom
leads/       enquiries, profile downloads, subscribers (export / import);
             contact form, firm-profile gate, newsletter double opt-in,
             spam checks, notification emails
templates/   base layout, partials, components, icons; admin/index.html (dashboard)
assets/css/  Tailwind v4 source (site.css): brand tokens, fonts, components
static/      fonts, images, vendored Alpine.js, site.js, admin/okech.css;
             Tailwind writes css/site.css here
scripts/     build_assets.py (Tailwind build + collectstatic; Vercel build command)
tests/       pytest suite
```

## Local development

Requires [uv](https://docs.astral.sh/uv/) (Python 3.13 is installed automatically).

```bash
cp .env.example .env.local      # then set DJANGO_SECRET_KEY to any random string
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py tailwind runserver   # Django + Tailwind watcher together
```

The first Tailwind command downloads the standalone Tailwind CLI (no Node needed) into
`~/.cache/tailwindcss`. `static/css/site.css` is a build output and is not committed.

- Site: http://localhost:8000 · Dashboard: http://localhost:8000/admin/ · Health: http://localhost:8000/healthz/
- Design system (all components): http://localhost:8000/styleguide/ (DEBUG, staff, or `DJANGO_STYLEGUIDE_PUBLIC=true`)
- Without `DATABASE_URL` the app uses SQLite; without R2 keys uploads go to `media/`;
  without a Mailgun key emails print to the console.

## Checks

```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
DJANGO_DEBUG=false uv run python manage.py check --deploy
```

CI (`.github/workflows/ci.yml`) runs all of these against Postgres 16 on every push.

## Deploying

- **Vercel** builds from `pyproject.toml`: entrypoint `config.wsgi:application`, build step
  `scripts/build_assets.py` (Tailwind build, then `collectstatic`). WhiteNoise serves the hashed static files.
- **Migrations never run in the Vercel build.** They run from the *Migrate database*
  GitHub Action (manually, or automatically when migrations change on `master`).
- After every migrate, `core/supabase.py` revokes Supabase's `anon`/`authenticated`
  access to Django's tables and enables RLS, so the Supabase REST API cannot expose them.
