# MSGI One — Complete Demo Ecosystem Data & Functionality Completion Report

**Date:** 2026-12-03  
**Environment:** Development (`http://localhost:8081` + `http://localhost:8000` + Supabase PostgreSQL)  
**Frozen Android APK:** `a95a7169-d48b-4730-bcfd-921500e4b8fae` (Untouched)

---

## 1. Initial Defect Inventory & Root Causes

1. **Global Connect (`0 Mapped`):** `AlumniMap.web.tsx` initialized `focusMode='india'` and `public.alumni_locations` had not yet been reconciled to the 8-country distribution (`India: 7, US: 3, UK: 2, Germany: 2, Singapore: 2, UAE: 2, Japan: 1, Australia: 1`).
2. **CareerBridge (`0 Internships`, `0 Referrals`):** `public.jobs` contained only 2 regular `full_time` jobs; `jobs_opportunity_type_check` permits `('full_time', 'internship', 'contract', 'part_time')`.
3. **MentorMatch (Missing 3-Category Tabs & 5-per-Category Fixture):** `mentormatch.tsx` lacked the `Career | Higher Studies | Startups` `<GlassTabs>` and `public.mentor_profiles` did not have 5 mentors per category.
4. **Events (`Failed to fetch` & 1 Event):**
   - `EventsRepository.list_upcoming_events` filtered `Event.end_time > now`, hiding past events.
   - `events.tsx` displayed raw `err.message` (`Failed to fetch` when backend restarted) inside a green feedback banner instead of a formatted red error banner.

---

## 2. Idempotent Demo Seed (`scripts/seed_demo_ecosystem.py`)

Strictly gated to `ENVIRONMENT=development` (refuses `staging`/`production`), using deterministic `uuid.uuid5` IDs and `ON CONFLICT DO UPDATE` without modifying real records:
- **Global Connect (20 Synthetic Alumni across 8 Countries):** `India: 7`, `United States: 3`, `Germany: 2`, `Singapore: 2`, `United Arab Emirates: 2`, `United Kingdom: 2`, `Australia: 1`, `Japan: 1`.
- **CareerBridge:** Preserved 2 existing Jobs; seeded **10 synthetic Internships** (`opportunity_type='internship'`) and **10 synthetic Alumni Referrals** (`opportunity_type='full_time'` with explicit `'Alumni Referral • Referrer: ...'` + `'Provenance: synthetic_demo'` tags in `requirements` to satisfy `jobs_opportunity_type_check` without unapproved schema changes).
- **MentorMatch:** Seeded **15 synthetic MentorMatch profiles** (**5 Career**, **5 Higher Studies**, **5 Startups**).
- **Events & Reunions:** Seeded **10 total published events** (8 upcoming + 2 past) across `conference`, `workshop`, `webinar`, `reunion`, and `career_fair`.

---

## 3. Source Files Modified / Created

- `scripts/seed_demo_ecosystem.py` (created)
- `services/api/src/repositories/events_repository.py` (added `include_past: bool = False`)
- `services/api/src/routers/events.py` (added `include_past: bool = Query(False)`)
- `apps/mobile/src/components/map/AlumniMap.web.tsx` (default `focusMode='world'` at `[20, 15], zoom=2` while preserving `Focus India` and `Global Map`)
- `apps/mobile/src/app/(tabs)/opportunities.tsx` (separated `Jobs`, `Internships`, and `Referrals` cleanly)
- `apps/mobile/src/app/(tabs)/mentormatch.tsx` (added `<GlassTabs>` for `Career | Higher Studies | Startups`, `<MSGIGlassCard>`, `View Profile`, and `Request Mentorship`)
- `apps/mobile/src/app/(tabs)/events.tsx` (passes `include_past: true`, uses `<GlassTabs>` and `<MSGIGlassCard>`, and distinguishes red error banners from green confirmation banners)

---

## 4. Verification Evidence & Acceptance Matrix

- **Mobile TypeScript (`Set-Location apps/mobile; npx tsc --noEmit`):** **Passed** (exit code `0`).
- **Backend Regression (`pytest tests/test_health.py tests/test_roles.py tests/test_security.py tests/test_registration_provisioning.py tests/test_security_hardening.py tests/test_demo_and_supabase_auth.py tests/test_alumni.py tests/test_global.py tests/test_jobs.py tests/test_mentors.py tests/test_events.py -q`):** **50 passed, 1 skipped in 2.00s**.
- **Live E2E Verification (`e2e_demo_ecosystem_verify.py` against `http://localhost:8000` + PostgreSQL):**
  - `GLOBAL_CONNECT_COUNTRIES: [('India', 7), ('United States', 3), ('Germany', 2), ('Singapore', 2), ('United Arab Emirates', 2), ('United Kingdom', 2), ('Australia', 1), ('Japan', 1)]` (Total = `20`)
  - `CAREERBRIDGE: regular_jobs=2, internships=10, referrals=10`
  - `MENTORMATCH: total=15, career=5, higher_studies=5, startups=5`
  - `EVENTS_TOTAL: 10`, `EVENTS_REGISTRATION_PERSISTENCE_AND_DUPLICATE_GUARD: PASS`
- **Browser Visual Screenshots:** **UNVERIFIED (Blocked)** due to missing Chrome `DevToolsActivePort` on this machine.
- **Frozen Android APK (`a95a7169-d48b-4730-bcfd-921500e4b8fae`):** Untouched.
