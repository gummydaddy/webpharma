# WebPharma — Deployment Guide

This guide deploys the WebPharma platform as two separate pieces:

- **Backend:** Django + Django REST Framework on **Render** (PostgreSQL, Redis, optional Celery worker).
- **Frontend:** Next.js on **Cloudflare** (Pages or Workers, explained below).

The backend owns the database and all business logic. The frontend only calls the backend API.

---

## Read this first: Cloudflare Pages vs. this frontend

**Cloudflare Pages is a static host.** It can run a Next.js app only when the app is built as a static export (`output: "export"`).

The current frontend contains server-side features:

- `frontend/src/app/(public)/store/[slug]/page.tsx` renders on the server and calls the backend.
- `frontend/src/app/api/proxy/[...path]/route.ts` and `frontend/src/app/api/auth/*/route.ts` are server route handlers. They set httpOnly cookies and proxy requests.

Those cannot run in a pure static Pages build. You have three practical choices:

1. **Recommended for the current code: Cloudflare Workers + vinext.** This keeps server rendering, route handlers, and httpOnly cookies working. See section 5.2.
2. **Cloudflare Pages (static export).** Possible only after refactoring the frontend to remove server components/route handlers. See section 5.3. This is a significant change and weakens the current cookie/proxy design, so it is not recommended for production as-is.
3. **Vercel.** The natural host for a Next.js App Router app with SSR and route handlers. Use this if you want the least friction and do not need Cloudflare specifically.

The rest of this guide follows your request: backend on Render, frontend on Cloudflare. Section 5.2 is the path that fits the current code; section 5.3 is the Pages example you asked for.

---

## 1. Architecture and deployment topology

```text
Browser
  |
  | HTTPS
  v
Cloudflare (Pages/Workers)  -->  Render Web Service (Django/DRF)
  |                                   |  |
  | /api/proxy/* or direct API         |  |--> PostgreSQL (managed)
  v                                   |  |--> Redis (Celery broker/results)
Render Web Service                    |  |--> S3/R2 (private documents, public images)
  |                                   |
  +--> Celery worker/beat (Render) ----+
  |
  +--> Razorpay webhooks --> Render Web Service
```

The frontend should never connect directly to PostgreSQL or hold backend secrets. Only `NEXT_PUBLIC_*` values are allowed in browser code; they are public by design.

### Repository layout

```text
.
├── backend/          Django project, apps, requirements, Dockerfile
├── frontend/         Next.js App Router app
├── docs/             Architecture and implementation notes
├── docker-compose.yml
├── docker-compose.prod.yml
└── .env.example
```

---

## 2. Prerequisites

- A GitHub repository containing `backend/` and `frontend/`.
- Render account: <https://dashboard.render.com>
- Cloudflare account: <https://dash.cloudflare.com>
- Python 3.12 locally (for pre-deploy checks), Node 22 locally, PostgreSQL and Redis if running locally.
- Production secrets generated separately (never copied from `.env.example` or committed to Git).

Useful secret generation command:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Do not commit `.env`. Add it to `.gitignore` if it is not already ignored.

---

## 3. Local quick start (before deploying)

### Option A: Docker

From the repository root:

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000/api/v1/`
- API docs: `http://localhost:8000/api/docs/`
- Health: `http://localhost:8000/api/v1/health/`

### Option B: Local processes

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/development.txt
cp ../.env.example .env
python manage.py migrate
python manage.py seed_initial_data
python manage.py runserver
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` and `INTERNAL_API_URL=http://localhost:8000/api/v1` in the frontend environment when using the proxy pattern.

The Docker Compose setup is the quickest way to test the full stack before touching Render or Cloudflare.

---

## 4. Deploy the backend on Render

### 4.1 Create a PostgreSQL database

1. In Render, create a **PostgreSQL** instance.
2. Choose a region close to your users (for example, Mumbai/Singapore if available in your plan; otherwise the nearest region).
3. Note the **Internal Database URL**. Do not use the external URL from the Django application; use the internal connection for lower latency and private networking.
4. The URL looks like:

```text
postgresql://USER:PASSWORD@HOST:PORT/DBNAME
```

5. Create a second database only if you need separate staging/production databases. For a pilot, one database is enough.

