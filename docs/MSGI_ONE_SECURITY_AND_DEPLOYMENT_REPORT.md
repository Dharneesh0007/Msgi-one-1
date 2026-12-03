# MSGI One — Security Remediation & Staging Deployment Report

**Date:** 2026-11-27  
**Repository Root:** `c:\Users\kalyaanasundar.a\Downloads\Msgi-one-1-deploy-staging-hosted (1)\Msgi-one-1-deploy-staging-hosted`

---

## 1. New Migrations Created & Applied to Staging

| Migration | Status | Summary |
| :--- | :---: | :--- |
| `supabase/migrations/20261127000001_least_privilege_grants_and_rls.sql` | **APPLIED (Staging)** | Revoked `PUBLIC`/`anon` privileges (`0` `anon` privileges remain); revoked `TRUNCATE`/`TRIGGER`/`REFERENCES` from `authenticated`; granted `USAGE ON SCHEMA public`; enabled RLS + policies on `roles`, `skills`, `user_skills`; added RLS policies to the 9 RLS-enabled tables that had `0` policies; granted least-privilege DML (`SELECT` / `INSERT` / `UPDATE` / `DELETE` per table role) to `authenticated`. |
| `supabase/migrations/20261127000002_fix_user_roles_rls_recursion.sql` | **APPLIED (Staging)** | Fixed PostgreSQL `infinite recursion detected in policy for relation "user_roles"` by introducing `SECURITY DEFINER` `public.is_admin(uuid)` and updating `user_roles_select` and `admin_audit_logs` policies. |

**Post-Migration Staging Verification:**
- `TABLES_WITHOUT_RLS`: `[]` (**0 of 38**)
- `TABLES_WITH_ZERO_POLICIES`: `[]` (**0 of 38**)
- `ANON_PRIVILEGES_COUNT`: **0**

---

## 2. Audit of the 3 Tables Without RLS & 9 Tables Without Policies

1. **`roles` (was `rls=False`):** Reference lookup (`id`, `description`). Enabled RLS + `SELECT` for `authenticated`.
2. **`skills` (was `rls=False`):** Reference skill taxonomy (`id`, `name`, `category`). Enabled RLS + `SELECT` for `authenticated`.
3. **`user_skills` (was `rls=False`):** User-owned skill records (`user_id`, `skill_id`). Enabled RLS + `SELECT` for `authenticated` + `ALL` restricted to `auth.uid() = user_id`.
4. **9 Tables with `rls=True, policies=0` (fixed in `20261127000001`):** `admin_audit_logs` (admin-only via `is_admin`), `faculty_profiles`, `recruiter_profiles` (owner/admin only, protecting `corporate_email`), `projects`, `project_members`, `startups`, `startup_connection_requests`, `impact_programmes`, `volunteer_interests`.

---

## 3. Live 5-Role + `anon` Database Isolation Test Results (Staging)

Executed against live staging PostgreSQL inside a rolled-back transaction (`SET LOCAL ROLE anon` / `SET LOCAL ROLE authenticated` + `set_config('request.jwt.claim.sub', ...)`):

| Test | Outcome | Verified Behaviour |
| :--- | :---: | :--- |
| `TEST_1_ANON_BLOCKED` | **PASS** | `anon` rejected (`InsufficientPrivilegeError`) on `users`, `notifications`, `roles`, `jobs`. |
| `TEST_2_STUDENT_ISOLATION` | **PASS** | Reads own `notifications` (`1`), sees `0` of alumni's; `UPDATE` on another user's `users` row affects `0` rows; `INSERT` into `admin_audit_logs` rejected. |
| `TEST_3_ALUMNI_ISOLATION` | **PASS** | Reads own `user_preferences` (`1`), sees `0` of student's. |
| `TEST_4_FACULTY_ISOLATION` | **PASS** | Inserts/reads own `faculty_profiles` (`1`), sees `0` of student's `notifications`. |
| `TEST_5_RECRUITER_ISOLATION` | **PASS** | Inserts/reads own `recruiter_profiles` (`1`), sees `0` of student's `notifications`; student sees `0` of recruiter's `recruiter_profiles` (`corporate_email` protected). |
| `TEST_6_ADMIN_OPERATIONS` | **PASS** | Admin assigned in `user_roles` inserts/reads `admin_audit_logs` (`1`). |

---

## 4. Status Classification Matrix

| Capability | Classification | Evidence / Notes |
| :--- | :---: | :--- |
| **PostgreSQL Migrations, Least-Privilege Grants & 38-Table RLS** | **1. Implemented and verified** | All 6 migrations applied; `0` tables without RLS; `0` tables with `0` policies; 5-role + `anon` live tests pass. |
| **ES256 JWKS Auth & Strict SSL (`prod-ca-2021.crt`)** | **1. Implemented and verified** | Live JWKS (`1` key), `SELECT 1` (`1`), `/api/v1/ready` (`200 connected`), `test_security_hardening.py` pass. |
| **Backend Unit/API/Persistence Suite** | **1. Implemented and verified** | `pytest tests/ -q` → **118 passed**; `ruff check src/db/session.py src/core/config.py` → `0` errors; `ruff check src/ --select F821` → `0` errors. |
| **AI Command Centre (Deterministic + Mocked Gemini + RAG)** | **1. Implemented and verified** (offline) / **3. Blocked** (live Gemini) | `15/15` AI evals + `test_ai_stage5.py` pass. Live Gemini requires `GEMINI_API_KEY` and `AI_PROVIDER=gemini` in `services/api/.env`. |
| **Mobile Supabase Staging Config** | **2. Implemented but not live verified** | `apps/mobile/eas.json` (`staging`/`preview` profiles) uses only `EXPO_PUBLIC_SUPABASE_URL` & `EXPO_PUBLIC_SUPABASE_ANON_KEY`; added [apps/mobile/.env.example](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/.env.example). No backend secrets in mobile. |
| **Android Build & Play Store Release** | **2. Implemented** (Expo Doctor `18/18`, `tsc` `0`) / **3. Blocked** (API 36+ & EAS signing) | `edu.msgi.one` configured in `app.json` & `eas.json`; Play Store late-2026 requires Android API 36+ target and EAS keystore/Google Play service account credentials. |

---

## 5. Exact Test Commands & Results

- `python -m pytest tests/ -q` → **exit code `0`** (**118 passed**)
- `python -m ruff check src/db/session.py src/core/config.py` → **exit code `0`** (`All checks passed!`)
- `python -m ruff check src/ --select F821` → **exit code `0`** (`All checks passed!`)
- `python -m src.ai.evaluation` → **exit code `0`** (**15/15 Passed**)
- `npx tsc --noEmit` (in `apps/mobile`) → **exit code `0`** (`0` errors)
- `npx expo-doctor` (in `apps/mobile`) → **exit code `0`** (**18/18 checks passed**)

---

## 6. Action Required From You (External Credentials Only)

1. **Live Gemini AI:** Add `GEMINI_API_KEY=<your-key>` and set `AI_PROVIDER=gemini` in `services/api/.env`.
2. **Mobile Local/Staging `.env`:** Copy `apps/mobile/.env.example` to `apps/mobile/.env` and set `EXPO_PUBLIC_SUPABASE_URL` and `EXPO_PUBLIC_SUPABASE_ANON_KEY` (found in Supabase Dashboard → **Project Settings → API**).
3. **Android Release Signing:** Supply EAS credentials / `./google-services-key.json` and approve upgrading Expo SDK / Android `targetSdkVersion` to `36+` before Play Store submission.
