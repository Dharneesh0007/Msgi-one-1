# MSGI One — Institutional Data Onboarding & Validation Guide

## 1. Required Institutional Datasets & CSV Schemas
All institutional imports must be staged, validated, previewed (dry-run), and approved before writing to PostgreSQL. Do not import real records without explicit institutional authorization.

### 1.1 `alumni.csv`
- **Columns**: `email,first_name,last_name,graduation_year,degree,major,headline,current_company,current_title,industry,country,city,is_verified,consent_directory_visible`
- **Validation**: Valid institutional/personal email; `graduation_year` integer (`1950`–`2030`); `is_verified` boolean; `consent_directory_visible` boolean (default `false` until explicit opt-in).
- **Duplicate Detection**: Match on lowercase `email` against `auth.users` and `public.users`.

### 1.2 `students.csv`
- **Columns**: `email,first_name,last_name,roll_number,enrollment_year,expected_graduation_year,department,degree_program,career_interests`
- **Validation**: `roll_number` unique (`uq` constraint in `student_profiles`); `enrollment_year` in `2015..2035`; `expected_graduation_year >= enrollment_year`.

### 1.3 `faculty.csv`
- **Columns**: `email,first_name,last_name,department,designation,research_interests,office_location`
- **Duplicate Detection**: Match on lowercase `email` (`public.users`) and `user_id` (`faculty_profiles`).

### 1.4 `recruiters.csv`
- **Columns**: `email,first_name,last_name,company_name,company_website,corporate_email,verification_status`
- **Validation**: `verification_status IN ('pending', 'approved', 'rejected')`.

### 1.5 `events.csv`, `learning_resources.csv`, `institutional_documents.csv`
- `events.csv`: `title,description,event_type,start_time,end_time,location,organizer_email,max_capacity`
- `learning_resources.csv`: `resource_id,title,provider,target_skill,difficulty,duration_hours,url,rating`
- `institutional_documents.csv`: `doc_id,title,source_uri,allowed_roles,visibility,content` (`visibility IN ('public', 'institutional', 'restricted')`)

## 2. Import Preview, Consent & Rollback Procedure
1. **Dry-Run Validation**: Parse CSV, validate types/constraints/FKs, report duplicate emails, and output row counts with `writes_executed: 0`.
2. **Consent & Privacy**: Profiles default to `consent_directory_visible = false` / `is_verified = false` unless institutional consent is attested.
3. **Ledger-Tracked Rollback**: Record imported primary keys under a dedicated `operation_id` (mirroring `scripts/seed_phase16_staging.py` + `scripts/rollback_phase16_staging.py`) so any defective batch can be rolled back atomically without touching pre-existing records.