The current Django settings read `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`. If you prefer to use a single `DATABASE_URL`, either parse it into those variables or add `dj-database-url` and a `DATABASE_URL` setting. The steps below use the existing variables.

Parse the internal URL with:

```bash
python - <<'PY'
from urllib.parse import urlparse
url = "postgresql://USER:PASSWORD@HOST:PORT/DBNAME"
p = urlparse(url)
print("USER=", p.username)
print("PASSWORD=", p.password)
print("HOST=", p.hostname)
print("PORT=", p.port or 5432)
print("DB=", p.path.lstrip("/"))
PY
```

Replace the placeholder URL with the real internal URL, then use those values in section 4.4.

### 4.2 Create Redis

Redis is used by Celery for the broker and result backend. Create a Render **Redis**/Key Value instance in the same region as the web service. Copy its connection URL.

Set:

- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`

to the same Redis URL (or use separate logical database numbers if your provider supports them). If Celery is not used yet, you still need Redis if any queued task is triggered; the code is configured for Celery from the start.

### 4.3 Create the Render web service

1. Render dashboard → **New +** → **Web Service**.
2. Connect the GitHub repository.
3. Set **Root Directory** to `backend` if the repository root contains both `backend/` and `frontend/`.
4. Runtime: **Python 3.12**.
5. Build command:

```bash
pip install -r requirements/production.txt && python manage.py collectstatic --noinput
```

6. Start command:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 2 --timeout 60 --max-requests 1000 --max-requests-jitter 100 --access-logfile - --error-logfile -
```

Use 2–3 workers on small instances. More workers mean more PostgreSQL connections; see section 10.

7. Health check path: `/api/v1/health/`.
8. Environment: add the variables in section 4.4.
9. Deploy.

> The included `backend/Dockerfile` is not production-ready: it installs `requirements/development.txt` and starts `runserver`. Use the native Python build above, or replace the Dockerfile with the production version in Appendix A.

### 4.4 Backend environment variables

Add these in Render → your service → **Environment**. Values are secrets except where noted.

```bash
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<generated-64-char-secret>
DJANGO_ALLOWED_HOSTS=webpharma-api.onrender.com,api.example.com

POSTGRES_DB=<database-name>
POSTGRES_USER=<database-user>
POSTGRES_PASSWORD=<database-password>
POSTGRES_HOST=<internal-host>
POSTGRES_PORT=5432

REDIS_URL=<redis-url>
CELERY_BROKER_URL=<redis-url>
CELERY_RESULT_BACKEND=<redis-url>

CORS_ALLOWED_ORIGINS=https://pharma.example.com,https://webpharma.pages.dev

JWT_ACCESS_MINUTES=30
JWT_REFRESH_DAYS=7

STORAGE_PUBLIC_BUCKET=<public-bucket-name>
STORAGE_PRIVATE_BUCKET=<private-bucket-name>
STORAGE_ENDPOINT_URL=https://<account-id>.r2.cloudflarestorage.com
STORAGE_ACCESS_KEY_ID=<r2-or-s3-key>
STORAGE_SECRET_ACCESS_KEY=<r2-or-s3-secret>
STORAGE_REGION=auto
SIGNED_URL_EXPIRY_SECONDS=300

RAZORPAY_KEY_ID=<key-id>
RAZORPAY_KEY_SECRET=<secret>
RAZORPAY_WEBHOOK_SECRET=<webhook-secret>

SENTRY_DSN=<optional-sentry-dsn>
SECURE_SSL_REDIRECT=true
```

Notes:

- `DJANGO_ALLOWED_HOSTS` must include the Render hostname and any custom backend domain. Do not include `https://` or paths.
- `CORS_ALLOWED_ORIGINS` must contain exact frontend origins, no trailing slash. The current frontend normally calls the backend through its own `/api/proxy` route, so CORS is not the main browser path, but direct API clients and the public store server-side fetch may need it.
- If you use a custom backend domain, add it to both `DJANGO_ALLOWED_HOSTS` and any CORS origins.
- `STORAGE_*` must be configured before uploading documents. If these are empty, files are written to local storage, which is ephemeral on Render and will be lost on redeploy. For a pharmacy pilot with licences and identity documents, configure Cloudflare R2 or AWS S3.
- `RAZORPAY_WEBHOOK_SECRET` must match the webhook configured in Razorpay.
- `SECURE_SSL_REDIRECT` is on in production settings. Render terminates TLS and forwards `X-Forwarded-Proto`; the production settings already trust that header. If Render's HTTP health checker receives a 301, use the HTTPS health URL or temporarily disable the redirect for the health check only.

