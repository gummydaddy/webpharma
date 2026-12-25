# Final PRD & Technical Architecture

**India-wide Pharmacy SaaS and Medicine Intelligence Platform**

- **Architecture:** Finalized (Modular Monolith)
- **Launch geography:** Pan-India
- **Business model:** Subscription-based SaaS
- **Stack:** Django + Django REST Framework + PostgreSQL/PostGIS + Redis/Celery + Next.js (TypeScript)
- **Product category:** Pharmacy Management SaaS + Shared Medicine Catalogue + Future Pharmacy Marketplace

> **Core architectural decision:** Build a multi-pharmacy platform with a centralized medicine database and independent pharmacy inventory, pricing, stock, and legal profiles.

## Confirmed Decisions

| Decision | Final specification |
| --- | --- |
| Geography | Pan-India |
| Medicine catalogue | Automated creation, normalization, and subsequent review |
| Business model | Subscription-based |
| Account structure | One account per pharmacy, with a single store profile in the initial version (extensible for multi-branch chains later) |

---

## Part 1. Product Architecture

### 1. Product Definition

Provide independent pharmacies with standardized digital infrastructure without requiring each pharmacy to build and maintain its own website.

Each pharmacy receives:
- Digital pharmacy profile
- Unique public URL (`/store/[slug]`)
- QR code
- Legal document repository
- Pharmacy-specific medicine catalogue
- Independent inventory and batch management
- Pricing and GST configuration
- Location and business information
- Subscription-based management dashboard

The platform maintains a **shared medicine intelligence database**:
1. Pharmacy A adds Paracetamol 500 mg.
2. Pharmacy B searches for Paracetamol 500 mg and selects the existing central product.
3. Pharmacy B sets its own selling price, stock, and batches.
4. Product information is shared; commercial and operational information remains private to each pharmacy.

### 2. Product Boundaries

The first release does **not** process customer medicine purchases.

| Phase | Scope |
| --- | --- |
| **MVP – Included (Pharmacy Infrastructure)** | Pharmacy registration & profiles, legal document management, automated medicine catalogue, inventory & batches, pricing & tax configuration, pharmacy dashboards, subscription management, public pharmacy pages |
| **Phase 2 – Planned (Pharmacy Intelligence)** | Advanced search, expiry & stock intelligence, analytics, inventory reports, public medicine availability, advanced compliance workflows |
| **Phase 3 – Planned (Customer Marketplace)** | Customer accounts, prescription processing, orders & payments, pharmacy fulfilment, billing, delivery integrations |

> **Regulatory boundary:** A public medicine catalogue does not automatically mean a medicine is available for online sale. Any future marketplace must enforce applicable drug schedules, dispensing, prescription, and licensing requirements independently.

---

## Part 2. Technology Stack

| Layer | Selected technology |
| --- | --- |
| Frontend | Next.js App Router (TypeScript) |
| Backend | Django + Django REST Framework |
| Database | PostgreSQL + PostGIS |
| Cache / Broker | Redis |
| Background jobs | Celery + Celery Beat |
| Search (MVP) | PostgreSQL + `pg_trgm` + Full-Text Search (GIN) |
| Search (Future) | OpenSearch |
| File storage | Cloudflare R2 / AWS S3 (separate public & private areas) |
| Authentication | JWT (refresh rotation / HttpOnly BFF cookies) + OTP |
| Payments | Razorpay (or suitable Indian payment provider) |
| Maps | Google Maps / Mapbox |
| UI | Tailwind CSS + shadcn/ui |
| Server / Client state | TanStack Query / Zustand |
| Forms & validation | React Hook Form + Zod |
| Deployment | Docker + Nginx |
| Monitoring | Sentry |

**Why this architecture:** Modular monolith over microservices; single PostgreSQL database over multiple databases initially; Redis for temporary/high-frequency state; R2/S3 for media and legal docs; OpenSearch deferred until search scale warrants it.

### High-Level System Diagram

