# MSGI One — Reference-Based Home Dashboard Redesign Report

**Date:** 2026-12-03  
**Target Screen:** Post-login Home / Dashboard (`apps/mobile/src/app/(tabs)/index.tsx` & `apps/mobile/src/app/(tabs)/_layout.tsx`)  
**Frozen Android APK:** `a95a7169-d48b-4730-bcfd-921500e4b8fae` (Untouched)

---

## 1. Current Dashboard vs Redesigned Dashboard

- **Previous Layout:** Single-column vertical stack with a solid navy top header bar (`Dashboard`), dark navy welcome banner, 3D constellation card, 2-card quick navigation row, and bottom tab bar even on wide desktop viewports.
- **Redesigned Layout (Reference 2 Alignment):**
  - **Left Vertical Navigation Sidebar (`SidebarNav`):** Dark navy institutional sidebar (`#0D2552` → `#091B3D`) with the white-and-gold `MSGIOneWordmark` at the top and all 13 institutional modules (`Home`, `AI Assistant`, `Alumni Network`, `Global Connect`, `CareerBridge`, `MentorMatch`, `Events`, `Innovation Hub`, `Startup Hub`, `Learning Academy`, `Communities`, `Social Impact`, `Institutional Connect`).
  - **Top White Header (`DashboardHeader`):** Clean white bar with pill search input (`Search alumni, jobs, events, groups...`), live notification bell with unread badge, and top-right user profile summary pill.
  - **Main Content Grid:**
    - `Welcome to MSGI One, [First Name]! 👋` + `Your AI-powered gateway to the MSGI community`.
    - 5 compact summary `StatCard`s (`Alumni Worldwide`, `Countries`, `Mentors`, `Active Jobs`, `Upcoming Events`).
    - 2-card featured row: **Hero Banner (`FeatureBannerCard`)** using the existing **MSEC campus photograph (`apps/mobile/assets/msec-campus.jpg`)** (instead of the 4-person photo from the reference) with `Meet • Mentor • Grow` + `Discover Now →` gold CTA, paired with **MSGI AI Assistant (`AiAssistantCard`)** + `Chat with MSGI AI →`.
    - **Recommended for You (`RecommendationGrid`):** 5 compact white cards (`Find a Mentor`, `Explore Jobs`, `Upcoming Events`, `Learning Paths`, `Join Communities`).
    - Preserved live MentorMatch, Upcoming Events, Extended Services Hub (7 modules), and Mentorship Request modal below.
  - **Right Panel:**
    - `ProgressPanel` (`Your Progress` with dynamic completion percentage and 4 clickable milestones: `Complete Profile`, `Add Skills`, `Set Career Goal`, `Find a Mentor`).
    - `ActivityFeed` (`Activity Feed` displaying live `notifications` when available or safe institutional highlights, plus `View All →`).

---

## 2. Navigation Mapping

| Sidebar Item | Target Action / Route |
|---|---|
| Home | Scrolls to top of Home Dashboard |
| AI Assistant | `/(tabs)/ai` |
| Alumni Network | `/(tabs)/network` |
| Global Connect | `/(tabs)/map` |
| CareerBridge | `/(tabs)/opportunities` |
| MentorMatch / Events | Scrolls to live MentorMatch / Events sections |
| Innovation Hub / Startup Hub / Learning Academy / Communities / Social Impact | Activates corresponding Extended Services Hub tab & scrolls to it |
| Institutional Connect | Opens Admin Verification tab (admin) or `/(tabs)/profile` |

---

## 3. Responsive Behavior

- **Desktop (`width >= 960` / `1440×900`):** Left `SidebarNav` remains pinned; bottom tab bar is hidden; at `width >= 1120`, the right `ProgressPanel` + `ActivityFeed` column (`300px`) sits beside the primary column.
- **Tablet & Mobile (`768×1024`, `412×915`, `360×800`):** Left sidebar collapses into a slide-over `Modal` drawer triggered by the `☰` button in `DashboardHeader`, the bottom tab bar remains available, and the 2-column grid stacks cleanly.

---

## 4. Files Created / Modified

- **Created:** `apps/mobile/src/components/dashboard/SidebarNav.tsx`
- **Created:** `apps/mobile/src/components/dashboard/DashboardHeader.tsx`
- **Created:** `apps/mobile/src/components/dashboard/DashboardWidgets.tsx`
- **Modified:** `apps/mobile/src/app/(tabs)/_layout.tsx` (hidden duplicate `Dashboard` header on `index` and responsive bottom tab bar visibility)
- **Modified:** `apps/mobile/src/app/(tabs)/index.tsx` (transformed to Reference 2 dashboard shell while preserving all live data fetches and modals)

---

## 5. Verification Results

- **Mobile TypeScript (`Set-Location apps/mobile; npx tsc --noEmit`):** **Passed** (after fixing `NotificationRecord.title` field usage).
- **Backend Regression (`pytest tests/test_health.py tests/test_roles.py tests/test_security.py tests/test_registration_provisioning.py tests/test_security_hardening.py tests/test_demo_and_supabase_auth.py -q`):** **24 passed, 1 skipped in 5.75s**.
- **Expo Web Routes (`http://localhost:8081`):** `/`, `/network`, `/map`, `/opportunities`, `/ai`, and `/profile` all returned **HTTP 200**.
- **Rendered Browser Screenshots (`360×800`, `412×915`, `768×1024`, `1440×900`):** **UNVERIFIED (Blocked)** in automated browser tooling due to missing Chrome `DevToolsActivePort` on this machine.