### 4.5 Static files and Django admin

The repository does not currently include WhiteNoise, so Django admin CSS/JS will not be served correctly in production without it. Add WhiteNoise before launch.

1. Add to `backend/requirements/base.txt`:

```text
whitenoise>=6.8,<7.0
```

2. In `backend/config/settings/base.py`, add WhiteNoise directly after `SecurityMiddleware` in `MIDDLEWARE`:

```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # ... existing middleware
]
```

3. In the same settings file, add a static files storage. For a simple, reliable setup:

```python
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
```

If the application already uses S3/R2 for media, keep the media/default storage configuration you use and only override `staticfiles` unless you have intentionally configured both through the same backend.

4. Commit the dependency and settings changes, then redeploy. The Render build command in section 4.3 runs `collectstatic`.

If you do not need Django admin, you can skip WhiteNoise for the API-only surface, but the admin is part of the current codebase and is useful for compliance verification.

### 4.6 Run migrations, seed data, and create an administrator

After the first successful deploy, open Render → service → **Shell** and run:

```bash
python manage.py migrate --noinput
python manage.py seed_initial_data
python manage.py createsuperuser
```

- `migrate` applies schema changes.
- `seed_initial_data` is idempotent: states, compliance templates, tax categories, subscription plans, and pilot catalogue data. Run it once, or again after adding reference data.
- `createsuperuser` creates the platform admin. Use a strong password and a verified business email.

If Render's pre-deploy command is available on your plan, set it to:

```bash
python manage.py migrate --noinput
```

This runs before each deployment. Keep the shell commands for the first deploy and for recovery.

Check that migrations completed without errors before creating the superuser.

### 4.7 Celery worker and scheduler

The web service should not run background workers. Create separate Render services:

**Celery worker** → **Background Worker**

- Root directory: `backend`
- Build command: same install command as the web service (or use a Docker image with the same dependencies).
- Start command:

```bash
celery -A config.celery worker --loglevel=info --concurrency=2
```

- Environment: the same variables as the web service, especially `DJANGO_SETTINGS_MODULE`, `DJANGO_SECRET_KEY`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, database variables, and storage/payment secrets.

**Celery Beat** → **Background Worker** (only if you need scheduled tasks)

- Start command:

```bash
celery -A config.celery beat --loglevel=info --schedule /tmp/celerybeat-schedule
```

Run only one Beat instance. Multiple Beat instances can schedule duplicate tasks. If your plan does not offer a persistent background worker, use a scheduled job that enqueues tasks or move scheduling to a dedicated scheduler.

Celery tasks include catalogue processing, document OCR/expiry alerts, notifications, imports, and reconciliation. Without a worker, API requests may succeed but queued work will sit in Redis.

### 4.8 Custom domain, health, and payment webhook

1. Render → **Settings** → **Custom Domains** → add `api.example.com`. Follow the DNS instructions shown by Render. TLS is managed by Render.
2. Update backend environment variables:
   - `DJANGO_ALLOWED_HOSTS` to include `api.example.com`.
   - `CORS_ALLOWED_ORIGINS` to include the final frontend origin.
3. Redeploy after environment changes.
4. Health check:

```bash
curl -i https://api.example.com/api/v1/health/
```

Expected HTTP 200 with a JSON status payload.

5. Razorpay webhook URL:

```text
https://api.example.com/api/v1/webhooks/payment-provider/
```

Configure this URL and the matching webhook secret in Razorpay. The backend must verify signatures and reject duplicate event IDs. Do not activate a subscription from a browser redirect; the webhook is the source of truth.

6. The Django admin is served by the backend at:

```text
https://api.example.com/admin/
```

Not by the frontend.

### 4.9 If you prefer Docker on Render

Render supports a Docker runtime. If you use it:

- Dockerfile directory: `backend`
- Dockerfile: `Dockerfile`
- Build/start: Render builds the image and runs the container `CMD`.

Replace the current Dockerfile with a production version such as Appendix A. The current one installs development dependencies and uses `runserver`, which is not suitable for production.

---

## 5. Deploy the frontend on Cloudflare