```mermaid
flowchart TB
  subgraph Clients
    PO[Pharmacy Owners & Staff]
    PV[Public Visitors]
    PA[Platform Administrators]
  end

  FE[Next.js Application]
  API[Django REST Framework API]

  subgraph Domains["Modular Monolith Domains"]
    ACC[Accounts & Auth]
    PH[Pharmacy Management]
    CMP[Compliance]
    CAT[Medicine Catalogue]
    INV[Inventory & Batches]
    TAX[Taxation]
    SUB[Subscriptions]
  end

  DB[(PostgreSQL + PostGIS)]
  REDIS[(Redis)]
  S3[(Private / Public R2 or S3)]
  CW[Celery Workers & Beat]
  MSG[SMS / Email / WhatsApp]
  OS[(Future OpenSearch)]

  PO --> FE
  PV --> FE
  PA --> FE
  FE --> API
  API --> Domains
  Domains --> DB
  Domains --> REDIS
  Domains --> S3
  API --> CW
  CW --> DB
  CW --> REDIS
  CW --> S3
  CW --> MSG
  DB -.-> OS
```

---

## Part 3. Django Project Structure

```text
pharmacy_platform/
├── manage.py
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── config/
│   ├── __init__.py
│   ├── urls.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── celery.py
│   └── settings/
│       ├── base.py
│       ├── development.py
│       └── production.py
├── apps/
│   ├── accounts/          # User registration, login, OTP
│   ├── pharmacies/        # Pharmacy profiles, hours, staff, ownership
│   ├── compliance/        # Licences, documents, pharmacists, state rules
│   ├── medicine_catalog/  # Shared medicine DB, variants, ingredients, ingestion
│   ├── manufacturers/     # Manufacturer records
│   ├── inventory/         # Pharmacy listings, batches, stock movements
│   ├── taxation/          # GST, HSN, tax revisions, calculation service
│   ├── subscriptions/     # Plans, subscriptions, payments, webhooks
│   ├── locations/         # Geographic data & discovery
│   ├── notifications/     # SMS, email, alerts
│   ├── analytics/         # Pharmacy reports
│   ├── audit/             # Security & operational audit logs
│   └── public_store/      # Public pharmacy profiles & listings
├── common/
│   ├── permissions/
│   ├── validators/
│   ├── exceptions/
│   ├── storage/
│   └── utilities/
└── tests/
```

Future Phase 3 apps: `orders`, `prescriptions`, `billing`, `deliveries`.

---

## Part 4. Database Design Principles & Core Models

### Principles
1. UUID primary keys for business entities.
2. `DecimalField` for monetary values (never floats).
3. Foreign keys for transactional integrity.
4. DB-level constraints for uniqueness and quantity validation.
5. Consistent `created_at` and `updated_at` timestamps.
6. Soft deletion for important business records.
7. Immutable audit trail for sensitive changes.
8. Strict separation between **shared medicine data** and **pharmacy-specific data**.
9. Effective dates for tax and regulatory configurations.
10. Atomic transactions (`transaction.atomic()` + `select_for_update()`) for stock and financial operations.

### Three-Layer Medicine Data Model
1. **Master Medicine (`medicine_catalog`)**: Paracetamol 500 mg, tablet, manufacturer, composition, images.
2. **Pharmacy Listing (`inventory.PharmacyInventory`)**: Pharmacy A's MRP, selling price, purchase price, listing status, tax category.
3. **Inventory Batches (`inventory.InventoryBatch` + `StockMovement`)**: Batch number, received/available quantity, manufacturing/expiry dates, purchase price, immutable movement ledger.

### Entity Relationship Diagram

