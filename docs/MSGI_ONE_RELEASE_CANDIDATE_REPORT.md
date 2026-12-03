# MSGI One — Release Candidate & Master Staging Acceptance Report

**Report Date**: 2026-11-28  
**Release Candidate Target**: `MSGI-One-Staging` (`https://mwoteosgwhkbcuwrccii.supabase.co`)  
**Overall Release Candidate Status**: **PARTIAL / STAGING-BLOCKED ON SUPABASE AUTH SMTP RATE LIMIT (`429`)**

---

## 1. Executive Summary & Acceptance Status

| Area | Status | Evidence & Scope |
|---|---|---|
| **Hosted Migrations (`20261128000001`–`000003`)** | **PASS** | All 3 applied sequentially on `MSGI-One-Staging`; ledger tables, HNSW index, and `handle_new_auth_user()` with `SET search_path = public, pg_temp` verified. |
| **Hosted Backend Readiness & DB Connectivity** | **PASS** | `/health` → `200`, `/api/v1/ready` → `200` (`database_status="connected"`, `ai_orchestrator_status="ready"`, `persistent_db=true`). |
| **Hosted Supabase Auth Signup Lifecycle** | **BLOCKED** | Real browser signup (`http://localhost:8081/(auth)/register` → `https://mwoteosgwhkbcuwrccii.supabase.co/auth/v1/signup`) returned `429 over_email_send_rate_limit` (Supabase Free-tier built-in SMTP hourly limit). |
| **Local Registration & Auto-Provisioning** | **PASS** | `test_registration_provisioning.py` verified student, alumni, faculty, recruiter, admin escalation prevention, duplicate email (`409`), invalid email/weak password (`422`), `/auth/bootstrap`, onboarding, and login. |
| **Live Gemini API + LangGraph** | **PASS** | `gemini-3.1-flash-lite` verified live (`live_connectivity_verified=True`, `263` tokens, `$5.81e-05`); `gemini-3.8-flash` returned `503 UNAVAILABLE`. |
| **12 Modules & Cross-Module Workflows (Local PG)** | **PASS** | `64/64` Phase 18 API/DB audit + `5/5` cross-module stateful workflows (Alumni→MentorMatch→Accept, Projects, Startups, Impact). |
| **Backend Pytest Suite & Ruff** | **PASS** | **145 passed** (`PYTEST_EXIT:0`, `--ignore=tests/test_live_gemini_acceptance.py`), Ruff core (`F401,F821,E9`) **All checks passed** (`RUFF_EXIT:0`). |
| **Frontend TypeScript, ESLint, Expo Doctor & Web Export** | **PASS** | `tsc --noEmit` (`0`), `eslint .` (`0`), `expo-doctor` (`18/18`), `expo export --platform web` (`690` modules). |
| **Browser E2E (Playwright Chrome)** | **PASS** | **2 passed** (`28.13s`, `E2E_EXIT:0`, `api_calls=30`, `unexpected_console_errors=0`) against local auth + live-Gemini backend. |
| **Mobile Native Binary Build (APK/AAB)** | **NOT TESTED** | EAS native cloud build not executed (requires explicit deployment/build approval). |

---

## 2. Phase 1 — Auth Email Delivery Root Cause & Resolution Plan

- **Root Cause**: `MSGI-One-Staging` uses Supabase Free-tier built-in SMTP, which enforces an hourly project-wide email send cap (~2–3 emails/hour). Automated/manual signup attempts exhausted the hourly quota, causing `/auth/v1/signup` to return `429 over_email_send_rate_limit`.
- **Safety Compliance**: Email confirmation was **not** disabled and signup was **not** bypassed or hammered.
- **Required Resolution**:
  1. Configure an authenticated custom SMTP provider (e.g., Resend, Postmark, or SES) in Supabase Dashboard → Authentication → SMTP Settings for `MSGI-One-Staging`, OR wait for the hourly rate limit window to reset.
  2. Verify Supabase Auth Site URL & Redirect URLs include staging web origin and `msgi-one://` deep-link scheme.
  3. Re-run `hosted_registration_acceptance.py` once email delivery is available to complete the 1-user live hosted signup → confirmation → onboarding → login → reload → logout → cleanup cycle.

---

## 3. Twelve-Module Acceptance Matrix