### 5.1 Important: choose the right Cloudflare product

| Product | Fits this app? | Why |
|---|---|---|
| Cloudflare Workers + vinext | Yes, recommended | Runs Next.js SSR, route handlers, RSC, and server actions on Cloudflare |
| Cloudflare Pages static | Only after refactor | Pages is static; current app uses SSR/route handlers |
| Vercel | Yes | Native Next.js hosting with minimal changes |

Use 5.2 for the current code. Use 5.3 only if you specifically want Pages and are prepared to refactor.

### 5.2 Recommended: Cloudflare Workers + vinext

This path keeps the existing `app/api` route handlers and the server-rendered public store page working.

1. From `frontend/`:

```bash
npx vinext check
```

Review the compatibility report. vinext is a newer path; check the compatibility dashboard for any Next.js features you use.

2. Initialize the Cloudflare Workers integration:

```bash
npx vinext init
```

Choose Cloudflare Workers when prompted. This adds the required build configuration, scripts, and Cloudflare configuration. Commit the generated changes.

3. Set environment variables in Cloudflare → Workers & Pages → your project → **Settings** → **Environment variables** (build and production/runtime as appropriate):

```bash
NEXT_PUBLIC_API_URL=https://webpharma-api.onrender.com/api/v1
INTERNAL_API_URL=https://webpharma-api.onrender.com/api/v1
```

Use your real backend URL. `NEXT_PUBLIC_*` values are embedded in the browser bundle at build time, so changing them requires a rebuild/redeploy. `INTERNAL_API_URL` is used by server-side code and can point to the same public HTTPS URL.

4. Test the build locally:

```bash
npm run build:vinext
```

5. Deploy:

```bash
npx @vinext/cloudflare deploy
```

For CI, connect the repository to Cloudflare Workers and use the build command generated by `vinext init` (commonly `npm run build:vinext`). Use the output directory and configuration generated in the project; do not guess them if the generated config differs.

6. Add a custom domain in the Cloudflare Workers/Pages dashboard. If DNS is on Cloudflare, add the domain and follow the prompts. If DNS is elsewhere, use the DNS target shown in the dashboard.

7. Verify the login flow and a server-rendered page such as `/store/<slug>`.

Notes:

- Keep `NEXT_PUBLIC_API_URL` and backend secrets separate. The frontend must not contain `DJANGO_SECRET_KEY`, database passwords, Razorpay secrets, or storage secrets.
- The frontend uses httpOnly cookies set by its own route handlers. Keep the frontend on a single domain (for example `www.example.com` or `example.com`, not both randomly) so cookies behave predictably. If you use both apex and `www`, decide on one canonical host and redirect the other.
- If vinext has a compatibility gap for a route, fall back to OpenNext or Vercel rather than disabling the feature silently.

### 5.3 Cloudflare Pages static export (the Pages example)

This section is for a **static** Next.js export. The current frontend is not static, so read the blockers first.

#### Blockers in the current codebase

- `frontend/src/app/api/proxy/[...path]/route.ts` and `frontend/src/app/api/auth/*/route.ts` are server route handlers. Static export cannot execute them.
- `frontend/src/app/(public)/store/[slug]/page.tsx` is a server component that fetches the backend during render. Static export cannot render arbitrary slugs at build time without generating every page.
- The auth flow relies on httpOnly cookies set by route handlers. A static frontend cannot set cookies; you would need a different auth strategy (for example, token handling in the browser), which is a security and UX change.

To use Pages, you would need to:

1. Replace server route handlers with a separate proxy host (Workers, a small API, or another platform) or remove the proxy and call the backend directly from the browser.
2. Convert the public store page to client-side fetching, or pre-render known store slugs with `generateStaticParams`. Pre-rendering every pharmacy is not scalable.
3. Change authentication to a model that works without server route handlers, or host auth endpoints elsewhere.
4. Add backend CORS for the Pages origin if the browser calls the backend directly.
5. Configure `output: "export"` and any static-export requirements.

That is a real refactor. If you only need a marketing/static site, Pages is ideal. For this application, use Workers or Vercel.

#### Steps if you still want to test a static export

1. In `frontend/next.config.ts`, add static export:

```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: "export",
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
```

