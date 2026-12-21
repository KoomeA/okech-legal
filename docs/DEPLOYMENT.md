# Deployment runbook (first-time setup)

## Keeping the live site safe

- The live site is the **Cloudflare Worker `okech-legal`**, deployed by Workers Builds from the
  **`master`** branch only. All new work happens on `claude/vibrant-carson-0a52l2`; nothing
  reaches `master` until the cutover in Phase 6.
- Cloudflare also runs *preview* builds for other branches. They fail on the new branch (it has
  no `package.json`), which is harmless: previews never replace the production Worker. To stop
  the red checks, exclude the branch under **Workers → okech-legal → Settings → Builds**.
- Vercel project **`okech-legal`** (team LegalOs) is set to skip builds of `master` (Ignored Build
  Step), so it only deploys the new branch as a preview until cutover. At cutover, remove that
  rule and merge to `master`.

Order matters: database → storage → email → Vercel → migrate → domain.

## 1. Supabase (database)

1. Create a project in **eu-central-1 (Frankfurt)**, the same region as the Vercel functions
   (`fra1`); a different region adds latency to every page. Save the database password in a password manager.
2. **Connect → Connection string**, copy two URLs:
   - **Transaction pooler** (port **6543**) → Vercel env `DATABASE_URL`
   - **Session pooler** (port **5432**) or direct connection → GitHub secret `DATABASE_URL_DIRECT`
3. Optional hardening: **Project Settings → Data API** → turn it off (Django never uses it).
   Even if left on, every migrate revokes `anon`/`authenticated` access and enables RLS.

## 2. Cloudflare R2 (media)

1. Create two buckets: `okechk-media` (public) and `okechk-private` (private).
2. On `okechk-media`: **Settings → Custom domains** → add `media.okechk.co.ke`.
3. **R2 → Manage API tokens** → create a token with *Object Read & Write* on both buckets.
   Note the Account ID, Access Key ID and Secret Access Key.

## 3. Mailgun (email)

Use the existing account. Sending domain `mg.okechk.co.ke` (verify DNS records), API key
→ `MAILGUN_API_KEY`. If the domain is in the EU region also set
`MAILGUN_API_URL=https://api.eu.mailgun.net/v3`.

The contact form and the firm-profile form send email. Without `MAILGUN_API_KEY`, mail is
only written to the logs, but submissions are still saved and appear in the dashboard.
Set `NOTIFY_EMAILS` (comma-separated) to choose who is told about new enquiries; the
default is `litigation@okechk.co.ke`.

## 4. Vercel (hosting)

Already created: project `okech-legal`, framework Django, region `fra1` (Frankfurt), linked
to `KoomeA/okech-legal`, with `DJANGO_SECRET_KEY`, `NOTIFY_EMAILS` and `DJANGO_STYLEGUIDE_PUBLIC=true` set (the last one
shows `/styleguide/` on the login-protected deployments; **remove it at cutover**). Still to add
(Production and Preview):

| Name | Value |
|---|---|
| `DATABASE_URL` | Supabase transaction pooler URL (port 6543) |
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | from step 2 |
| `R2_PUBLIC_BUCKET`, `R2_PRIVATE_BUCKET` | bucket names (defaults `okechk-media`, `okechk-private`) |
| `R2_PUBLIC_DOMAIN` | the public bucket's host, e.g. `media.okechk.co.ke` or `pub-….r2.dev` (a pasted `https://` URL also works) |
| `MAILGUN_API_KEY`, `MAILGUN_DOMAIN` | from step 3 |
| `NOTIFY_EMAILS` | comma-separated inboxes for enquiry alerts, e.g. `litigation@okechk.co.ke` |

## 5. GitHub (migrations)

1. **Settings → Environments → New environment** `production` (optionally add required reviewers).
2. Add secret `DATABASE_URL_DIRECT` (session pooler URL) to that environment.
3. **Actions → Migrate database → Run workflow**.
4. Create the first admin user from your machine (one-off):

```bash
DATABASE_URL='<session pooler URL>' uv run python manage.py createsuperuser
```

## 6. Verify

- `https://<deployment>.vercel.app/healthz/` → `{"status": "ok", "database": "postgresql"}`
- `/admin/` → log in, open **Site settings**, fill in the firm details and save.
- Upload the firm profile PDF under **Site settings → Firm profile**. It is stored in the
  private R2 bucket and is only handed out through the download form: visitors get a
  link that works for 7 days, which hands them a 10-minute signed R2 link.
- Review the draft legal pages under **Pages** (privacy, terms, disclaimer, careers)
  before launch.
- Send a test enquiry from `/contact/` and check that both emails arrive.
- Sign up at `/newsletter/` with your own address, confirm from the email, and check that
  the subscriber shows as **Confirmed** in the dashboard.
- Publish a first insight and check `/insights/feed/`.
- Images uploaded in the dashboard are converted to WebP and resized when saved. If images
  were uploaded before Phase 6, create their card-sized copies once:
  `DATABASE_URL='<session pooler URL>' uv run python manage.py make_thumbnails`
- The Content Security Policy only allows images from this site and `R2_PUBLIC_DOMAIN`
  (default `media.okechk.co.ke`). If media is served from another domain, set that variable.

## 6a. Staff accounts and roles

Each migration creates three groups and keeps their permissions up to date (it only ever
adds permissions, so anything you grant by hand is kept):

| Group | Can do |
|---|---|
| **Editors** | Everything on content, leads and redirects; publish, schedule and archive insights; edit site settings |
| **Contributors** | Write insights and submit them for review; cannot publish or edit live insights; no access to leads |
| **Client care** | Work enquiries, profile downloads and subscribers (assign, close, export) |

To add someone: **Settings → Users → Add**, tick **Staff status**, then add them to one
group. Keep **Superuser status** for one or two people only.
- Static files load (fonts, images and admin styles).

## 7. Domain cutover (on hold until the firm says go)

Only after the new site is complete: add `okechk.co.ke` and `www.okechk.co.ke` in Vercel →
update DNS at Cloudflare as Vercel instructs → keep the old Worker until DNS has switched
→ delete it and `legacy/`.