```mermaid
erDiagram
  USER ||--o| PHARMACY : owns
  USER ||--o{ OTP_VERIFICATION : verifies
  PHARMACY ||--o{ PHARMACY_STAFF : employs
  PHARMACY ||--o{ PHARMACY_DOCUMENT : maintains
  PHARMACY ||--o{ REGISTERED_PHARMACIST : registers
  PHARMACY ||--o| PHARMACY_TAX_PROFILE : has
  PHARMACY ||--o{ PHARMACY_OPERATING_HOURS : defines
  PHARMACY ||--o{ PHARMACY_INVENTORY : lists
  PHARMACY ||--o{ PHARMACY_SUBSCRIPTION : subscribes

  MEDICINE_CATEGORY ||--o{ MEDICINE : categorizes
  MANUFACTURER ||--o{ MEDICINE : produces
  MEDICINE ||--o{ MEDICINE_VARIANT : has
  MEDICINE ||--o{ MEDICINE_INGREDIENT : contains
  ACTIVE_INGREDIENT ||--o{ MEDICINE_INGREDIENT : identifies
  MEDICINE ||--o{ MEDICINE_REVISION : tracks
  MEDICINE ||--o{ MEDICINE_IMAGE : has

  MEDICINE_VARIANT ||--o{ PHARMACY_INVENTORY : listed_as
  PHARMACY_INVENTORY ||--o{ INVENTORY_BATCH : contains
  INVENTORY_BATCH ||--o{ STOCK_MOVEMENT : records
  TAX_CATEGORY ||--o{ PHARMACY_INVENTORY : classified_by
  TAX_CATEGORY ||--o{ TAX_RATE_REVISION : changes

  CATALOGUE_SUBMISSION }o--o| MEDICINE : creates_or_matches
  SUBSCRIPTION_PLAN ||--o{ PHARMACY_SUBSCRIPTION : defines
  PHARMACY_SUBSCRIPTION ||--o{ SUBSCRIPTION_PAYMENT : receives
  USER ||--o{ AUDIT_LOG : performs
```

### Core Apps & Models Summary
- **accounts:** `User` (custom `AbstractUser`, `USERNAME_FIELD = "email"`, unique `phone`, `email_verified`, `phone_verified`, `is_platform_admin`), `OTPVerification` (hashed code, purpose, expiry, attempts, invalidation).
- **pharmacies:** `Pharmacy` (1:1 owner, slug, status, contact, address, `state_code`, `pincode`, lat/lng → future PostGIS `PointField`, `is_public`), `PharmacyOperatingHours`, `PharmacyStaff` (roles: `pharmacist`, `inventory`, `accountant`, `employee`), plus `PharmacyHoliday` and `PublicStoreSettings`.
- **compliance:** `PharmacyDocument` (`file_key` in private bucket, status workflow, expiry, verifier), `RegisteredPharmacist` (unique state + reg number pending authority check), `ComplianceRequirement` (data-driven central/state/licence rules with effective dates), plus `PharmacyDocumentVersion`.
- **manufacturers:** `Manufacturer` (`name`, `normalized_name`, country, address, website).
- **medicine_catalog:** `Medicine`, `MedicineCategory`, `ActiveIngredient`, `MedicineIngredient`, `MedicineVariant`, `CatalogueSubmission`, `MedicineRevision`, plus `MedicineImage`, `MedicineBarcode`, `CatalogueSource`, `CatalogueImportJob`, `CatalogueReview`.
- **inventory:** `PharmacyInventory` (unique `(pharmacy, medicine_variant)`, non-negative price checks), `InventoryBatch` (`quantity_available <= quantity_received`), `StockMovement` (append-only ledger with types: `purchase`, `sale`, `adjustment_in`, `adjustment_out`, `return`, `damage`, `expiry`, `transfer`).
- **taxation:** `TaxCategory` (HSN code, GST rate, effective dates), `PharmacyTaxProfile` (GSTIN, registration type, state code, invoice prefix), plus `TaxRateRevision`.
- **subscriptions:** `SubscriptionPlan`, `PharmacySubscription`, `SubscriptionPayment`, plus `SubscriptionEvent` (idempotent webhook processing).
- **audit & notifications:** `AuditLog`, `Notification`.

