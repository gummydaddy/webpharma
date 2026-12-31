# Per-pharmacy subdomain storefronts

## Goal

Give every pharmacy a canonical public website URL:

```text
https://<pharmacy-slug>.webpharmacy.socyfie.com/
```

Example: `https://city-medical-store.webpharmacy.socyfie.com/`

The existing single-page public profile at `/store/[slug]` becomes the storefront rendered for that hostname.

## Confirmed decisions

- Base domain: `webpharmacy.socyfie.com` (the current Vercel frontend).
- Pharmacy slug: the existing unique `Pharmacy.slug`, constrained to a valid DNS label.
- Dashboard, login, registration, and admin stay on `webpharmacy.socyfie.com`.
- Public storefronts are canonical on the pharmacy subdomain. The main-domain `/store/<slug>` route redirects once wildcard support is enabled.
- Vercel is used for the frontend. Wildcard domains require DNS-01 certificate validation (Vercel nameservers or delegated `_acme-challenge`).

## 1. Pharmacy slug rules and migration

Files:

- `backend/apps/pharmacies/models.py`
- `backend/apps/accounts/services.py`
- Related migrations

Requirements:

- Change `Pharmacy.slug` `max_length` from 255 to 63 and add the migration.
- A slug must be a valid DNS label: lowercase `a-z`, `0-9`, and `-`; no leading/trailing hyphen; maximum 63 characters.
- Reserve names that cannot be pharmacy subdomains: `www`, `app`, `admin`, `api`, `dashboard`, `login`, `register`, `store`, `static`, `cdn`, `mail`, `support`, `billing`, `status`, `docs`.
- Update `_generate_unique_slug()` to:
  - slugify and trim hyphens;
  - truncate the base so the final slug including any `-2` suffix fits within 63 characters;
  - avoid reserved names by appending `-pharmacy`;
  - preserve deterministic collision handling.
- Add validation/guard when making a pharmacy public if its slug is not a valid subdomain.
- Add a data migration or one-time management command to normalize existing slugs that are too long, reserved, or have invalid characters. Preserve already-valid slugs and resolve collisions deterministically.
- Add tests for long names, reserved names, collisions, hyphens, and existing-data normalization.

## 2. Backend QR code configuration

File: `backend/apps/public_store/views.py`

The current QR code hardcodes `https://webpharma.in/store/<slug>`. Change it to build the canonical subdomain URL.

Add settings to `backend/config/settings/base.py`:

```python
PUBLIC_STORE_ROOT_DOMAIN = os.environ.get("PUBLIC_STORE_ROOT_DOMAIN", "")
PUBLIC_STORE_BASE_URL = os.environ.get("PUBLIC_STORE_BASE_URL", "")
```

Behavior:

- If `PUBLIC_STORE_ROOT_DOMAIN` is set, QR content is `https://{slug}.{root_domain}/`.
- Otherwise fall back to `{PUBLIC_STORE_BASE_URL}/store/{slug}/` if a base URL is set.
- Do not hardcode a production domain in the view.
- Add a test covering both the configured-subdomain and fallback cases.

## 3. Frontend host-based routing

Add `frontend/src/middleware.ts`.

Environment variable:

```bash
NEXT_PUBLIC_ROOT_DOMAIN=webpharmacy.socyfie.com
```

Middleware behavior:

1. Read the host from `x-forwarded-host` or `host`, strip the port, and lowercase it.
2. If the host is a subdomain of `NEXT_PUBLIC_ROOT_DOMAIN`:
   - Extract the first label as the pharmacy slug.
   - Ignore reserved labels and malformed slugs.
   - On `/`, rewrite internally to `/store/<slug>`.
   - Redirect app routes (`/dashboard`, `/admin`, `/login`, `/register`) to the main domain.
   - Leave `/store/<slug>` and public assets working.
3. If the host is the main domain and the path is `/store/<slug>`, redirect to `https://<slug>.<root-domain>/` with a 308 redirect.
4. If `NEXT_PUBLIC_ROOT_DOMAIN` is empty, do nothing; the path-based `/store/[slug]` remains the fallback.
5. Matcher must exclude `api`, `_next/static`, `_next/image`, and public asset files.

