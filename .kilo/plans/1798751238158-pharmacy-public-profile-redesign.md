# Pharmacy Public Profile & Discovery Platform Redesign

## Overview
Redesign the public-facing pharmacy storefront, add a public pharmacy discovery directory, enhance pharmacy owner profile management, and create a seamless QR code/share flow. All entry points use consistent "View Profile" / "Open Pharmacy" buttons.

---

## 1. Public Store Profile Page Redesign (`/store/[slug]`)

### Current State
- Basic card layout with name, description, location, contact, QR code, medicine list
- No operating hours, no cover image display, no social sharing, no "Contact" actions

### Target Design (based on reference screens)
- **Hero section**: Cover image (if set), pharmacy name, verification badge, rating/reviews placeholder
- **Action bar**: Call, WhatsApp, Directions, Share buttons (sticky on mobile)
- **About section**: Description, operating hours (from `PharmacyOperatingHours`), business type
- **Contact section**: Address with map link, phone, WhatsApp, email (respecting `PublicStoreSettings` visibility)
- **Medicine catalogue**: Improved layout with search/filter, category grouping
- **SEO**: Enhanced metadata, Open Graph, structured data (LocalBusiness schema)

### API Changes
- Extend `PublicStoreProfileView` to include:
  - `operating_hours` (from `PharmacyOperatingHours`)
  - `cover_image` (already in model, add to response)
  - `latitude`/`longitude` for map link
  - `business_type`
- Add `PublicStoreSettings` fields to response: `show_operating_hours`, etc.

### Frontend Files
- `frontend/src/app/(public)/store/[slug]/page.tsx` — complete rewrite
- `frontend/src/lib/domains.ts` — add `getDirectionsUrl()`, `getCallUrl()`, `getWhatsAppUrl()`, `getShareUrl()`
- New components: `StoreHero`, `StoreActionBar`, `OperatingHours`, `MedicineCatalogue`, `StoreContact`

---

## 2. Pharmacy Listing / Directory Page (`/pharmacies` or `/stores`)

### New Page: `/pharmacies` (public)
- **Search/filter bar**: Query (name/medicine), location (city/district/pincode), radius, open now filter
- **View toggle**: List view / Grid view / Map view
- **Pharmacy cards**: Name, verification badge, distance, city, rating, primary action "View Profile" → `/store/[slug]`
- **Map view**: Leaflet/MapLibre with markers, click marker → sidebar with "View Profile"
- **Pagination/infinite scroll**
- **URL state**: Shareable filter URLs

### API: New endpoint `GET /api/v1/public/stores/`
- Query params: `q` (search), `city`, `district`, `state_code`, `pincode`, `lat`, `lng`, `radius_km`, `open_now`, `page`, `page_size`
- Returns paginated list with distance calculation (PostGIS or Haversine)
- Only `is_public=True` and `verification_status=VERIFIED` pharmacies

### Backend Files
- `backend/apps/public_store/views.py` — add `PublicStoreListView`
- `backend/apps/public_store/serializers.py` — new `PublicStoreListSerializer` (lightweight)
- `backend/apps/public_store/urls.py` — add list route
- `backend/apps/pharmacies/models.py` — add PostGIS `PointField` for lat/lng (optional, can use Haversine in Python)

### Frontend Files
- `frontend/src/app/(public)/pharmacies/page.tsx` — main directory page
- `frontend/src/components/pharmacy/PharmacyCard.tsx` — reusable card
- `frontend/src/components/pharmacy/PharmacyList.tsx` — list/grid container
- `frontend/src/components/pharmacy/PharmacyMap.tsx` — map view
- `frontend/src/components/pharmacy/PharmacyFilters.tsx` — filter sidebar
- `frontend/src/lib/api.ts` — add `fetchPharmacies()` function

---

## 3. Pharmacy Owner Dashboard / Profile Management

### Current State
- Dashboard shows "Public Store" link only
- No way to edit public profile settings (description, cover image, visibility toggles)

### Target Design
- **Public Store tab** in dashboard (new route `/dashboard/public-store`)
- **Sections**:
  1. **Preview** — "View Public Profile" button (opens `/store/[slug]` in new tab)
  2. **Profile Editor** — Description, cover image upload, logo upload
  3. **Visibility Settings** — Toggle each `PublicStoreSettings` field
  4. **QR Code** — Display/download QR, regenerate option
  5. **Share** — Copy link, share to WhatsApp/Email
  6. **Analytics** (future) — Views, clicks

