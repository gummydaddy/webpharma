# Engineering Implementation Plan

**Project:** India-wide Pharmacy SaaS & Medicine Intelligence Platform (`webpharma`)  
**Reference:** [PRD_AND_ARCHITECTURE.md](./PRD_AND_ARCHITECTURE.md)  
**Architecture:** Modular Monolith (Django + DRF + PostgreSQL/PostGIS + Redis + Celery + Next.js App Router)

This plan converts the finalized PRD into an executable, phase-by-phase engineering roadmap with exact repository layout, model inventories, service boundaries, API contracts, security invariants, test gates, and exit criteria.

---

## 0. Target Repository Layout

```text
webpharma/
├── docs/
│   ├── PRD_AND_ARCHITECTURE.md
│   └── IMPLEMENTATION_PLAN.md
├── backend/
│   ├── manage.py
│   ├── pyproject.toml
│   ├── requirements/
│   │   ├── base.txt
│   │   ├── development.txt
│   │   └── production.txt
│   ├── config/
│   │   ├── __init__.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   ├── wsgi.py
│   │   ├── celery.py
│   │   └── settings/
│   │       ├── base.py
│   │       ├── development.py
│   │       ├── test.py
│   │       └── production.py
│   ├── apps/
│   │   ├── accounts/
│   │   ├── pharmacies/
│   │   ├── compliance/
│   │   ├── manufacturers/
│   │   ├── medicine_catalog/
│   │   ├── inventory/
│   │   ├── taxation/
│   │   ├── subscriptions/
│   │   ├── locations/
│   │   ├── notifications/
│   │   ├── analytics/
│   │   ├── audit/
│   │   └── public_store/
│   ├── common/
│   │   ├── models.py          # Abstract UUIDModel, TimestampedModel, SoftDeleteModel
│   │   ├── permissions.py     # IsPlatformAdmin, IsPharmacyOwner, HasStaffRole, HasActiveSubscription
│   │   ├── mixins.py          # PharmacyScopedQuerysetMixin
│   │   ├── responses.py       # Standard { success, message, data, meta / errors } renderer & helpers
│   │   ├── exceptions.py      # Custom DRF exception handler
│   │   ├── pagination.py      # Standard page-number pagination
│   │   ├── validators.py      # GSTIN, PAN, Indian phone, pincode, file MIME/size validators
│   │   ├── storage.py         # S3/R2 public & private presigned URL service
│   │   └── idempotency.py     # Idempotency-Key handling for sensitive mutations
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── factories/
│   │   ├── integration/
│   │   └── e2e/               # Includes two-pharmacy pilot scenario test
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (public)/
│   │   │   ├── (auth)/
│   │   │   ├── (dashboard)/dashboard/
│   │   │   ├── (admin)/admin/
│   │   │   └── api/           # BFF auth cookie/proxy route handlers
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── stores/
│   │   ├── types/             # Generated from backend OpenAPI schema
│   │   └── config/
│   ├── package.json
│   └── Dockerfile
├── infra/
│   ├── nginx/
│   └── scripts/
├── docker-compose.yml
├── docker-compose.prod.yml
└── .env.example
```

Each Django app follows a consistent internal layout:
`models.py`, `admin.py`, `serializers.py`, `views.py`, `permissions.py`, `services.py`, `selectors.py`, `tasks.py`, `urls.py`, `migrations/`, `tests/`.

---

## 1. Cross-Cutting Engineering Standards (Set Before Coding)

| Area | Standard |
| --- | --- |
| Primary keys | `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)` on all business entities |
| Timestamps | `created_at` (`auto_now_add`), `updated_at` (`auto_now`) via `common.models.TimestampedModel` |
| Soft deletion | `is_deleted`, `deleted_at` with active manager on business records where deletion is allowed; immutable ledgers (`StockMovement`, `AuditLog`, `MedicineRevision`, `SubscriptionPayment`, `SubscriptionEvent`) prohibit deletion |
| Money & quantities | `DecimalField` exclusively for prices, tax rates, discounts, strengths; `PositiveIntegerField` / `IntegerField` for stock units |
| Tenant isolation | Derive pharmacy strictly from `request.user` ownership or active `PharmacyStaff` row. Client-supplied `pharmacy_id` is **never** trusted for authorization |
| API envelope | Success: `{ "success": true, "message": "...", "data": ..., "meta": ... }` · Error: `{ "success": false, "message": "...", "errors": { ... } }` |
| API versioning | All routes under `/api/v1/`; OpenAPI 3.1 schema via `drf-spectacular` at `/api/schema/` |
| Transactions | Every stock mutation, batch creation, subscription activation, and payment webhook runs inside `transaction.atomic()` with `select_for_update()` where concurrent writes can collide |
| Auth storage (Web) | Next.js BFF stores JWT access/refresh tokens in `HttpOnly`, `Secure`, `SameSite=Lax` cookies; never in `localStorage` |
| Secrets & PII | Never log passwords, OTPs, JWTs, webhook secrets, or private document URLs; exclude them from `AuditLog` snapshots |

