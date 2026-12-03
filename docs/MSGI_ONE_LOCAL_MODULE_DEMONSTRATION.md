# MSGI One — Local 12-Module Demonstration Status

**Report Date**: 2026-11-29  
**Database**: Local `PostgreSQL 17.12` (`127.0.0.1:5433/msgi_phase16_test`)  

| # | Module | Demo Data / Endpoint | Status |
| :---: | :--- | :--- | :---: |
| 1 | **Alumni Network** | `GET /api/v1/alumni` (`alumni_profiles`: `2` synthetic records + connections) | **PASS** |
| 2 | **Global Alumni Connect** | `GET /api/v1/global-connect/distribution` (privacy-preserving city/country cohorts) | **PASS** |
| 3 | **CareerBridge** | `GET /api/v1/jobs`, `POST /api/v1/jobs` (`jobs`: `3` records, recruiter RBAC + applications) | **PASS** |
| 4 | **MentorMatch** | `GET /api/v1/mentors`, `POST /api/v1/mentor-requests` (`mentor_profiles`: `2` records + accept/reject) | **PASS** |
| 5 | **MSGI AI Command Centre** | `POST /api/v1/ai/command-centre` (`AI_PROVIDER=gemini`, `gemini-3.1-flash-lite`, PG checkpoints) | **PASS** |
| 6 | **Events & Reunions** | `GET /api/v1/events`, `POST /api/v1/events/{id}/register` (`events`: `2` records) | **PASS** |
| 7 | **Collaboration & Innovation Hub** | `GET /api/v1/projects`, `POST /api/v1/projects/{id}/join` (`projects`: `2` records) | **PASS** |
| 8 | **Startup Ecosystem** | `GET /api/v1/startups`, intro requests (`startups`: `2` records) | **PASS** |
| 9 | **Learning Academy** | `GET /api/v1/learning/courses`, enrollment/progress | **PASS** |
| 10 | **Communities & Interest Groups** | `GET /api/v1/communities`, membership/posting | **PASS** |
| 11 | **Giving & Social Impact** | `GET /api/v1/impact/projects`, volunteer/contribution tracking | **PASS** |
| 12 | **Institutional Connect & Admin** | `GET /api/v1/admin/*`, role verification & audit logs (`admin` RBAC enforced) | **PASS** |
