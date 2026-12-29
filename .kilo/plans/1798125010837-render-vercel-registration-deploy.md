# Fix Render + Vercel registration failure

## Context

- Frontend is live at `https://webpharmacy.socyfie.com` on Vercel.
- The backend is on Render (Python build, not Docker).
- Registration fails in the frontend with the generic message `Registration failed`.
- `https://webpharmacy.socyfie.com/api/v1/health/` returns 404 because that host is the Vercel frontend, not the API.
- `https://webpharma.socyfie.com/api/v1/health/` did not respond during diagnosis, so the intended backend hostname is either not deployed, not routed correctly, or not accepting HTTPS.
- The frontend auth route handlers hide upstream failures: when the backend returns a non-JSON error, the route returns `{}` and the browser falls back to `Registration failed`.

The error is therefore a deployment/configuration problem, not a registration serializer problem. The likely causes are a wrong `INTERNAL_API_URL` on Vercel, a Render hostname/DNS/SSL problem, missing `DJANGO_ALLOWED_HOSTS`, missing migrations, or the backend not using Render's `DATABASE_URL`.

## 1. Confirm the backend is actually reachable

1. In Render, open the backend service and copy its public URL (`https://<service>.onrender.com` or custom domain).
2. Open this URL directly:

   ```text
   https://<backend-host>/api/v1/health/
   ```

   Expected: HTTP 200 and JSON `{ "success": true, ... }`.

3. If it fails:
   - `400 DisallowedHost`: add the exact hostname to `DJANGO_ALLOWED_HOSTS` and redeploy.
   - `500`: open Render logs for the traceback.
   - Timeout/transport error: check the Render service is running, the custom domain is verified, and DNS/TLS for `webpharma.socyfie.com` points to Render.
4. If the intended backend is `webpharma.socyfie.com`, use that URL in Vercel only after it passes the health check.

## 2. Set Vercel environment variables correctly

In Vercel → Project → Settings → Environment Variables, set these in the **Production** environment for the frontend:

```bash
INTERNAL_API_URL=https://<backend-host>/api/v1
NEXT_PUBLIC_API_URL=https://<backend-host>/api/v1
```

Requirements:

- `<backend-host>` is the Render backend, never `webpharmacy.socyfie.com`.
- Include `/api/v1` exactly once.
- No trailing slash.
- Set them before the production build; `NEXT_PUBLIC_API_URL` is inlined at build time.
- Redeploy after changing either value.

`frontend/src/lib/config.ts` uses `INTERNAL_API_URL` first, then `NEXT_PUBLIC_API_URL`. The auth route handlers use that value server-side.

## 3. Fix Render environment and database setup

Set/verify these Render variables:

```bash
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<strong-secret>
DJANGO_ALLOWED_HOSTS=<backend-host>,<optional-backend-custom-domain>
CORS_ALLOWED_ORIGINS=https://webpharmacy.socyfie.com
SECURE_SSL_REDIRECT=true
```

Database:

- `backend/config/settings/base.py` currently reads `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`.
- Render usually provides a single `DATABASE_URL`. Either set all five `POSTGRES_*` values from the internal database URL, or add `DATABASE_URL` support to the Django settings.
- Recommended code change: add `dj-database-url` to `backend/requirements/base.txt` and use it in `base.py` when `DATABASE_URL` is present, preserving the current `POSTGRES_*` fallback.

Migrations:

- Ensure migrations run during deploy. Use Render's **Pre-Deploy Command** if available:

  ```bash
  python manage.py migrate --noinput
  ```

- Otherwise run migrations from Render Shell immediately after deploy, or add `python manage.py migrate --noinput &&` before the gunicorn start command.
- Run `python manage.py seed_initial_data` once if seed data is needed.
- Create the platform admin with `python manage.py createsuperuser`.

## 4. Make the frontend show the real backend error

Update:

- `frontend/src/app/api/auth/register/route.ts`
- `frontend/src/app/api/auth/login/route.ts`

Current behavior turns a non-JSON upstream response into an empty object. Change both route handlers to:

1. Catch network errors when calling the Render URL and return HTTP `502` with `{ "success": false, "message": "Backend unavailable" }`.
2. Read the upstream response as text, then attempt JSON parsing.
3. For non-2xx responses, return the upstream status and a useful message, e.g. `Backend error (500)` or the parsed `message`/`detail`.
4. Log only the upstream status and a short sanitized body snippet server-side; never log tokens, passwords, or secrets.

This will make the browser display the actual cause instead of `Registration failed`.

## 5. Align domains and redirects

- Confirm the canonical frontend hostname. The current live frontend is `webpharmacy.socyfie.com`; `webpharma.socyfie.com` appears to be intended for the backend.
- Update the frontend URL in `backend/config/urls.py` (`redirect_to_frontend`) if the frontend hostname changes.
- Ensure the backend hostname and frontend hostname are different and neither is pointed at both Vercel and Render.
- Add the exact frontend origin to `CORS_ALLOWED_ORIGINS` even though the same-origin proxy normally avoids browser CORS.
- Use `/api/v1/health/` for Render health checks, not `/`, because `/` now redirects to the frontend.

## 6. Validation

1. `curl -i https://<backend-host>/api/v1/health/` returns 200.
2. `curl -i https://webpharmacy.socyfie.com/api/v1/health/` is not expected to work; the API is on the backend host.
3. Direct backend registration:

   ```bash
   curl -i -X POST https://<backend-host>/api/v1/auth/register/ \
     -H "Content-Type: application/json" \
     -d '{"full_name":"Test Owner","email":"test@example.com","phone":"9876543210","password":"StrongPass123!","pharmacy_name":"Test Pharmacy","state_code":"09"}'
   ```

   - `201`: backend is healthy; fix Vercel env.
   - `400`: read the validation/ALLOWED_HOSTS error.
   - `500`: inspect Render logs (migrations, database, settings).
4. Redeploy Vercel with the corrected `INTERNAL_API_URL`.
5. Register/log in through the frontend; verify `wp_access` and `wp_refresh` cookies are set and the dashboard loads.
6. Open a public store page and confirm it loads.

## Known follow-up issues (separate from this fix)

- The frontend has no refresh-token flow; access tokens expire after 30 minutes. Add a Vercel refresh route or extend the lifetime as a temporary workaround.
- Render free services may sleep; use an always-on plan for reliable API calls.
- Add WhiteNoise if Django admin static files are needed in production.
- `backend/requirements/production.txt` currently includes development/test dependencies; clean it to production-only dependencies.