---

## 2. Phase-by-Phase Execution Plan

### Deliverable 1 — Foundation, Database Schema, Migrations & Seed Data (Milestones M1–M4 + Base M6/M7/M8)

**Goal:** A working Django project connected to PostgreSQL (`pg_trgm`, optional PostGIS ready) with every MVP model, DB constraint, index, migration, Django admin registration, and deterministic seed data.

#### 1.1 Project Bootstrap & Shared Core (`config/`, `common/`)
- Initialize `backend/` with Django 5.x, DRF, `djangorestframework-simplejwt`, `drf-spectacular`, `django-filter`, `django-cors-headers`, `celery`, `redis`, `psycopg[binary]`, `boto3`, `openpyxl`, `qrcode[pil]`, `sentry-sdk`.
- Configure split settings (`base.py`, `development.py`, `test.py`, `production.py`) driven by environment variables.
- Enable `django.contrib.postgres` and create an initial migration installing the `pg_trgm` extension.
- Implement `common/models.py` (`UUIDModel`, `TimestampedModel`, `SoftDeleteModel`), `common/validators.py` (Indian phone E.164/10-digit, pincode 6-digit, GSTIN regex + checksum, PAN regex), `common/responses.py`, `common/exceptions.py`, `common/pagination.py`.
- Configure `config/celery.py` and health-check endpoint `/api/v1/health/`.

#### 1.2 Domain Models & Constraints
Build apps in dependency order so migrations stay clean:

1. **`accounts`**:
   - `User` (custom `AbstractUser`, `USERNAME_FIELD = "email"`, unique `email` & `phone`, `email_verified`, `phone_verified`, `is_platform_admin`).
   - `OTPVerification` (hashed code via `make_password` / HMAC, `purpose`, `expires_at`, `verified_at`, `attempts`, `invalidated_at`).
2. **`audit`**:
   - `AuditLog` (actor, optional pharmacy, action, `entity_type`, `entity_id`, `previous_state`, `new_state`, `ip_address`, `user_agent`, `created_at`). Immutable.
3. **`locations`**:
   - `IndianState` (`code` 2-digit GST/state code, `name`, `is_union_territory`).
   - `District` / `Pincode` lookup tables (extensible for PostGIS discovery).
4. **`pharmacies`**:
   - `Pharmacy` (1:1 `owner` with `PROTECT`, unique `slug`, `business_type`, address, `state_code`, `pincode`, `latitude`/`longitude` decimals with PostGIS `PointField` migration path documented, `verification_status`, `is_public`).
   - `PharmacyOperatingHours` (unique `(pharmacy, weekday)`).
   - `PharmacyHoliday` (special closure dates).
   - `PharmacyStaff` (unique active user per pharmacy in MVP; roles: `pharmacist`, `inventory`, `accountant`, `employee`).
   - `PublicStoreSettings` (display toggles: show hours, show phone/WhatsApp, show medicines, show verification badge, QR code key).
5. **`compliance`**:
   - `ComplianceRequirement` (`jurisdiction_level`: central/state/licence, `state_code`, `business_type`, `document_type`, `is_mandatory`, `requires_expiry`, `public_visibility`, `effective_from`, `effective_until`, `rule_reference`, `is_active`).
   - `PharmacyDocument` (`file_key`, metadata, `verification_status`, `rejection_reason`, `verified_by`, `verified_at`).
   - `PharmacyDocumentVersion` (tracks replaced uploads while preserving history).
   - `RegisteredPharmacist` (unique `(registration_state, registration_number)`, `qualification`, `registration_valid_until`, `certificate_document`).
6. **`manufacturers`**:
   - `Manufacturer` (`name`, `normalized_name`, `country`, `address`, `website`).