Add a helper in `frontend/src/lib/domains.ts`:

```ts
export function getStoreUrl(slug: string) { ... }
```

It returns the subdomain URL when `NEXT_PUBLIC_ROOT_DOMAIN` is set, otherwise `/store/<slug>`.

Update:

- `frontend/src/app/(dashboard)/dashboard/page.tsx`: link to `getStoreUrl(pharmacy.slug)`.
- `frontend/src/app/(public)/store/[slug]/page.tsx`: add `generateMetadata()` using the pharmacy profile (name, description, Open Graph) and canonical URL when the root domain is configured.
- Keep the public store page as a single page for this change.

## 4. Environment and DNS configuration

Frontend (Vercel):

```bash
NEXT_PUBLIC_ROOT_DOMAIN=webpharmacy.socyfie.com
NEXT_PUBLIC_APP_URL=https://webpharmacy.socyfie.com
```

Keep existing `INTERNAL_API_URL` and `NEXT_PUBLIC_API_URL` pointing to the Render backend.

Backend (Render):

```bash
PUBLIC_STORE_ROOT_DOMAIN=webpharmacy.socyfie.com
PUBLIC_STORE_BASE_URL=https://webpharmacy.socyfie.com
```

Keep `CORS_ALLOWED_ORIGINS` covering the main frontend origin. The same-origin proxy remains responsible for browser API calls.

Vercel/DNS:

1. Add `*.webpharmacy.socyfie.com` as a wildcard domain to the Vercel project.
2. Add the wildcard DNS record pointing to Vercel (`*.webpharmacy` to the record Vercel shows, normally a CNAME to `cname.vercel-dns.com`).
3. Configure wildcard certificate validation as required by Vercel:
   - use Vercel nameservers for the zone, or
   - delegate `_acme-challenge.webpharmacy.socyfie.com` to Vercel while keeping the wildcard CNAME for traffic.
4. Verify TLS for both the main host and a test pharmacy host before enabling the feature for all pharmacies.

If `socyfie.com` DNS remains on Cloudflare, follow Vercel's external-DNS wildcard instructions; do not assume wildcard TLS will issue automatically.

## 5. Validation

- `backend/.venv/bin/python backend/manage.py check`
- `frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit`
- Backend tests for slug generation, migration normalization, and QR URL.
- Local middleware check:

```bash
curl -H "Host: city-medical.localhost:3000" http://localhost:3000/
```

With `NEXT_PUBLIC_ROOT_DOMAIN=localhost`, this should render the store page for `city-medical`.

- Production checks:
  - `https://webpharmacy.socyfie.com/store/<slug>` redirects to `https://<slug>.webpharmacy.socyfie.com/`.
  - `https://<slug>.webpharmacy.socyfie.com/` renders the public store.
  - `https://admin.webpharmacy.socyfie.com/` does not render a pharmacy.
  - The QR code points to the subdomain URL.
  - The dashboard public-store link points to the subdomain.
  - When `NEXT_PUBLIC_ROOT_DOMAIN` is unset, `/store/<slug>` still works.

## 6. Rollout order

1. Deploy the backend slug migration and QR configuration.
2. Deploy the frontend middleware with `NEXT_PUBLIC_ROOT_DOMAIN` unset; the existing path-based store keeps working.
3. Add and verify the wildcard domain, DNS record, and TLS certificate in Vercel.
4. Set `NEXT_PUBLIC_ROOT_DOMAIN`, `PUBLIC_STORE_ROOT_DOMAIN`, and `PUBLIC_STORE_BASE_URL`; redeploy the frontend/backend.
5. Verify one pharmacy end-to-end before announcing subdomain URLs.

## 7. Risks and boundaries

- Wildcard TLS cannot be issued without DNS-01 validation access; solve the Vercel/DNS requirement before enabling the feature.
- Existing pharmacy slugs must be normalized before the wildcard is enabled.
- Keeping auth and dashboard on the principal host avoids cookie and redirect complications.
- The main-domain `/store/<slug>` route should remain available until the wildcard and redirects are verified.
- Out of scope: user-selected vanity subdomains, custom pharmacy domains, multi-page pharmacy websites/CMS, and authentication model changes.
