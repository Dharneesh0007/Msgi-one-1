-- ====================================================================
-- MSGI One — Canonical Migration: 20261204000001_three_role_architecture_migration.sql
-- Purpose: Enforce the final three-role architecture ('student', 'alumni', 'admin')
--          while safely preserving all existing users, data, and audit trails.
-- Rules:
--   * Never delete user accounts or data.
--   * Never silently elevate Corporate, Recruiter, or Faculty to Admin.
--   * Record ambiguous mappings in public.legacy_role_migration_audit for Admin review.
-- ====================================================================

CREATE TABLE IF NOT EXISTS public.legacy_role_migration_audit (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    legacy_role VARCHAR(50) NOT NULL,
    mapped_role VARCHAR(50) NULL,
    resolution_status VARCHAR(30) NOT NULL CHECK (resolution_status IN ('migrated', 'unresolved_admin_review')),
    notes TEXT NULL,
    migrated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 1. Record and migrate explicit corporate/recruiter -> alumni (preserving user data)
INSERT INTO public.legacy_role_migration_audit (user_id, legacy_role, mapped_role, resolution_status, notes)
SELECT ur.user_id, ur.role_id, 'alumni', 'migrated', 'Explicit corporate/recruiter role mapped to alumni.'
FROM public.user_roles ur
WHERE ur.role_id IN ('corporate', 'recruiter')
ON CONFLICT DO NOTHING;

INSERT INTO public.user_roles (user_id, role_id)
SELECT ur.user_id, 'alumni'
FROM public.user_roles ur
WHERE ur.role_id IN ('corporate', 'recruiter')
ON CONFLICT (user_id, role_id) DO NOTHING;

-- 2. Record ambiguous faculty accounts for authorized admin review (NEVER auto-elevate to admin)
INSERT INTO public.legacy_role_migration_audit (user_id, legacy_role, mapped_role, resolution_status, notes)
SELECT ur.user_id, ur.role_id, NULL, 'unresolved_admin_review', 'Faculty account preserved; requires authorized admin review.'
FROM public.user_roles ur
WHERE ur.role_id = 'faculty'
ON CONFLICT DO NOTHING;

-- Ensure preserved users retain at least base 'student' role if they have no approved role yet
INSERT INTO public.user_roles (user_id, role_id)
SELECT ur.user_id, 'student'
FROM public.user_roles ur
WHERE ur.role_id IN ('faculty', 'corporate', 'recruiter')
  AND NOT EXISTS (
      SELECT 1 FROM public.user_roles ur2
      WHERE ur2.user_id = ur.user_id AND ur2.role_id IN ('student', 'alumni', 'admin')
  )
ON CONFLICT (user_id, role_id) DO NOTHING;

-- 3. Remove legacy role rows from user_roles and roles table
DELETE FROM public.user_roles WHERE role_id IN ('corporate', 'recruiter', 'faculty');

UPDATE public.users
SET requested_role = CASE
    WHEN requested_role IN ('corporate', 'recruiter') THEN 'alumni'
    WHEN requested_role NOT IN ('student', 'alumni') THEN 'student'
    ELSE requested_role
END;

ALTER TABLE public.users DROP CONSTRAINT IF EXISTS users_requested_role_check;
ALTER TABLE public.users
    ADD CONSTRAINT users_requested_role_check CHECK (requested_role IN ('student', 'alumni'));

DELETE FROM public.roles WHERE id IN ('corporate', 'recruiter', 'faculty');

INSERT INTO public.roles (id, description) VALUES
    ('student', 'Active matriculated student (discover alumni, mentors, careers & learning)'),
    ('alumni', 'Verified graduate (connect with students & alumni, mentor, refer & support)'),
    ('admin', 'Authorized institutional administrator (governance, verification, analytics & audit)')
ON CONFLICT (id) DO UPDATE SET description = EXCLUDED.description;
