# MSGI One — 12-Agent Live Gemini Verification Report

**Date**: 2026-11-29  
**Test File**: [test_12_agent_capabilities_live_gemini.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/tests/test_12_agent_capabilities_live_gemini.py)  
**Command**: `LIVE_GEMINI_ACCEPTANCE=1 AI_PROVIDER=gemini GEMINI_MODEL=gemini-3.1-flash-lite python -m pytest tests/test_12_agent_capabilities_live_gemini.py -v -s`  
**Result**: **1 passed in 114.76s** (`CAP12_EXIT:0`, `0` skipped, `0` failed)

| # | Capability | Responsible Agent | Data Source | Items | Gemini Grounded Call |
| :---: | :--- | :--- | :--- | :---: | :---: |
| 1 | `alumni_discovery` | `alumni_agent` | `postgresql` | 2 | **PASS** |
| 2 | `global_connect` | `global_connect_agent` | `postgresql` | 3 | **PASS** |
| 3 | `career_recommendation` | `career_agent` | `postgresql` | 5 | **PASS** |
| 4 | `mentor_matching` | `mentorship_agent` | `postgresql` | 2 | **PASS** |
| 5 | `event_management` | `events_agent` | `postgresql` | 2 | **PASS** |
| 6 | `collaboration` | `collaboration_agent` | `postgresql` | 2 | **PASS** |
| 7 | `startup_ecosystem` | `startup_agent` | `postgresql` | 2 | **PASS** |
| 8 | `learning_advisor` | `learning_agent` | `postgresql` | 5 | **PASS** |
| 9 | `community` | `community_agent` | `postgresql` | 3 | **PASS** |
| 10 | `giving_social_impact` | `impact_agent` | `postgresql` | 2 | **PASS** |
| 11 | `institutional_intelligence` | `institutional_intelligence_agent` | `postgresql` | 0 (RBAC verified) | **PASS** |
| 12 | `trust_safety` | `trust_safety_agent` | `postgresql` | 0 | **PASS** |

Additionally, `student_user` attempting `institutional_intelligence` was rejected with `status == "forbidden"`.
