-- ====================================================================
-- MSGI One — Automatic Verification Staging on Auth Signup (Prepared Migration)
-- STATUS: PREPARED — DO NOT APPLY TO HOSTED WITHOUT EXPLICIT APPROVAL
-- Extends public.handle_new_auth_user() so Supabase Auth signups automatically
-- provision public.users, default 'student' role, user_preferences, and
-- pending verification_requests for privileged affiliations (alumni/faculty/recruiter).
-- ====================================================================

CREATE OR REPLACE FUNCTION public.handle_new_auth_user()
RETURNS TRIGGER AS $$
DECLARE
    default_role VARCHAR(50);
BEGIN
    default_role := COALESCE(NEW.raw_user_meta_data->>'requested_role', 'student');
    IF default_role NOT IN ('student', 'alumni', 'faculty', 'recruiter') THEN
        default_role := 'student';
    END IF;

    INSERT INTO public.users (
        id, email, first_name, last_name, requested_role,
        is_verified, is_active, created_at, updated_at
    ) VALUES (
        NEW.id,
        NEW.email,
        NULLIF(TRIM(NEW.raw_user_meta_data->>'first_name'), ''),
        NULLIF(TRIM(NEW.raw_user_meta_data->>'last_name'), ''),
        default_role,
        FALSE,
        TRUE,
        NOW(),
        NOW()
    )
    ON CONFLICT (id) DO UPDATE SET
        email = EXCLUDED.email,
        updated_at = NOW();

    INSERT INTO public.user_roles (user_id, role_id)
    VALUES (NEW.id, 'student')
    ON CONFLICT (user_id, role_id) DO NOTHING;

    INSERT INTO public.user_preferences (user_id)
    VALUES (NEW.id)
    ON CONFLICT (user_id) DO NOTHING;

    IF default_role IN ('alumni', 'faculty', 'recruiter') THEN
        INSERT INTO public.verification_requests (user_id, requested_role, evidence_payload, status)
        SELECT NEW.id, default_role, jsonb_build_object('source', 'auth_trigger', 'email', NEW.email), 'pending'
        WHERE NOT EXISTS (
            SELECT 1 FROM public.verification_requests
            WHERE user_id = NEW.id AND requested_role = default_role
        );
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;