2. Remove or relocate the `frontend/src/app/api` route handlers, or provide them as Cloudflare Pages Functions/another host. Static export will fail or omit them if they remain.
3. Convert server-only pages to client components or prerendered routes. Test `npm run build` locally.
4. Build:

```bash
cd frontend
npm run build
```

The output must be `frontend/out`.

5. In Cloudflare → **Workers & Pages** → **Create** → **Pages** → **Import an existing Git repository**.
6. Set:
   - Production branch: `main`
   - Root directory: `frontend` (if the repo root contains both apps)
   - Framework preset: **Next.js (Static HTML Export)**
   - Build command: `npx next build`
   - Build output directory: `out`
7. Add the build-time environment variable:

```bash
NEXT_PUBLIC_API_URL=https://webpharma-api.onrender.com/api/v1
```

If the browser calls the backend directly, also add the Pages origin to the backend's `CORS_ALLOWED_ORIGINS`.

8. Deploy. Cloudflare Pages builds and publishes `out`.
9. Add a custom domain. If DNS is on Cloudflare, add it in the Pages project and follow the DNS prompts.

Pages preview deployments are created for pull requests. Environment variables can be set per environment; preview builds should point to a staging backend, not production, if possible.

If the build fails with messages about dynamic APIs, route handlers, or pages that were not prerendered, that confirms the app is not static-compatible. Do not try to force it with `dynamic = "force-dynamic"`; static export does not support that.

### 5.4 Frontend environment variables

For Workers or a static export:

```bash
NEXT_PUBLIC_API_URL=https://webpharma-api.onrender.com/api/v1
INTERNAL_API_URL=https://webpharma-api.onrender.com/api/v1
```

Use the final backend URL, including `/api/v1`. Do not include a path such as `/api/proxy` here; the frontend's proxy route adds that.

`NEXT_PUBLIC_*` variables are public. Never put secrets in them. The backend's `DJANGO_SECRET_KEY`, database passwords, Razorpay secret, and storage secrets belong only in the backend environment.

Cloudflare build setting: set Node 22 if the dashboard does not already select it (for example `NODE_VERSION=22.12.0`). The frontend uses modern Next.js and React features.

### 5.5 Security headers and redirects

For Cloudflare Pages static output, add a `public/_headers` file so Cloudflare applies headers:

```text
/*
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Strict-Transport-Security: max-age=31536000; includeSubDomains
```

For Workers, use Cloudflare response-header rules or the generated worker configuration. Do not set HSTS until you are confident all subdomains support HTTPS.

Avoid broad `Access-Control-Allow-Origin: *` on authenticated endpoints. Use exact origins.

---

## 6. Connect frontend and backend

Current behavior:

- `frontend/src/lib/config.ts` reads `NEXT_PUBLIC_API_URL` and `INTERNAL_API_URL`.
- `frontend/src/lib/api.ts` calls `/api/proxy/...`, which the frontend route handler forwards to `SERVER_API_URL` with the `wp_access` cookie as a bearer token.
- Auth route handlers set `wp_access` and `wp_refresh` httpOnly cookies on the frontend domain.

Deployment checklist:

1. Deploy the backend first.
2. Run migrations and create the superuser.
3. Deploy the frontend with the backend URL.
4. Open the frontend, log in, and inspect browser cookies: they should be `HttpOnly`, `Secure` in production, and `SameSite=Lax` on the frontend domain.
5. Confirm `/api/proxy/health/` or a protected endpoint returns 200 when logged in.
6. If the frontend is on a different origin and you removed the proxy, add that exact origin to `CORS_ALLOWED_ORIGINS` and redeploy the backend.
7. If you change the frontend domain, update cookies only if the cookie domain/path changes; otherwise keep the same site or use the canonical domain.
8. Rebuild the frontend after changing `NEXT_PUBLIC_API_URL` because it is inlined at build time.

Order matters: backend URL first, then frontend build. If you change the backend domain after building the frontend, update the frontend environment and redeploy it.

---

## 7. Environment variable reference

### Backend (Render)

