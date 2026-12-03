# MSGI One — Synthetic Alumni & CareerBridge Local Demo Dataset

**Date**: 2026-11-29  
**Seeder Script**: [seed_local_demo_ecosystem.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/scripts/seed_local_demo_ecosystem.py)  
**Target**: Local `PostgreSQL 17.12` (`127.0.0.1:5433/msgi_phase16_test`) — strictly refuses non-local hosts; never touches hosted Supabase.

---

## 1. Dataset Manifest
- **Synthetic Alumni Profiles (`120` deterministic records)**:
  - Email pattern: `demo.alumni.001@synthetic.msgi.local` through `demo.alumni.120@synthetic.msgi.local`
  - Deterministic UUIDv5 IDs (`uuid.uuid5(uuid.NAMESPACE_DNS, ...)`), `is_verified=true`, `visibility='public'`
  - Explicitly labeled `[DEMO]` in `headline` and `[SYNTHETIC DEMO PROFILE]` in `bio`
  - Varied across 6 departments/degrees, 8 fictional employers (`AetherCloud Labs`, `Kurogane Robotics`, `Veridian FinTech`, `Solstice BioAI`, `NexaGrid Energy`, `Meridian Quantum`, `Helios Semiconductors`, `CivicPulse Labs`), graduation years `2012–2025`, and 6 skill sets.
- **Synthetic CareerBridge Listings (`15` deterministic records)**:
  - Mix of `full_time` (`9`) and `internship` (`6`) across `onsite`, `hybrid`, and `remote` work modes with `[DEMO]` title suffix and `[SYNTHETIC DEMO LISTING]` description.

---

## 2. Idempotency Verification
- Run 1 inserted the new `[DEMO]` alumni & job records.
- Run 2 inserted **`0` duplicate records** (`alumni_inserted: 0`, `jobs_inserted: 0`) via `ON CONFLICT (id) DO NOTHING`.
