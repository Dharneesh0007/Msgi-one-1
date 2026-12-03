# MSGI One — Complete Alumni Data (20), Companies (10), Live Map & CareerBridge Implementation Report

**Date:** 2026-12-03  
**Environment:** Development (`http://localhost:8081` + `http://localhost:8000` + Supabase PostgreSQL)  
**Frozen Android APK:** `a95a7169-d48b-4730-bcfd-921500e4b8fae` (Untouched)

---

## 1. Synthetic Demo Dataset Specification (`scripts/seed_synthetic_20_alumni_10_companies.py`)

- **Provenance & Safety:** Strictly gated to `ENVIRONMENT=development` (refuses `staging`/`production`). Preserves existing `@example.msgi.edu` accounts (`Kenji Sato`, `Ananya Sharma`, `David Chen`, `Yuki Tanaka`) and idempotently reconciles **20 synthetic alumni**, **10 companies**, **2 alumni per company (20 assignments)**, and **20 public demo `alumni_locations` rows**.
- **Country Distribution (Verified PostgreSQL Output):**
  - `India`: 4 (Bengaluru, Hyderabad, Chennai × 2)
  - `Japan`: 4 (Tokyo × 3, Osaka × 1)
  - `Canada`: 2 (Toronto, Montreal)
  - `Germany`: 2 (Munich, Berlin)
  - `Singapore`: 2 (Singapore × 2)
  - `United Arab Emirates`: 2 (Dubai, Abu Dhabi)
  - `United Kingdom`: 2 (London × 2)
  - `United States`: 2 (San Francisco, Seattle)
  - **Total Mapped Alumni:** **20** across **8 Countries**

---

## 2. Backend & Database Changes

- **`services/api/src/repositories/alumni_repository.py`:**
  - Excluded `AlumniProfile.visibility == 'private'` in `search_directory`.
  - Eager-loaded `User.location` so public `city` and `country` appear on directory items.
  - Added `country` filter joining `AlumniLocation` (`is_public == True`).
- **`services/api/src/routers/alumni.py`:**
  - `GET /api/v1/alumni`: Returns `city`, `country`, and explicit `provenance` (`synthetic_demo`, `institutional_verified`, or `user_registered`).
  - `GET /api/v1/alumni/companies`: Aggregates normalized companies from verified, active alumni profiles (`alumni_count > 0`) and joins active CareerBridge jobs.
- **`services/api/src/routers/global_connect.py`:**
  - `GET /api/v1/global/locations`: Uses `min_count=1` so all 8 represented countries (including 2-alumni countries) appear in the country distribution.
- **`services/api/src/routers/users.py`:**
  - `POST /api/v1/users/me/onboard`: When `requested_role == 'alumni'`, idempotently creates a `public.alumni_profiles` record (`visibility='institutional'`) while keeping `is_verified=False` until admin verification.

---

## 3. Frontend Changes

- **`apps/mobile/src/app/(tabs)/network.tsx`:** Queries `verified_only: false` for the `People` directory so newly registered alumni appear immediately (`20 → 21`), displaying `Synthetic Demo`, `✓ Verified`, or `Pending Verification` badges accurately.
- **`apps/mobile/src/app/(tabs)/opportunities.tsx`:** Replaced the old category pills with the shared glassmorphic `<GlassTabs>` (**Jobs | Internships | Referrals**), added category-aware search, preserved `My Apps` and `+ Post` (recruiter/admin), and rendered truthful empty states when `internships` or `referrals` have 0 matching rows.

---

## 4. Verification & Test Evidence

- **Seeder (`services/api/.venv/Scripts/python.exe scripts/seed_synthetic_20_alumni_10_companies.py`):**
  `SEED_COMPLETE: inserted=16, updated=4, total_alumni=20, public_locations=20, distinct_companies=10`
- **Mobile TypeScript (`Set-Location apps/mobile; npx tsc --noEmit`):** **Passed** (exit code `0`).
- **Backend Regression (`pytest tests/test_health.py tests/test_roles.py tests/test_security.py tests/test_registration_provisioning.py tests/test_security_hardening.py tests/test_demo_and_supabase_auth.py tests/test_alumni.py tests/test_global.py -q`):** **32 passed, 1 skipped in 2.16s**.
- **Live E2E Verification (`e2e_20_alumni_dynamic_reg.py` against `http://localhost:8000` + Live Supabase Auth + Live PostgreSQL):**
  - `PEOPLE_COUNT: total=20, items=20`
  - `COMPANIES_COUNT: 10`, `ALL_10_COMPANIES_HAVE_2_ALUMNI: PASS`
  - `GLOBAL_CONNECT: mapped_pins=20, aggregated_sum=20, countries=8`
  - `DYNAMIC_REGISTRATION_COUNT: 20 -> 21`, `NEW_ALUMNI_NOT_AUTO_VERIFIED: PASS` (temporary test user cleaned up after verification)
  - `CAREERBRIDGE_JOBS: all=2, full_time=2, internships=0`
- **Browser Visual Screenshots:** **UNVERIFIED (Blocked)** in automated browser tooling due to missing Chrome `DevToolsActivePort` on this machine.
- **Frozen Android APK (`a95a7169-d48b-4730-bcfd-921500e4b8fae`):** Untouched.