7. **`medicine_catalog`**:
   - `MedicineCategory` (self-referential hierarchy, unique `slug`).
   - `ActiveIngredient` (unique `name`, indexed `normalized_name`).
   - `Medicine` (`brand_name`, `generic_name`, `manufacturer`, `dosage_form`, `composition` JSON cache synced from `MedicineIngredient`, `category`, `prescription_classification`, `catalogue_status`, `is_active`). GIN trigram indexes on `brand_name` and `generic_name`.
   - `MedicineIngredient` (unique `(medicine, ingredient, strength_value, strength_unit, basis)`).
   - `MedicineVariant` (`variant_name`, `strength`, `dosage_form`, `route`, `pack_size`, `pack_unit`, `barcode`, `hsn_code`, `is_active`). Indexes on `(strength, dosage_form)` and `barcode`.
   - `MedicineBarcode` (supports multiple EAN/UPC/GTIN barcodes per variant).
   - `MedicineImage` (multiple images with `is_primary`, `source_attribution`, `rights_verified`).
   - `MedicineRevision` (immutable snapshot, unique `(medicine, version)`).
   - `CatalogueSource` (source type, license metadata, redistribution flag).
   - `CatalogueImportJob` (bulk CSV/Excel ingestion tracking).
   - `CatalogueSubmission` (`raw_data`, `normalized_data`, `possible_duplicates`, `confidence_score`, `status`, `processing_error`, `processed_at`).
   - `CatalogueReview` (reviewer, decision, reason, linked `medicine`).
8. **`taxation`**:
   - `TaxCategory` (`hsn_code`, `description`, `gst_rate`, `effective_from`, `effective_until`, `is_active`).
   - `TaxRateRevision` (audit/effective-date history preventing overlapping active ranges for same HSN classification).
   - `PharmacyTaxProfile` (1:1 `pharmacy`, `gstin`, `registration_type`, `state_code`, `invoice_prefix`, `is_verified`).
9. **`inventory`**:
   - `PharmacyInventory` (unique `(pharmacy, medicine_variant)`, `CheckConstraint` for non-negative `mrp`, `selling_price`, `purchase_price`, `0 <= discount_percentage <= 100`).
   - `InventoryBatch` (unique `(inventory, batch_number)`, `CheckConstraint` `quantity_available <= quantity_received`, index on `(inventory, expiry_date)`).
   - `StockMovement` (immutable ledger; `quantity_change != 0`, `movement_type`, `reference_type`, `reference_id`, `remarks`, `performed_by`).
10. **`subscriptions`**:
    - `SubscriptionPlan` (`slug`, `monthly_price`, `annual_price`, `max_medicines`, `max_staff`, `features` JSON).
    - `PharmacySubscription` (status state machine, billing cycle, period start/end, `grace_period_end`, `provider_subscription_id`).
    - `SubscriptionPayment` (unique `provider_payment_id`, amount, INR currency, status, `paid_at`).
    - `SubscriptionEvent` (unique `provider_event_id` for idempotent webhook processing, payload, `processed_at`).
11. **`notifications`**:
    - `Notification` (recipient, pharmacy, channel, template, payload, read/sent status).
12. **`analytics`** & **`public_store`**:
    - Read-only selectors/views backed by core tables (no premature denormalized tables needed for MVP).

#### 1.3 Seed Data Management Command (`seed_initial_data`)
Idempotent command (`python manage.py seed_initial_data`) populating:
- All 36 Indian states & union territories (2-digit GST codes).
- Baseline central `ComplianceRequirement` rows (retail/wholesale drug licence, GST certificate, PAN, pharmacist registration, shop establishment, identity proof) with notes marking them as pre-counsel templates.
- Starter `TaxCategory` rows (common pharma HSN `3004` / `3003` sample rates — flagged for CA verification before production).
- Default `SubscriptionPlan` tiers (`starter`, `professional`, `business`).
- Sample `MedicineCategory` tree, `Manufacturer` records, `ActiveIngredient` records, and verified `Medicine` + `MedicineVariant` entries (including Paracetamol 500 mg Tablet for pilot testing).

#### Exit Criteria for Deliverable 1
- `makemigrations --check --dry-run` passes with zero pending migrations.
- `migrate` succeeds cleanly on PostgreSQL with `pg_trgm`.
- `seed_initial_data` runs twice idempotently with identical row counts.
- Model/constraint unit tests verify uniqueness, non-negative prices, batch quantity bounds, and soft-delete behavior.

---

