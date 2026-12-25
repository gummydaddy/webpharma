# Production Deployment & Security Checklist

## 1. Local Development Startup

```bash
cp .env.example .env
docker compose up --build
```

Services:
- Backend API: `http://localhost:8000/api/v1/` (OpenAPI docs: `http://localhost:8000/api/docs/`)
- Frontend: `http://localhost:3000`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

## 2. Production Deployment (`docker-compose.prod.yml`)

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_initial_data
```

Before exposing publicly:
- Terminate TLS at Cloudflare / Load Balancer or add Certbot certificates in `infra/nginx/nginx.conf`.
- Set strong, unique values for `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `RAZORPAY_WEBHOOK_SECRET`.
- Use managed PostgreSQL (automated daily snapshots + point-in-time recovery) and managed Redis when scaling beyond initial pilot.
- Configure `SENTRY_DSN` for error tracking.

## 3. Mandatory Security Controls

- [ ] **Private object storage:** Verify R2/S3 bucket policy denies public read on `private/` (`pharmacy-documents/`, `pharmacist-certificates/`, `gst-documents/`, `identity-documents/`). Serve only via short-lived signed URLs.
- [ ] **Webhook security:** Confirm `RAZORPAY_WEBHOOK_SECRET` is set and test rejected invalid signatures (HTTP 401) and replayed `event_id`s (no duplicate `SubscriptionPayment`).
- [ ] **Tenant isolation:** Verify cross-pharmacy access tests pass in CI against PostgreSQL.
- [ ] **Admin hardening:** Restrict `/django-admin/` by VPN/IP allowlist and enforce MFA for platform administrators.
- [ ] **Secrets hygiene:** Confirm no `.env`, OTP codes, passwords, or private document URLs are logged or stored in `AuditLog`.
- [ ] **Database backups:** Perform at least one full backup + restore drill before onboarding pilot pharmacies.

## 4. Pre-Launch Indian Regulatory Sign-Off

Have Indian regulatory counsel and a Chartered Accountant validate before commercial launch:
- `ComplianceRequirement` seed rules (Drugs and Cosmetics Act, 1940; Drugs Rules, 1945; state FSDA specifics)
- `TaxCategory` HSN codes and GST rates (and rounding rules in `apps/taxation/services.py`)
- DPDP Act privacy policy, data retention periods, and consent flows
- Public catalogue disclaimer ensuring no implication that listed medicines are available for online sale