| Variable | Required | Purpose |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | Yes | `config.settings.production` |
| `DJANGO_DEBUG` | Yes | `false` |
| `DJANGO_SECRET_KEY` | Yes | Django signing/session key; unique and secret |
| `DJANGO_ALLOWED_HOSTS` | Yes | Backend hostnames, comma-separated |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Yes | PostgreSQL connection (internal host) |
| `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Yes for Celery | Redis connection |
| `CORS_ALLOWED_ORIGINS` | Recommended | Exact frontend origins |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | Yes | Token lifetimes |
| `STORAGE_PUBLIC_BUCKET`, `STORAGE_PRIVATE_BUCKET`, `STORAGE_ENDPOINT_URL`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `STORAGE_REGION` | For file uploads | R2/S3 configuration |
| `SIGNED_URL_EXPIRY_SECONDS` | Recommended | Signed URL lifetime |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | For payments | Razorpay configuration |
| `SENTRY_DSN` | Optional | Error tracking |
| `SECURE_SSL_REDIRECT` | Yes | `true` behind TLS |

### Frontend (Cloudflare)

| Variable | Required | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Yes | Public API base URL, inlined at build |
| `INTERNAL_API_URL` | Yes for server-side fetch | Backend base URL used by server components/route handlers |
| `NODE_VERSION` | Often | Set to Node 22 if the build does not pick it up |

Never put backend secrets in the frontend. `NEXT_PUBLIC_*` is visible in the browser bundle.

---

## 8. Post-deployment verification

Run these checks before onboarding pharmacies.

### 8.1 Backend health and docs

```bash
curl -i https://webpharma-api.onrender.com/api/v1/health/
curl -I https://webpharma-api.onrender.com/api/docs/
```

- Health returns 200.
- Swagger docs load.
- Admin loads at `/admin/` and static CSS is present (if WhiteNoise is configured).

### 8.2 Authentication and cookies

1. Open the frontend.
2. Register or log in.
3. DevTools → Application → Cookies:
   - `wp_access` and `wp_refresh` exist.
   - `HttpOnly` is checked.
   - `Secure` is checked on HTTPS.
   - `SameSite` is `Lax` (or the intended value).
4. Complete a protected action, such as opening the dashboard.

### 8.3 Core pilot scenario

1. Pharmacy A registers, uploads documents if required, completes verification, searches for a medicine, selects a variant, sets a price, and adds a batch.
2. Pharmacy B does the same independently and selects the same central medicine variant.
3. Verify:
   - Both listings reference the same central medicine/variant.
   - Prices and stock are independent.
   - Neither pharmacy can read the other's purchase price or private documents.
   - Each has a separate public store URL.
4. Open a public store page and confirm it shows the correct listing and price.

Use the API docs (`/api/docs/`) or the UI. For cross-tenant checks, use two different accounts; never rely on hiding a UI button.

### 8.4 Payments and webhooks

1. Use Razorpay test mode.
2. Complete a test subscription payment.
3. Confirm the webhook arrives at `/api/v1/webhooks/payment-provider/`.
4. Confirm the subscription becomes active only after a valid signed payment event, not merely from the browser redirect.
5. Replay the same webhook event ID and confirm it does not create a duplicate payment or duplicate entitlement change.

### 8.5 Celery and uploads

- Trigger a task that requires Celery (for example, catalogue processing or an expiry alert if seeded/configured) and confirm the worker processes it.
- Upload a document and confirm it is stored in the private bucket and accessible only through an authorized short-lived URL.
- Redeploy the backend and confirm the document still exists. If it disappeared, local storage is being used instead of R2/S3.

---

## 9. Production checklist

- [ ] `DJANGO_DEBUG=false`; production settings active.
- [ ] Strong, unique `DJANGO_SECRET_KEY`; not shared with staging.
- [ ] `DJANGO_ALLOWED_HOSTS` limited to real hostnames.
- [ ] HTTPS enforced; TLS terminated at Render/Cloudflare.
- [ ] Database backups enabled; one restore drill completed.
- [ ] R2/S3 private bucket has no public read for private document paths.
- [ ] Signed URLs are short-lived; document access is authorized server-side.
- [ ] Razorpay webhook secret configured; signature verification and duplicate-event rejection tested.
- [ ] Admin access restricted (VPN/IP allowlist or Cloudflare Access); strong admin credentials; add MFA if not already available at your identity layer.
- [ ] Rate limiting/Throttling enabled for auth, OTP, and login endpoints if not already implemented.
- [ ] Error tracking (Sentry) configured; logs monitored.
- [ ] CORS restricted to exact frontend origins; no wildcard credentials.
- [ ] Frontend `NEXT_PUBLIC_*` values contain no secrets.
- [ ] Legal/regulatory review completed (Drugs and Cosmetics Act/Rules, licensing, GST, DPDP, consumer protection, online-sale restrictions). The platform's document verification must not be presented as government approval.
- [ ] Public store disclaimer visible: listing is informational and does not imply availability for online sale.
- [ ] Backup/restore and rollback plan documented.
- [ ] Free-tier limitations understood (cold starts, database expiry, worker availability).

---

## 10. Logs, monitoring, backups, and scaling

### Logs

- Render: service logs for the web service, worker, and beat. Filter for `Traceback`, `OperationalError`, `500`, and webhook signature errors.
- Cloudflare: Workers/Pages logs and analytics; check build logs for environment-variable or compatibility errors.
- Sentry: backend exceptions with context; do not log OTPs, passwords, document contents, or private signed URLs.

### Backups

- Use managed PostgreSQL automated backups and point-in-time recovery if available.
- Test a restore into a separate database before launch.
- Back up uploaded documents at the bucket level if the provider supports versioning/lifecycle policies.
- Redis is primarily cache/queue state; do not treat it as the only copy of critical data. Queued jobs should be idempotent and retryable.

### Scaling

- Start with 2 gunicorn workers; scale vertically first, then horizontally.
- Each worker holds database connections; `CONN_MAX_AGE` and worker count affect total connections. Use a managed connection pool or lower worker/connection counts on small databases.
- Celery concurrency should match worker memory and task cost. Start with 2; increase only after monitoring.
- Cloudflare Workers have CPU/memory and request limits; use streaming and avoid long-running work in the request path. Keep heavy work in Celery/queues.
- Render free services may sleep after inactivity; expect cold starts. Production should use always-on services.

---

## 11. Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| `DisallowedHost` | Host not in `DJANGO_ALLOWED_HOSTS` | Add the exact Render/custom hostname; no scheme or path |
| CORS error in browser | Origin not allowed, or direct API call instead of proxy | Add exact origin to `CORS_ALLOWED_ORIGINS`; confirm `/api/proxy` path and backend URL |
| 502/503 | Service crashed or not listening | Render logs; start command binds `$PORT`; dependencies installed; migrations not required for process start |
| 504 | Request exceeded gunicorn/worker timeout | Increase timeout cautiously; slow query; add indexes; move work to Celery |
| Health check fails with 301/302 | `SECURE_SSL_REDIRECT` and HTTP health probe | Use HTTPS health URL or exclude/bypass health check; do not disable TLS globally |
| Admin CSS/JS 404 | WhiteNoise/collectstatic missing | Add WhiteNoise, run collectstatic in build, redeploy |
| `ModuleNotFoundError: config.wsgi` | Wrong root directory or working directory | Set Render root directory to `backend`; start command from there |
| Database connection refused | External host used, wrong port/user, or DB not created | Use internal host; verify values; ensure the database exists |
| Migrations fail on deploy | Dirty schema, missing migration, or DB permissions | Run `migrate` in Shell; inspect the error; take a backup before retrying |
| Celery tasks not running | Worker not running, wrong `-A` path, Redis URL, or settings | Check worker logs; use `celery -A config.celery worker`; verify `REDIS_URL` and `DJANGO_SETTINGS_MODULE` |
| Beat runs tasks twice | Multiple Beat instances | Run one Beat; use a distributed lock or idempotent tasks |
| Uploads disappear after redeploy | Local ephemeral disk | Configure R2/S3 and restart; verify `STORAGE_*` |
| Document access forbidden | Private bucket policy or signed URL expiry | Check bucket policy, credentials, `SIGNED_URL_EXPIRY_SECONDS`, and server-side authorization |
| Razorpay webhook 401 | Wrong webhook secret or payload/signature issue | Match dashboard secret; test signature; check URL and method |
| Subscription not active after payment | Webhook not received/processed, duplicate handling, or wrong event | Check logs and webhook delivery; confirm idempotency; do not rely on redirect |
| Frontend build fails: route handlers/SSR not supported | Pages static export with non-static features | Use Workers/vinext or refactor to static (section 5.3) |
| Frontend build fails on Node version | Old/default Node version | Set Node 22 in Cloudflare build settings |
| `NEXT_PUBLIC_API_URL` change has no effect | Inlined at build time | Trigger a new build/redeploy with the variable set |
| Login works locally but not in production | Backend URL, CORS, cookies, or proxy | Check `NEXT_PUBLIC_API_URL`, `INTERNAL_API_URL`, cookies, CORS, and proxy logs |
| Cookies not set | HTTP instead of HTTPS, wrong domain, or Secure cookie | Use HTTPS; check cookie domain/path; preview domains can behave differently |

---

## 12. Cost, free tiers, and alternatives

Free tiers are useful for evaluation, not for a pharmacy pilot with real legal documents.

- Render free web services may sleep; cold starts affect user experience. Managed free databases may have expiry/limitation terms; check the current plan details.
- Render background workers and persistent disk/backup features may require a paid plan.
- Cloudflare Pages has a generous free tier but is static. Cloudflare Workers/vinext has free and paid tiers with CPU/memory limits; review current limits.
- Managed PostgreSQL and Redis are the most critical paid components for production. The database is more important to business continuity than saving a small amount on compute.
- If you want the least operational complexity for Next.js SSR, Vercel is a strong alternative. If you want one vendor for frontend and CDN, Cloudflare Workers is the current recommended path; Cloudflare Pages is best for static sites.

Confirm current pricing and limits before committing, because these change.

---

## 13. Rollback

1. Take a database backup before risky migrations.
2. Render: use the deploy history to redeploy the previous successful build. Environment variable changes are separate; revert them and redeploy.
3. Cloudflare: use the previous deployment/rollback option in the dashboard. For Workers, redeploy the previous version/revision if available.
4. Frontend and backend must be compatible. If the API contract changed, rolling back only the frontend may break screens; roll back both or use a compatible API version.
5. Migrations may not be automatically reversible. If a migration was destructive, restore the database backup and reapply the previous application version. Test restores regularly.
6. After rollback, verify health, login, a core write operation (for example, adding a batch), and the public store.

---

## Appendix A: Production backend Dockerfile (if using Docker)

The included `backend/Dockerfile` uses development requirements and `runserver`. Replace it with:

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements/ /app/requirements/
RUN pip install --no-cache-dir -r /app/requirements/production.txt

COPY . /app/

EXPOSE 8000

CMD sh -c 'python manage.py collectstatic --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 2 --timeout 60 --access-logfile - --error-logfile -'
```