### Deliverable 2 — Service Layer, Permissions, REST APIs & OpenAPI (Milestones M1–M4, M6–M8)

**Goal:** Complete versioned REST API (`/api/v1/`) with strict tenant isolation, service-layer transactions, server-side tax/entitlement logic, presigned uploads, and generated OpenAPI docs.

#### 2.1 Authorization & Entitlement Layer
- `IsPlatformAdmin` (requires `is_platform_admin=True`).
- `HasPharmacyAccess` + `HasStaffRole(allowed_roles)` implementing the PRD access matrix across Owner, Pharmacist, Inventory Manager, Accountant, and Employee.
- `PharmacyScopedQuerysetMixin` enforcing tenant scoping on every pharmacy endpoint.
- `HasActiveSubscription` + `EntitlementService.check_can_add_medicine(pharmacy)` / `check_can_add_staff(pharmacy)`:
  - Read-only grace period for operational data after expiry.
  - **Never** blocks access to legal documents or data exports.

#### 2.2 Domain Services & Endpoints
1. **`accounts`**: Register (creates `User` + draft `Pharmacy` atomically), email verify, send/verify OTP (hashed, rate-limited, max attempts, invalidates prior OTPs), login (JWT pair + rotation/blacklist), logout, password reset, `/auth/me/`.
2. **`pharmacies` & `public_store`**: Profile CRUD, completion score calculator, presigned logo/cover upload, location update, operating hours & holidays, staff management, public store profile (`/public/stores/{slug}/`), public medicine listings (`/public/stores/{slug}/medicines/` — only `is_public`, `is_active`, `allow_public_display`, excluding purchase price & private docs), QR code generation endpoint.
3. **`compliance`**: Applicable requirements selector (by state + business type + date), presigned private document upload + confirm, document versioning on replacement, pharmacist CRUD, admin verification queue (`/admin/compliance/queue/`, verify, reject with reason) + audit logging.
4. **`medicine_catalog` & `manufacturers`**: Browse, ranked search (`pg_trgm` + full-text), barcode lookup, medicine details/variants, categories, manufacturers. Read-only for pharmacies (no `PATCH /medicines/{id}/`).
5. **`taxation`**: Category & HSN lookup, pharmacy tax profile CRUD, `calculate_tax()` service (intra-state CGST/SGST vs inter-state IGST, tax-exclusive/inclusive modes, rounding). Server-side authority only.
6. **`inventory`**:
   - Listing CRUD & price update (validating MRP business rule & recording `AuditLog`).
   - Batch creation & stock adjustment inside `transaction.atomic()` with `select_for_update()`. Rejects expired batches on receipt, rejects negative resulting stock, writes immutable `StockMovement`.
   - FEFO allocation helper (ready for Phase 3 dispensing).
   - Queries: low-stock, expiring soon (30/60/90 days), expired (excluded from sellable stock).
   - Excel/CSV import (row-level validation; unmatched products routed to `CatalogueSubmission` instead of creating duplicates) & export.
7. **`subscriptions`**: Plans list, current subscription + usage vs limits, checkout session creation (Razorpay adapter interface with mock provider for dev/test), cancellation, payment history, invoice metadata, signed webhook endpoint (`/webhooks/payment-provider/`) with signature check + `SubscriptionEvent` idempotency.
8. **`admin` API namespace**: Dashboard stats, pharmacies list/suspend, users, compliance queue, catalogue/reviews, inventory statistics, subscriptions/payments, taxation management, audit logs.

#### 2.3 OpenAPI & Test Gate
- Configure `drf-spectacular` and export `backend/schema.yml` (used by frontend to generate TypeScript types).
- Write pytest + Factory Boy tests covering every item in the PRD backend test matrix, including **concurrent stock adjustment** (no overselling), **cross-pharmacy isolation** (403/404), and **duplicate webhook idempotency**.

---

### Deliverable 3 — Automated Catalogue Ingestion Engine & Background Jobs (Milestone M5 + Celery)

**Goal:** Asynchronous pipeline that accepts pharmacy/bulk medicine submissions, normalizes attributes, detects duplicates, scores confidence, and routes items to auto-approval or human review.

#### 3.1 Ingestion Modules (`apps/medicine_catalog/`)
- `normalization.py`:
  - Canonicalizes casing, whitespace, punctuation, dosage form aliases (`tab`, `tabs`, `tablet` → `Tablet`; `cap` → `Capsule`; `syr` → `Syrup`).
  - Parses strengths & units (`500mg`, `500 mg`, `0.5 g` → normalized value + unit).
  - Normalizes manufacturer suffixes (`Pvt Ltd`, `Ltd`, `LLP`, etc.).
