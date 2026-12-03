# MSGI One — Supabase Hosted Authentication & Onboarding Acceptance

**Report Date**: 2026-11-29  
**Target Environment**: `MSGI-One-Staging` (Hosted Supabase)  
**Overall Hosted Acceptance Status**: **BLOCKED (`429 over_email_send_rate_limit`)**

---

## 1. Code-Side Registration & Provisioning Verification (`PASS`)

Verified in [AuthContext.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/context/AuthContext.tsx), [register.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28auth%29/register.tsx), [auth.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/routers/auth.py), and `20261128000003_auto_provision_profiles_on_signup.sql`:

1. **Supabase Auth Integration**: `signUp(email, password, requestedRole)` calls `supabase.auth.signUp()` with `requested_role` metadata.
2. **Email Confirmation & `session-null` Handling**: When Supabase Auth requires email confirmation, `result.emailConfirmationRequired` is `true` and `register.tsx` prompts the user to confirm their inbox before signing in without treating a null session as an error.
3. **Database Provisioning Trigger**: `handle_new_auth_user()` (`SECURITY DEFINER`, `SET search_path = public, pg_temp`) provisions `public.users`, `public.user_roles` (`student` base role; never `admin`), `public.user_preferences`, and `public.verification_requests` (when `requested_role` is `alumni`, `faculty`, or `recruiter`).
4. **Multi-Role Support Without Duplicate Accounts**: `public.user_roles` has composite primary key `(user_id, role_id)` allowing one `auth.users` / `public.users` identity to hold multiple roles without duplicate accounts.
5. **Idempotent Bootstrap & Onboarding**: `POST /api/v1/auth/bootstrap` idempotently ensures `public.users` exists for an authenticated JWT; `completeProfile()` updates `first_name`, `last_name`, and `department`.
6. **Logout Semantics**: `signOut()` calls `supabase.auth.signOut({ scope: 'local' })` and clears `session`, `authUser`, and `user` in `finally`.
7. **Local Regression Evidence**: `tests/test_registration_provisioning.py` verified student/alumni/faculty/recruiter registration, `admin` self-assignment prevention, duplicate email `409`, weak password/invalid email `422`, `/auth/bootstrap`, onboarding, and login.

---

## 2. Hosted Staging Execution Status (`BLOCKED`)

| Test Case | Status | Evidence |
| :--- | :---: | :--- |
| Pre-check (`0` prior synthetic accounts) | **PASS** | `public.users=0`, `auth.users=0` |
| Synthetic hosted signup (`/auth/v1/signup`) | **BLOCKED** | Rejected by Supabase Free-tier built-in SMTP (`429 over_email_send_rate_limit`) prior to user creation |
| Email confirmation | **NOT TESTED** | Blocked by upstream `429` before user creation |
| Hosted profile & role provisioning | **NOT TESTED** | Blocked by upstream `429` |
| Hosted onboarding, login, session restore, logout | **NOT TESTED** | Blocked by upstream `429` |
| Hosted duplicate signup & cleanup | **NOT TESTED** | Blocked by upstream `429`; no synthetic account exists to clean up |

---

## 3. Exact Custom SMTP Setup Required in Supabase Dashboard

1. Open **Supabase Dashboard** → select **MSGI-One-Staging** → **Project Settings** → **Authentication** → **SMTP Settings**.
2. Enable **Custom SMTP** and enter your transactional email provider credentials privately (Resend, Postmark, or Amazon SES):
   - **Sender email** (verified domain address) & **Sender name** (e.g. `MSGI One`)
   - **Host**, **Port** (`587` or `465`), **Username**, **Password**
3. Under **Authentication** → **Providers** → **Email**, keep **Confirm email** enabled.
4. Once custom SMTP is active, execute the single authorized synthetic registration, onboarding, login, session persistence, logout, duplicate-signup, and cleanup verification (`hosted_registration_acceptance.py`).
