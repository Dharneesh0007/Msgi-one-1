# MSGI One — Role-Specific Registration Wizard

**Date**: 2026-11-29  
**Screen**: [register.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28auth%29/register.tsx)  
**Context & Backend**: [AuthContext.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/context/AuthContext.tsx), [auth.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/routers/auth.py)

---

## 1. Wizard Steps & Role Behavior
1. **Step 1 — Account Credentials**: Full Name, Institutional Email, Password (Show/Hide + strength guidance), Confirm Password.
2. **Step 2 — Account Type**: `Student`, `Alumni`, `Faculty`, `Recruiter` (no `Administrator` self-registration option).
3. **Step 3 — Role-Specific Profile Details (Optional)**:
   - **Student**: Department, Degree Programme, Graduation Year, Skills & Interests.
   - **Alumni**: Department, Graduation Year, Current Job Title & Company, Skills & Interests.
   - **Faculty**: Department, Designation & Research Interests, Specialization & Publications.
   - **Recruiter**: Company Name, Recruiter Designation, Industry & Hiring Categories (no irrelevant personal resume required).
4. **Step 4 — Review & Submit**: Displays summary and submits registration, provisioning `public.users`, `user_roles`, `user_preferences`, and `verification_requests` (for non-student roles).