- `matching.py`:
  - Exact barcode match (`MedicineBarcode` / `MedicineVariant.barcode`).
  - Exact structured match (brand + manufacturer + dosage form + ingredient strengths + pack size).
  - Fuzzy trigram similarity (`pg_trgm`) returning ranked `possible_duplicates` with match reasons.
  - Hard guard: **never** auto-merge two distinct branded products solely on matching active ingredients.
- `scoring.py`:
  - Deterministic rule-based confidence score (0.0000–1.0000) combining field completeness, manufacturer match, ingredient normalization, and ambiguity penalty.
  - Thresholds: `≥ 0.98` low-risk draft auto-publish eligible (never bypasses clinical/regulatory verification flag); `0.85–0.9799` → human review; `< 0.85` → needs correction/manual review.
- `services.py`:
  - Submission creation, draft `Medicine` + `MedicineVariant` creation, `MedicineRevision` snapshot creation on every approve/edit, reviewer approve/reject actions.
- `tasks.py`:
  - `process_catalogue_submission(submission_id)` (idempotent state transitions).
  - `process_catalogue_import_job(job_id)` (chunked Excel/CSV processing).

#### 3.2 Scheduled & Async Celery Tasks
- `compliance.tasks.check_expiring_documents` (daily Beat) → generates expiry alerts.
- `inventory.tasks.check_low_stock_and_expiry` (daily Beat) → notifies pharmacies.
- `inventory.tasks.process_inventory_import` (on upload).
- `notifications.tasks.send_otp_notification` / `send_email_notification` (retried with exponential backoff, never rolls back domain transactions).
- `subscriptions.tasks.send_renewal_reminders` & `reconcile_subscription_statuses` (daily Beat).
- `medicine_catalog.tasks.generate_medicine_thumbnails` (on image upload).

#### Exit Criteria for Deliverable 3
- Duplicate submission test (`Paracetamol 500mg Tablet` vs `PARACETAMOL 500 MG TAB`) flags existing match instead of creating a second master record.
- Branded-product guard test ensures two distinct brands with identical composition stay separate.
- Every approved/edited medicine writes an immutable `MedicineRevision` snapshot.
- Celery tasks are idempotent and safe on retry.

---

### Deliverable 4 — Next.js App Router Frontend (Milestone M9)

**Goal:** Single Next.js + TypeScript application implementing public, auth, pharmacy dashboard, and admin experiences with BFF cookie auth and OpenAPI-generated types.

#### 4.1 Frontend Foundation
- Bootstrap Next.js (App Router, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Zustand, React Hook Form, Zod).
- Generate `src/types/api.ts` from `backend/schema.yml` (`openapi-typescript`).
- Implement `src/app/api/auth/*` BFF handlers for login, refresh, logout, and authenticated proxying to Django with `HttpOnly` cookies.
- Build shared components: `DashboardLayout`, `Sidebar`, `Topbar`, `DataTable`, `StatusBadge`, `MedicineSearch`, `MedicineCard`, `MedicineVariantSelector`, `MedicineImage`, `DocumentUploader`, `DocumentPreview`, `StockEditor`, `BatchForm`, `TaxCalculator`, `LocationPicker`, `SubscriptionCard`, `ConfirmDialog`, `ActivityTimeline`.

#### 4.2 Screens by Route Group
1. **`(public)/`**: Landing page (`/`), `/pricing`, `/about`, `/contact`, public store page `/store/[slug]` (with downloadable QR code & verified badge when applicable).
2. **`(auth)/`**: `/register`, `/login`, `/verify-otp`, `/forgot-password`.
3. **`(dashboard)/dashboard/`**:
   - Overview KPIs (listed medicines, available stock, low stock, expiring soon, profile completion, compliance status, subscription status, recent activity).
   - Guided onboarding & `/dashboard/profile` (save draft & resume).
   - `/dashboard/compliance` (document upload, preview, expiry badges, rejection reasons, replacement upload, registered pharmacists).
   - `/dashboard/catalogue` (search/filter, variant preview, guided "Add to store" flow, submit new medicine).
   - `/dashboard/inventory` & `/dashboard/batches` (filters, pricing, stock adjustments with movement reason, Excel import/export).
   - `/dashboard/pricing` (tax category view & server-backed tax calculator preview).
   - `/dashboard/staff`, `/dashboard/reports`, `/dashboard/subscription`, `/dashboard/settings`.