Notes:

- Render passes `$PORT`; the shell form honors it.
- `collectstatic` runs at startup. If you prefer build-time collection, run it in the build stage with the required build-time settings and keep WhiteNoise installed.
- Add WhiteNoise to the requirements and settings before using this image, otherwise admin static files will not load.
- Do not run `runserver` in production.

## Appendix B: Static export config and required changes (Pages)

`frontend/next.config.ts` for a static export:

```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: "export",
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
```

Required changes before this can work for the current app:

- Remove or replace `frontend/src/app/api/**` route handlers, or host them on a server/Workers proxy.
- Convert `frontend/src/app/(public)/store/[slug]/page.tsx` to client-side fetching or prerender every possible slug (not scalable).
- Reconsider auth: static files cannot set httpOnly cookies. Keep auth on a server or change the token storage model deliberately.
- Add backend CORS for the Pages origin if the browser calls the backend directly.
- Build and verify `frontend/out` locally before deploying.

## Appendix C: Useful commands

Backend shell/recovery:

```bash
cd backend
source .venv/bin/activate
export DJANGO_SETTINGS_MODULE=config.settings.production
export DJANGO_SECRET_KEY=<secret>
export DJANGO_ALLOWED_HOSTS=<host>
export POSTGRES_DB=<db> POSTGRES_USER=<user> POSTGRES_PASSWORD=<pass> \
  POSTGRES_HOST=<host> POSTGRES_PORT=5432
export REDIS_URL=<redis-url>

python manage.py migrate --noinput
python manage.py showmigrations
python manage.py seed_initial_data
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

Check Celery connectivity:

```bash
celery -A config.celery inspect ping
```

Test the public API health:

```bash
curl -f https://your-backend/api/v1/health/
```

Test the frontend through its proxy (replace host):

```bash
curl -i https://your-frontend/api/proxy/health/
```

The proxy path is a frontend route handler; it may require a session for protected endpoints, but the health endpoint is public.