---

## Part 5. Automated Medicine Catalogue Workflow

```mermaid
flowchart TD
  A[Pharmacy submits medicine] --> B[Validate mandatory fields]
  B --> C[Normalize names, strengths & units]
  C --> D[Identify manufacturer]
  D --> E[Match ingredients & dosage form]
  E --> F[Search existing catalogue]
  F --> G{Duplicate match?}
  G -- Yes --> H[Link existing medicine]
  G -- No --> I[Create new draft medicine]
  I --> J[Automated validation & confidence score]
  J --> K{Confidence threshold met?}
  K -- "Yes (low-risk metadata)" --> L[Approve & publish]
  K -- No --> M[Queue for human review]
  M --> L
  M --> N[Reject or request corrections]
```

**Initial confidence thresholds (engineering starting points, not medical validation):**
- `98–100%`: Potential auto-approval for low-risk catalogue metadata, subject to verification rules.
- `85–97.99%`: Human review queue.
- `< 85%`: Manual correction or additional information requested.

> AI confidence cannot establish legal classification, authenticity, safety, or therapeutic equivalence. Two branded products sharing the same composition must **never** be merged solely by ingredient match.

---

## Part 6. API & Authorization Overview

- **Base URL:** `https://api.yourplatform.com/api/v1/`
- **Conventions:** UUID identifiers, pagination, ISO 8601 timestamps, standardized `{ success, message, data, meta }` / `{ success, message, errors }` envelopes, OpenAPI via `drf-spectacular`, idempotency keys for sensitive writes.
- **Endpoint groups:**
  - `/auth/*` — register, verify email/OTP, login, refresh, logout, forgot password, me
  - `/pharmacies/*` & `/public/stores/{slug}/*` — profile, completion, media, location, hours, public listings
  - `/compliance/*` & `/admin/compliance/*` — requirements, documents (presigned uploads), pharmacists, verification queue
  - `/medicines/*`, `/manufacturers/`, `/catalogue/*` — browse, search, barcode lookup, submissions, imports, review queue (no direct `PATCH /medicines/{id}/` for pharmacy owners)
  - `/inventory/*` — listings, pricing, batches, adjustments, movements, low-stock, expiring, Excel import/export
  - `/taxation/*` — categories, HSN lookup, pharmacy tax profile, server-side calculation
  - `/subscriptions/*` & `/webhooks/payment-provider/` — plans, current, checkout, cancel, payments, invoices, signed webhooks
  - `/admin/*` — dashboard, pharmacies, users, compliance, catalogue, reviews, inventory stats, subscriptions, payments, taxation, audit logs

### Pharmacy Tenant Isolation & Access Matrix
Every pharmacy-scoped queryset derives the pharmacy from the authenticated owner or active staff membership—never from a client-supplied `pharmacy_id`.

| Resource | Owner | Pharmacist | Inventory Manager | Accountant |
| --- | --- | --- | --- | --- |
| Store profile | Full | View | View | View |
| Legal documents | Full | Limited | No | No |
| Medicine catalogue | Use | Use | Use | View |
| Inventory | Full | View/update | Full | View |
| Purchase price | Full | Restricted | Full | View |
| Tax settings | Full | No | No | View |
| Subscription | Full | No | No | No |
| Audit logs | Full | Limited | Limited | Limited |

**Subscription enforcement:** Enforced server-side via permission/entitlement classes (`HasActiveSubscription` + plan feature limits). Never block access to a pharmacy's own legal documents or record exports when a subscription expires—use read-only access + grace period for operational data.

---

## Part 7. Next.js Frontend Structure

Route groups in a single Next.js App Router project:
- `(public)/` — `/`, `/pricing`, `/about`, `/contact`, `/store/[slug]`
- `(auth)/` — `/register`, `/login`, `/verify-otp`, `/forgot-password`
- `(dashboard)/dashboard/` — overview, `profile`, `compliance`, `catalogue`, `inventory`, `batches`, `pricing`, `reports`, `staff`, `subscription`, `settings`
- `(admin)/admin/` — `dashboard`, `pharmacies`, `verification`, `catalogue`, `submissions`, `taxation`, `subscriptions`, `audit`

