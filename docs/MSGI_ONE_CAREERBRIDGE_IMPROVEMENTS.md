# MSGI One — CareerBridge Improvements

**Date**: 2026-11-29  
**Screen**: [opportunities.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28tabs%29/opportunities.tsx)  
**Seeder**: [seed_local_demo_ecosystem.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/scripts/seed_local_demo_ecosystem.py)

---

## 1. Enhancements & Local Demo Data
- Seeded `15` deterministic synthetic CareerBridge listings (`9` full-time + `6` internships across `onsite`, `hybrid`, and `remote` work modes) bringing total local PostgreSQL listings to `18`, all labeled `[DEMO]` / `[SYNTHETIC DEMO LISTING]`.
- Supports opportunity-type tabs (`All`, `Internships`, `Full-Time`, `My Applications`), skill-overlap scoring, alumni referral indicators, detail modal, persistent job applications (`POST /api/v1/jobs/{id}/applications`), and role-gated recruiter job creation (`recruiter` / `admin`).
