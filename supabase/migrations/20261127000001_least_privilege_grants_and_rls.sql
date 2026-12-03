-- MSGI One — Least-Privilege Grants & Complete RLS Coverage
-- Migration: 20261127000001_least_privilege_grants_and_rls.sql
-- Purpose:
--   1. Revoke excessive default/anonymous privileges (including TRUNCATE/TRIGGER/REFERENCES).
--   2. Enable RLS + policies on the 3 remaining tables (roles, skills, user_skills).
--   3. Add missing RLS policies on the 9 RLS-enabled tables that had 0 policies.
--   4. Grant minimum required DML privileges to the `authenticated` role.

-- =====================================================================
-- 1. REVOKE ANONYMOUS & EXCESSIVE PRIVILEGES
-- =====================================================================
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC, anon;
REVOKE TRUNCATE, TRIGGER, REFERENCES ON ALL TABLES IN SCHEMA public FROM authenticated;
GRANT USAGE ON SCHEMA public TO authenticated;

-- =====================================================================
-- 2. ENABLE RLS & ADD POLICIES FOR roles, skills, user_skills
-- =====================================================================
ALTER TABLE public.roles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Authenticated users can read roles" ON public.roles
    FOR SELECT TO authenticated USING (true);

ALTER TABLE public.skills ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Authenticated users can read skills" ON public.skills
    FOR SELECT TO authenticated USING (true);

ALTER TABLE public.user_skills ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Authenticated users can view user skills" ON public.user_skills
    FOR SELECT TO authenticated USING (true);
CREATE POLICY "Users can manage own skills" ON public.user_skills
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- =====================================================================
-- 3. ADD MISSING RLS POLICIES ON 9 RLS-ENABLED TABLES
-- =====================================================================
-- admin_audit_logs: admin-only read & insert
CREATE POLICY "Admins can view and record admin audit logs" ON public.admin_audit_logs
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.user_roles ur
            WHERE ur.user_id = auth.uid() AND ur.role_id = 'admin'
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.user_roles ur
            WHERE ur.user_id = auth.uid() AND ur.role_id = 'admin'
        )
    );

-- faculty_profiles: institutional read, owner write
CREATE POLICY "Authenticated users can view faculty profiles" ON public.faculty_profiles
    FOR SELECT TO authenticated USING (true);
CREATE POLICY "Faculty can manage own profile" ON public.faculty_profiles
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- recruiter_profiles: owner or admin only (protects corporate_email)
CREATE POLICY "Recruiters and admins can view recruiter profiles" ON public.recruiter_profiles
    FOR SELECT TO authenticated
    USING (
        auth.uid() = user_id OR EXISTS (
            SELECT 1 FROM public.user_roles ur
            WHERE ur.user_id = auth.uid() AND ur.role_id = 'admin'
        )
    );
CREATE POLICY "Recruiters can manage own profile" ON public.recruiter_profiles
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- projects: authenticated read, owner write
CREATE POLICY "Authenticated users can view projects" ON public.projects
    FOR SELECT TO authenticated USING (true);
CREATE POLICY "Owners can manage own projects" ON public.projects
    FOR ALL TO authenticated
    USING (auth.uid() = owner_id)
    WITH CHECK (auth.uid() = owner_id);

-- project_members: authenticated read, member or project owner write
CREATE POLICY "Authenticated users can view project members" ON public.project_members
    FOR SELECT TO authenticated USING (true);
CREATE POLICY "Users or project owners can manage project membership" ON public.project_members
    FOR ALL TO authenticated
    USING (
        auth.uid() = user_id OR EXISTS (
            SELECT 1 FROM public.projects p
            WHERE p.id = project_members.project_id AND p.owner_id = auth.uid()
        )
    )
    WITH CHECK (
        auth.uid() = user_id OR EXISTS (
            SELECT 1 FROM public.projects p
            WHERE p.id = project_members.project_id AND p.owner_id = auth.uid()
        )
    );

-- startups: authenticated read, founder write
CREATE POLICY "Authenticated users can view startups" ON public.startups
    FOR SELECT TO authenticated USING (true);
CREATE POLICY "Founders can manage own startups" ON public.startups
    FOR ALL TO authenticated
    USING (auth.uid() = founder_id)
    WITH CHECK (auth.uid() = founder_id);

-- startup_connection_requests: requester or startup founder
CREATE POLICY "Participants can access startup connection requests" ON public.startup_connection_requests
    FOR ALL TO authenticated
    USING (
        auth.uid() = user_id OR EXISTS (
            SELECT 1 FROM public.startups s
            WHERE s.id = startup_connection_requests.startup_id AND s.founder_id = auth.uid()
        )
    )
    WITH CHECK (auth.uid() = user_id);

-- impact_programmes: authenticated read, coordinator or admin write
CREATE POLICY "Authenticated users can view impact programmes" ON public.impact_programmes
    FOR SELECT TO authenticated USING (true);
CREATE POLICY "Coordinators and admins can manage impact programmes" ON public.impact_programmes
    FOR ALL TO authenticated
    USING (
        auth.uid() = coordinator_id OR EXISTS (
            SELECT 1 FROM public.user_roles ur
            WHERE ur.user_id = auth.uid() AND ur.role_id = 'admin'
        )
    )
    WITH CHECK (
        auth.uid() = coordinator_id OR EXISTS (
            SELECT 1 FROM public.user_roles ur
            WHERE ur.user_id = auth.uid() AND ur.role_id = 'admin'
        )
    );

-- volunteer_interests: owner read/write, admin read
CREATE POLICY "Users can manage own volunteer interests" ON public.volunteer_interests
    FOR ALL TO authenticated
    USING (
        auth.uid() = user_id OR EXISTS (
            SELECT 1 FROM public.user_roles ur
            WHERE ur.user_id = auth.uid() AND ur.role_id = 'admin'
        )
    )
    WITH CHECK (auth.uid() = user_id);

-- =====================================================================
-- 4. LEAST-PRIVILEGE GRANTS TO `authenticated` ROLE
-- =====================================================================
-- Reference / Catalog tables (SELECT only)
GRANT SELECT ON public.roles TO authenticated;
GRANT SELECT ON public.skills TO authenticated;
GRANT SELECT ON public.career_role_skills TO authenticated;
GRANT SELECT ON public.learning_resources TO authenticated;
GRANT SELECT ON public.alumni_chapters TO authenticated;

-- Append-only / Audit tables (SELECT, INSERT only)
GRANT SELECT, INSERT ON public.audit_logs TO authenticated;
GRANT SELECT, INSERT ON public.admin_audit_logs TO authenticated;
GRANT SELECT, INSERT ON public.consent_records TO authenticated;

-- AI / Workflow tables (SELECT, INSERT, UPDATE)
GRANT SELECT, INSERT, UPDATE ON public.agent_runs TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.agent_actions TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.approval_requests TO authenticated;

-- Identity & Profile tables
GRANT SELECT, INSERT, UPDATE ON public.users TO authenticated;
GRANT SELECT ON public.user_roles TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.alumni_profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.student_profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.faculty_profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.recruiter_profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.user_preferences TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.alumni_locations TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.user_skills TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.student_skills TO authenticated;

-- Business & Extended Module tables
GRANT SELECT, INSERT, UPDATE ON public.mentor_profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.mentor_requests TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.jobs TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.job_applications TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.events TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.event_registrations TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.course_enrollments TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.communities TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.community_memberships TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.verification_requests TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.projects TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_members TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.startups TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.startup_connection_requests TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.impact_programmes TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.volunteer_interests TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.notifications TO authenticated;