Shared layers: `components/`, `features/`, `hooks/`, `lib/` (`api`, `auth`, `validation`, `utilities`), `stores/`, `types/` (generated from Django OpenAPI schema), `config/`.

---

## Part 8. Security, Storage, Search & Compliance

- **Storage:** Public prefix (`pharmacy-logos/`, `pharmacy-covers/`, `medicine-images/`) vs private bucket/prefix (`pharmacy-documents/`, `pharmacist-certificates/`, `gst-documents/`, `identity-documents/`) with short-lived signed URLs, MIME/size validation, malware scanning, encryption, and access auditing.
- **Search (MVP):** PostgreSQL `pg_trgm` + full-text search + GIN indexes; ranked: exact barcode → exact variant → exact brand → exact generic+strength → composition → fuzzy match.
- **Security:** JWT refresh rotation / HttpOnly BFF cookies, hashed rate-limited OTPs, object-level permissions, tenant isolation, Django password hashing, DB encryption & backups, MFA for admins, signed webhooks, comprehensive `AuditLog` (excluding secrets/OTPs/passwords).
- **Pan-India regulatory checkpoints (validate with counsel pre-launch):** Drugs & Cosmetics Act 1940, Drugs Rules 1945, pharmacist/licensing rules, Schedule H/H1/X restrictions, online sale rules, GST & invoicing, Consumer Protection, DPDP Act, state FSDA rules.

---

## Part 9. Infrastructure, Milestones & Acceptance Criteria

### Initial Production Sizing (Estimates)
- Django API: 2–4 vCPU, 4–8 GB RAM
- Next.js: 2 vCPU, 2–4 GB RAM
- Celery worker: 2 vCPU, 4 GB RAM
- PostgreSQL (managed): 2–4 vCPU, 8 GB RAM
- Redis (managed): 1–2 GB
- Storage: R2/S3 (scalable)
- Environments: Development, Staging, Production (no real legal docs or customer data in dev)

### MVP Milestones (12–16 calendar weeks with 3–4 engineers)
- **M1:** Django project, PostgreSQL, authentication
- **M2:** Pharmacy registration and profile
- **M3:** Compliance documents and admin verification
- **M4:** Medicine master catalogue
- **M5:** Automated catalogue ingestion and duplicate detection
- **M6:** Pharmacy inventory and batch management
- **M7:** Pricing and taxation
- **M8:** Subscription and payment integration
- **M9:** Next.js dashboard, public profile, and QR code
- **M10:** Testing, security, deployment, and pilot

### Pilot Acceptance Criteria (Two Independent Pharmacies)
- **Pharmacy A:** Registers → uploads licences/GST → verified → searches Paracetamol 500 mg → adds to inventory at ₹45 → adds 20 units.
- **Pharmacy B:** Registers independently → completes legal docs → searches Paracetamol 500 mg → selects the **same** central variant → adds to inventory at ₹48 → adds 12 units.
- **Validation:** Same `MedicineVariant` referenced; zero central duplication; independent stock & pricing; complete cross-tenant isolation (purchase price & private documents); separate public store profiles; independent subscription management.

---

## Part 10. Recommended Build Order
1. **Django database implementation:** Complete models, migrations, constraints, indexes, and seed data.
2. **Backend API implementation:** Serializers, service layers, permissions, viewsets, and OpenAPI documentation.
3. **Catalogue ingestion engine:** Medicine normalization, duplicate detection, confidence scoring, and review workflows.
4. **Next.js frontend:** Registration, pharmacy dashboard, inventory, compliance, and admin interfaces.
5. **Deployment package:** Docker Compose, environment configuration, Celery, Redis, PostgreSQL, and production deployment.