### API Changes
- `MyPharmacyView` already supports PATCH for description, logo, cover_image
- Add `PublicStoreSettingsView` (GET/PUT) for visibility toggles
- QR code regeneration endpoint (or reuse existing with cache busting)

### Backend Files
- `backend/apps/pharmacies/views.py` — add `PublicStoreSettingsView`
- `backend/apps/pharmacies/serializers.py` — ensure `cover_image`, `logo` writable
- `backend/apps/public_store/views.py` — add QR regeneration if needed

### Frontend Files
- `frontend/src/app/(dashboard)/dashboard/public-store/page.tsx` — new page
- `frontend/src/app/(dashboard)/dashboard/layout.tsx` — add "Public Store" nav item
- `frontend/src/components/dashboard/PublicStoreEditor.tsx` — form component
- `frontend/src/components/dashboard/QRCodeDisplay.tsx` — QR with download/share
- Update `frontend/src/app/(dashboard)/dashboard/page.tsx` — link to new tab

---

## 4. QR Code / Share Flow

### Current State
- QR code on public store page points to hardcoded `https://webpharma.in/store/<slug>`
- No sharing UI, no scan landing page

### Target Design
- **QR Generation**: Uses `getStoreUrl(slug)` from `domains.ts` (subdomain-aware)
- **QR Display**: On public store page + owner dashboard
- **Download**: PNG/SVG download buttons
- **Share Actions**: Native Web Share API, WhatsApp, copy link
- **Scan Landing**: When QR scanned, opens subdomain URL directly (middleware handles rewrite)
- **Analytics** (optional): Track scans via short link redirect

### API
- `PublicStoreQRCodeView` — already returns SVG, update URL to use `build_public_store_url()`
- Add `?format=png` option for PNG download

### Frontend Files
- `frontend/src/components/ui/QRCodeDisplay.tsx` — reusable QR with download/share
- `frontend/src/lib/domains.ts` — add `getShareUrl()`, `getQRCodeUrl()`
- Update public store page to use new component
- Update owner dashboard to use new component

---

## 5. Consistent "View Profile" / "Open Pharmacy" Buttons

### Button Component
Create `frontend/src/components/ui/PharmacyProfileButton.tsx`:
```tsx
interface Props {
  slug: string;
  pharmacyName: string;
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  icon?: 'external' | 'map' | 'qr';
  className?: string;
}
```
- Uses `getStoreUrl(slug)` for href
- Opens in new tab for external contexts (directory, map)
- Same tab for owner dashboard preview

### Placement
| Location | Component | Variant |
|----------|-----------|---------|
| Directory list/grid card | `PharmacyCard` | `primary` |
| Map marker popup/sidebar | `PharmacyMap` | `primary` |
| Owner dashboard preview | `DashboardOverviewPage` | `outline` |
| Public store page (self) | N/A — current page | — |
| QR scan landing | Auto-redirect via middleware | — |
| Search autocomplete/results | New search component | `secondary` |

---

## 6. Navigation & Routing Updates

### New Routes
- `/pharmacies` — Public directory (add to public nav)
- `/dashboard/public-store` — Owner profile management (add to dashboard nav)
- `/store/[slug]` — Existing, redesigned

### Navigation Updates
- Public header: Add "Find Pharmacies" link to `/pharmacies`
- Dashboard sidebar: Add "Public Store" tab

---

## 7. Data Model Additions

### Pharmacy Model (already has)
- `logo`, `cover_image` — URL fields, need upload integration (R2/S3)
- `latitude`, `longitude` — for map/distance
- `business_type` — display on profile

### PublicStoreSettings (already has)
- Visibility toggles for each section

### New: PharmacyReview (future scope)
- Not in current plan

---

## Implementation Order

1. **Backend API extensions**
   - Public store list endpoint with filters
   - Public store settings CRUD
   - QR code URL fix (use settings)
   - Distance calculation (PostGIS or Python)

2. **Frontend shared utilities**
   - `domains.ts` helpers (directions, call, WhatsApp, share, QR)
   - `PharmacyProfileButton` component
   - `QRCodeDisplay` component

