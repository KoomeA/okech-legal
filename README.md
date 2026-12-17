# Okech K & Co Advocates — website & dashboard

Django 5.2 site with an [Unfold](https://unfoldadmin.com) admin dashboard, deployed on
Vercel with Supabase Postgres and Cloudflare R2 for media. The plan and design
decisions are in [`docs/IMPLEMENTATION_REPORT.md`](docs/IMPLEMENTATION_REPORT.md);
first-time cloud setup is in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

The previous React/Cloudflare site lives in `legacy/` for reference until cutover.

## Layout

```
config/      settings (all env-driven), urls, wsgi (Vercel entrypoint)
core/        site-wide pieces: SiteSettings, health check, Supabase lockdown
firm/        practice areas, sectors, team            (models: Phase 3)
insights/    articles, alerts, publications           (models: Phase 3)
leads/       enquiries, profile downloads, subscribers (models: Phase 3)
templates/   project templates
static/      source static files (collected to staticfiles/ at build)
tests/       pytest suite
```

## Local development

Requires [uv](https://docs.astral.sh/uv/) (Python 3.13 is installed automatically).

```bash
cp .env.example .env.local      # then set DJANGO_SECRET_KEY to any random string
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

- Site: http://localhost:8000 · Dashboard: http://localhost:8000/admin/ · Health: http://localhost:8000/healthz/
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
  `collectstatic`. WhiteNoise serves the hashed static files.
- **Migrations never run in the Vercel build.** They run from the *Migrate database*
  GitHub Action (manually, or automatically when migrations change on `master`).
- After every migrate, `core/supabase.py` revokes Supabase's `anon`/`authenticated`
  access to Django's tables and enables RLS, so the Supabase REST API cannot expose them.