| # | Module | Local PG + API + UI | Hosted Staging | Notes |
|---|---|---|---|---|
| 1 | **Alumni Network** | **PASS** | **PARTIAL** | Local E2E + MentorMatch handoff verified; hosted awaits unblocked Auth user. |
| 2 | **Global Alumni Connect & Map** | **PASS** | **PARTIAL** | `/global/locations` & `/global/chapters` verified locally. |
| 3 | **CareerBridge** | **PASS** | **PARTIAL** | Job listing, skill overlap, student apply (`201`), recruiter `+ Post Job` (`201`) verified locally. |
| 4 | **MentorMatch** | **PASS** | **PARTIAL** | Real mentor names/companies, request (`201`), mentor accept/decline (`200`), student sync verified locally. |
| 5 | **MSGI AI Command Centre** | **PASS** | **PASS** | Live `gemini-3.1-flash-lite` + LangGraph + SqliteSaver + HITL `.with_for_update()` verified. |
| 6 | **Events & Reunions** | **PASS** | **PARTIAL** | Listing, registration, capacity tracking verified locally. |
| 7 | **Collaboration & Innovation Hub** | **PASS** | **PARTIAL** | Seeded projects, UI `Projects` tab, `joinProject` (`201`) verified locally. |
| 8 | **Startup Ecosystem** | **PASS** | **PARTIAL** | Seeded startups, UI `Startups` tab, `requestStartupIntro` (`201`) verified locally. |
| 9 | **Learning Academy** | **PASS** | **PARTIAL** | Catalog, enrollment, `+25%` progress persistence verified locally. |
| 10 | **Communities & Interest Groups** | **PASS** | **PARTIAL** | Listing, join/request access, UI `Groups` tab verified locally. |
| 11 | **Giving & Social Impact** | **PASS** | **PARTIAL** | Programmes, UI `Impact` tab, volunteer registration (`201`) verified locally. |
| 12 | **Institutional Connect & Admin** | **PASS** | **PARTIAL** | `/admin/summary`, `/audit-logs`, `/verifications` RBAC (`403`/`200`) verified locally. |

---

## 4. Security, Config & Dependency Review

- **Stale Project References**: `0` stale references found in `apps/mobile/eas.json`, `app.json`, `.env*`, or `services/api/pyproject.toml` (stale `jndvnbvpwxhfmqgmqxfm` in `eas.json` was fixed).
- **Database Security**: Default-deny RLS enabled on `phase16_*` tables; `handle_new_auth_user()` hardened with `SET search_path = public, pg_temp`; `'admin'` self-assignment blocked in both DB trigger and FastAPI endpoints.
- **Python Dependencies (`pip check`)**: `langsmith` (`0.16.0` / `0.16.2`) requires `uuid-utils<1.0,>=0.12.0`. Installing `uuid-utils==0.20.0` resolved `pip check` (`0` broken requirements), **but** Windows Application Control (WDAC) on this workstation blocked the newly downloaded `_uuid_utils.pyd` native DLL (`ImportError: DLL load failed while importing _uuid_utils`). Restored allow-listed `uuid-utils==1.2.0` locally so all 145 backend tests pass; Linux/Docker CI/staging should resolve `uuid-utils>=0.12.0,<1.0` cleanly.
- **Node Dependencies (`npm audit --omit=dev`)**: Applied surgical `overrides` in `apps/mobile/package.json` (`"tar": ">=7.5.21"`, `"@xmldom/xmldom": ">=0.8.15"`, `"postcss": ">=8.5.23"`), reducing findings from **25 (1 critical, 7 high, 17 moderate)** to **21 (0 critical, 3 high, 18 moderate)** while keeping Expo 52 and React Native 0.76.5 untouched. Remaining 3 high findings are:
  - `decode-uri-component <=0.5.0` via direct `query-string@7.1.3` (not imported in `apps/mobile/src/`; fix requires breaking `query-string@10.0.0`)
  - `image-size 0.6.3 - 2.0.2` in `metro/node_modules/image-size` (build-time asset sizer; upgrading to `2.x` breaks `metro/src/Assets.js` `getImageSize`)
- **Mobile / EAS Build Configuration**: `apps/mobile/app.json` (`edu.msgi.one`, `expo-router`, `expo-secure-store`, `kotlinVersion: 1.9.25`) and `apps/mobile/eas.json` (`development`, `preview`, `staging`, `production` profiles; `MSGI-One-Staging` URL verified) validated; native EAS cloud build not executed without explicit approval.
- **Multi-Replica Note**: LangGraph currently uses `SqliteSaver`; horizontal scaling across multiple backend instances requires switching to `PostgresSaver`.

---

## 5. Remaining Blockers & Actions Requiring User Approval

1. **Configure Custom SMTP (or wait for hourly reset)** on `MSGI-One-Staging` and re-run the single authorized synthetic hosted registration test + cleanup.
2. **Production / Staging Deployment**: Explicitly approve backend/web deployment and EAS mobile build when ready.
3. **Dependency Remediation**: Approve `npm audit fix` / `uuid-utils<1.0` pinning before production release.