3. **Public store profile page** (`/store/[slug]`)
   - Complete redesign with all sections
   - SEO metadata, structured data

4. **Pharmacy directory page** (`/pharmacies`)
   - List/grid/map views
   - Search, filters, pagination
   - Map integration (Leaflet/MapLibre GL)

5. **Owner dashboard public store tab** (`/dashboard/public-store`)
   - Profile editor
   - Visibility settings
   - QR display/download/share

6. **Navigation integration**
   - Public header "Find Pharmacies"
   - Dashboard sidebar "Public Store"

7. **Polish & Testing**
   - Responsive design
   - Accessibility
   - Cross-browser QR scanning
   - Subdomain middleware integration

---

## Open Questions / Decisions Needed

1. **Map provider**: Leaflet (open source, lighter) vs MapLibre GL (vector tiles, smoother)? Recommendation: **Leaflet** for simplicity, no token needed.

2. **Distance calculation**: PostGIS (requires PostgreSQL extension, accurate) vs Python Haversine (no deps, good enough for <50km)? Recommendation: **Python Haversine** initially, upgrade to PostGIS if scale demands.

3. **Image upload**: Current `logo`/`cover_image` are URL fields. Need R2/S3 upload integration. Use existing `STORAGE_*` config. Add upload endpoints or use presigned URLs.

4. **Search backend**: Simple `icontains` on name/city vs full-text search (PostgreSQL `tsvector`)? Start with **icontains + trigram** (pg_trgm), upgrade later.

5. **QR code format**: SVG (current) + PNG option. Add `?format=png` param to QR endpoint.

6. **Analytics tracking**: Out of scope for now, but add `data-qa` attributes for future event tracking.

7. **Operating hours display**: 12h vs 24h format? Use **12h with AM/PM** for Indian context.

8. **Directory default location**: Use browser geolocation (with fallback to IP-based or major city) for "Near me".

---

## Validation Checklist

- [ ] `/store/[slug]` renders all sections, responsive, accessible
- [ ] `/pharmacies` loads, filters, paginates, map works
- [ ] Owner can edit description, cover, logo, visibility toggles
- [ ] QR code uses correct subdomain URL, downloads as PNG/SVG
- [ ] Share button uses Web Share API + fallbacks
- [ ] "View Profile" button appears consistently across all entry points
- [ ] Subdomain middleware rewrites `/` → `/store/<slug>` on pharmacy subdomain
- [ ] Main domain `/store/<slug>` → 308 redirect to subdomain when `NEXT_PUBLIC_ROOT_DOMAIN` set
- [ ] All existing tests pass + new tests for list endpoint, settings CRUD
- [ ] TypeScript clean, Django check clean

---

## File Inventory (New/Modified)

### Backend
- `backend/apps/public_store/views.py` — add `PublicStoreListView`, update QR URL
- `backend/apps/public_store/serializers.py` — new `PublicStoreListSerializer`
- `backend/apps/public_store/urls.py` — add list route
- `backend/apps/pharmacies/views.py` — add `PublicStoreSettingsView`
- `backend/apps/pharmacies/serializers.py` — ensure cover_image/logo writable

### Frontend
- `frontend/src/app/(public)/pharmacies/page.tsx` — directory page
- `frontend/src/app/(public)/store/[slug]/page.tsx` — redesign
- `frontend/src/app/(dashboard)/dashboard/public-store/page.tsx` — owner management
- `frontend/src/app/(dashboard)/dashboard/layout.tsx` — add nav
- `frontend/src/components/ui/PharmacyProfileButton.tsx` — shared button
- `frontend/src/components/ui/QRCodeDisplay.tsx` — shared QR
- `frontend/src/components/pharmacy/PharmacyCard.tsx`
- `frontend/src/components/pharmacy/PharmacyList.tsx`
- `frontend/src/components/pharmacy/PharmacyMap.tsx`
- `frontend/src/components/pharmacy/PharmacyFilters.tsx`
- `frontend/src/components/dashboard/PublicStoreEditor.tsx`
- `frontend/src/lib/domains.ts` — add helper URLs
- `frontend/src/lib/api.ts` — add `fetchPharmacies()`

### Config
- `.env.example` — add map tile URL if using MapLibre (optional)