4. **`(admin)/admin/`**: Dashboard, pharmacies list/suspend, verification queue (signed document preview + approve/reject), catalogue & review queue, manufacturers, taxation/GST revisions, subscriptions & payments, audit logs.

#### 4.3 Frontend Testing
- Vitest + React Testing Library for reusable forms, validators, and table/status components.
- Playwright E2E covering the full two-pharmacy pilot scenario.

---

### Deliverable 5 — Dockerization, CI/CD, Security Hardening & Pilot Launch (Milestone M10)

**Goal:** Reproducible local and production environments with automated checks and monitoring.

- `docker-compose.yml` (local dev): `postgres` (`postgres:16` with `pg_trgm` / PostGIS image), `redis`, `backend`, `celery-worker`, `celery-beat`, `frontend`.
- `docker-compose.prod.yml`: Gunicorn/Uvicorn behind `nginx` with TLS, Cloudflare CDN/WAF headers, Sentry DSN, structured JSON logging.
- `.env.example` documenting every required backend, frontend, storage, OTP, email, payment, and map variable (no real secrets).
- CI pipeline (GitHub Actions):
  - Backend: lint (`ruff`), `makemigrations --check`, `pytest` against PostgreSQL service container.
  - Frontend: typecheck (`tsc --noEmit`), lint, unit tests (`vitest`), `next build`.
- Security checklist before pilot:
  - Private R2/S3 bucket policy verified (no public read on legal documents).
  - Admin MFA enabled; Django admin obscured/restricted.
  - Webhook HMAC signature verification tested with invalid/replayed payloads.
  - Rate limiting active on auth, OTP, and search endpoints.
  - Database backups + restore drill tested.
  - Legal/regulatory counsel sign-off on `ComplianceRequirement` seed data, `TaxCategory` GST rates, privacy policy, and DPDP terms.

---

## 3. Master Acceptance Test — Two-Pharmacy Pilot

Every deliverable culminates in passing this end-to-end scenario:

1. **Pharmacy A** registers → verifies email/phone → uploads licences & GST doc → admin verifies → activates subscription → searches `Paracetamol 500 mg` → adds central variant to inventory at MRP ₹55 / selling price ₹45 → adds Batch `A-001` with 20 units.
2. **Pharmacy B** registers independently → completes legal docs → admin verifies → activates subscription → searches `Paracetamol 500 mg` → selects the **exact same `MedicineVariant` ID** → sets selling price ₹48 → adds Batch `B-001` with 12 units.
3. **Assertions:**
   - Only **one** `Medicine` and `MedicineVariant` record exists for Paracetamol 500 mg.
   - Pharmacy A has 20 sellable units at ₹45; Pharmacy B has 12 sellable units at ₹48.
   - Pharmacy A cannot read Pharmacy B's inventory, purchase price, stock movements, or private legal documents (HTTP 403/404).
   - Both have distinct `/store/[slug]` public URLs and QR codes exposing only public fields.
   - Both manage subscriptions independently.
   - Expiring or adjusting stock in Pharmacy A does not affect Pharmacy B.

---

## 4. Key Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Duplicate master medicines during ingestion | Normalized keys + `pg_trgm` fuzzy candidate matching + mandatory human review for 85–97.99% band + strict brand/composition non-merge guard |
| Concurrent stock overselling | `transaction.atomic()` + `select_for_update()` on `InventoryBatch` + DB `CheckConstraint`s |
| Cross-tenant data leak | Centralized `PharmacyScopedQuerysetMixin`, never trusting client `pharmacy_id`, automated cross-tenant tests for every viewset |
| Legal document exposure | Private bucket + short-lived signed URLs + `AuditLog` on document access |
| Premature regulatory assumptions | Data-driven `ComplianceRequirement` and `TaxRateRevision` with effective dates; flagged for Indian legal/CA sign-off |
| Frontend/backend schema drift | Single source of truth via `drf-spectacular` → `openapi-typescript` generated types in CI |

---

## 5. Immediate Next Step

When ready to begin implementation, start with **Deliverable 1** (`backend/` scaffold, `config/` split settings, `common/` utilities, all 12 Django app models, migrations, `seed_initial_data`, and model/constraint tests) alongside a local `docker-compose.yml` for PostgreSQL and Redis.
