-- MSGI One — Fix RLS Infinite Recursion on public.user_roles
-- Migration: 20261127000002_fix_user_roles_rls_recursion.sql
-- Canonical Supabase pattern: SECURITY DEFINER helper with fixed search_path.

CREATE OR REPLACE FUNCTION public.is_admin(check_user_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.user_roles ur
        WHERE ur.user_id = check_user_id
          AND ur.role_id = 'admin'
    );
$$;

REVOKE ALL ON FUNCTION public.is_admin(uuid) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.is_admin(uuid) TO authenticated;

DROP POLICY IF EXISTS "user_roles_select" ON public.user_roles;
CREATE POLICY "user_roles_select" ON public.user_roles
    FOR SELECT TO authenticated
    USING (user_id = auth.uid() OR public.is_admin(auth.uid()));

DROP POLICY IF EXISTS "Admins can view and record admin audit logs" ON public.admin_audit_logs;
CREATE POLICY "Admins can view and record admin audit logs" ON public.admin_audit_logs
    FOR ALL TO authenticated
    USING (public.is_admin(auth.uid()))
    WITH CHECK (public.is_admin(auth.uid()));
