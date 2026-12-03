# MSGI One — Premium Institutional Auth UI Redesign Report

**Date:** 2026-12-02  
**Environment:** Expo Web (`http://localhost:8081`) + FastAPI (`http://localhost:8000`)  
**Frozen Android APK:** `a95a7169-d48b-4730-bcfd-921500e4b8fae` (Untouched)

---

## 1. Reference-Based Design Decisions

- **Primary Visual Reference:** Reference 2 (white-and-gold `MSGI One` wordmark, institutional identity header, *The Intelligent Alumni Ecosystem* tagline, dark navy protective scrims, rounded pill CTAs, and minimal layout without an oversized white card on the initial entry screen).
- **Background Preservation:** Retained the existing MSEC campus aerial photograph (`apps/mobile/assets/msec-campus.jpg`) as the full-screen `ImageBackground`, using top (`rgba(8, 24, 54, 0.78)`) and bottom (`rgba(8, 20, 44, 0.84)`) dark navy scrims so the MSEC campus building remains identifiable in the center while maintaining WCAG AA contrast on all text and buttons.
- **Removed Old Landing Elements:** Removed the circular `M` crest, plain `MSGI ONE` heading, and oversized central white card from the initial welcome screen (`apps/mobile/src/app/(auth)/login.tsx`).

---

## 2. Logo Typography & Color Palette

- **Wordmark (`MSGIOneWordmark`):**
  - `MSGI`: Bold Italic Serif (`Georgia` on iOS/Web, `serif` on Android, `fontWeight: '700'`, `fontStyle: 'italic'`), crisp `#FFFFFF` with subtle drop shadow.
  - `One`: Flowing calligraphic/script italic (`Snell Roundhand` on iOS, `cursive` on Android, `"Brush Script MT", "Segoe Script", "Snell Roundhand", Georgia, cursive` on Web), metallic gold (`#E6C65C`) with a `#D4AF37` underline flourish.
  - Institutional Header: `MEENAKSHI SUNDARARAJAN` / `GROUP OF INSTITUTIONS • CHENNAI` in formal sans-serif.
  - Tagline: *The Intelligent Alumni Ecosystem* in Italic Serif (`#F8FAFC`).
- **Palette:**
  - Deep Navy: `#1A365D` / `#0F2942`
  - Metallic Gold: `#D4AF37` / `#E6C65C`
  - Translucent Navy Pills: `rgba(15, 35, 66, 0.72)` with `rgba(255, 255, 255, 0.42)` border
  - Formal Sans-Serif for all form labels, inputs, buttons, and error banners.

---

## 3. Components & Changed Source Files

### New Reusable Components
- `apps/mobile/src/components/auth/MSGIOneWordmark.tsx` — White-and-gold `MSGI One` wordmark with institutional header and tagline.
- `apps/mobile/src/components/auth/PremiumAuthButton.tsx` — Pill-shaped CTA button (`gold`, `outline`, `navy` variants, `minHeight: 50`).
- `apps/mobile/src/components/auth/RoleSelector.tsx` — Accessible segmented pill selector for `Student`, `Alumni`, and `Admin` (`minHeight: 44`).
- `apps/mobile/src/components/auth/RoleLoginForm.tsx` — Shared role-configured login screen (`← Back`, role badge, compact `MSGIOneWordmark`, role-specific title/subtitle, email/password inputs, Show/Hide toggle, Forgot Password, Sign In, Create Account / Admin security notice, and dev-only demo shortcut).

### Updated / Added Auth Routes & Context
- `apps/mobile/src/app/(auth)/login.tsx` — Redesigned premium welcome & role entry screen.
- `apps/mobile/src/app/(auth)/student-login.tsx` — Student Sign In route (`Continue your academic and career journey.`).
- `apps/mobile/src/app/(auth)/alumni-login.tsx` — Alumni Sign In route (`Reconnect, mentor and grow your professional network.`).
- `apps/mobile/src/app/(auth)/admin-login.tsx` — Admin Sign In route (`Secure institutional administration.`).
- `apps/mobile/src/app/(auth)/_layout.tsx` — Registered `student-login`, `alumni-login`, and `admin-login` with `headerShown: false`.
- `apps/mobile/src/context/AuthContext.tsx` — Added server-side role verification (`expectedRole`) in `signIn` so `Admin Sign In` rejects non-admin accounts and `Alumni Sign In` rejects unverified non-alumni accounts without ever granting privileges client-side.

---

## 4. Verification & Test Results

- **Mobile TypeScript (`Set-Location apps/mobile; npx tsc --noEmit`):** **Passed** (exit code `0`, 0 errors).
- **Expo Web Route Serving (`http://localhost:8081`):** `/`, `/student-login`, `/alumni-login`, `/admin-login`, and `/register` all returned **HTTP 200**.
- **Backend Auth & Security Regression (`pytest tests/test_health.py tests/test_roles.py tests/test_security.py tests/test_registration_provisioning.py tests/test_security_hardening.py tests/test_demo_and_supabase_auth.py -q`):** **24 passed, 1 skipped in 2.95s**.
- **Frozen Android APK (`a95a7169-d48b-4730-bcfd-921500e4b8fae`):** Untouched; no `/api/v1` contract changes.
- **Browser Visual Screenshots (`360x800`, `412x915`, `768x1024`, `1440x900`):** **UNVERIFIED (Blocked)** — `chrome_devtools` MCP could not connect because `C:\Users\dharneesh\AppData\Local\Google\Chrome\User Data\DevToolsActivePort` was not found (Chrome remote debugging not enabled).
