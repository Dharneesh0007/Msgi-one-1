-- ====================================================================
-- MSGI One — Phase 16 Durable Seed Ownership Ledger & State Machine
-- STATUS: PREPARED MIGRATION — DO NOT APPLY WITHOUT EXPLICIT APPROVAL
-- Access Model:
--   - Internal operational tables accessed ONLY by postgres and service_role.
--   - All privileges revoked from PUBLIC, anon, and authenticated.
--   - RLS remains enabled (default-deny for non-owner / non-bypassrls roles).
-- ====================================================================

CREATE TABLE IF NOT EXISTS public.phase16_operation_runs (
    operation_id UUID PRIMARY KEY,
    state VARCHAR(40) NOT NULL
        CHECK (state IN (
            'auth_provisioning',
            'seed_committed',
            'auth_compensation_pending',
            'auth_compensation_completed',
            'rollback_pending',
            'rollback_completed'
        )),
    error_summary TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_phase16_op_runs_state
    ON public.phase16_operation_runs (state, updated_at DESC);

CREATE TABLE IF NOT EXISTS public.phase16_seed_ledger (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    operation_id UUID NOT NULL REFERENCES public.phase16_operation_runs(operation_id) ON DELETE RESTRICT,
    table_name VARCHAR(128) NOT NULL,
    record_pk TEXT NOT NULL,
    record_kind VARCHAR(32) NOT NULL DEFAULT 'domain'
        CHECK (record_kind IN ('auth_user', 'trigger_row', 'domain')),
    state VARCHAR(32) NOT NULL DEFAULT 'active'
        CHECK (state IN ('active', 'rolled_back')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (operation_id, table_name, record_pk)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_phase16_seed_ledger_active_claim
    ON public.phase16_seed_ledger (table_name, record_pk)
    WHERE state = 'active';

CREATE INDEX IF NOT EXISTS idx_phase16_ledger_table_state
    ON public.phase16_seed_ledger (table_name, state);

CREATE INDEX IF NOT EXISTS idx_phase16_ledger_op
    ON public.phase16_seed_ledger (operation_id);

CREATE TABLE IF NOT EXISTS public.phase16_auth_compensation_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    operation_id UUID NOT NULL REFERENCES public.phase16_operation_runs(operation_id) ON DELETE RESTRICT,
    auth_user_id UUID NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'pending_delete'
        CHECK (status IN ('pending_delete', 'deleted', 'failed')),
    last_error TEXT,
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_phase16_auth_comp_status
    ON public.phase16_auth_compensation_queue (status, operation_id);

-- Automatic updated_at trigger (fires only on UPDATE, never on SELECT)
CREATE OR REPLACE FUNCTION public.touch_phase16_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_phase16_op_runs_updated_at ON public.phase16_operation_runs;
CREATE TRIGGER trg_phase16_op_runs_updated_at
    BEFORE UPDATE ON public.phase16_operation_runs
    FOR EACH ROW
    EXECUTE FUNCTION public.touch_phase16_updated_at();

DROP TRIGGER IF EXISTS trg_phase16_auth_comp_updated_at ON public.phase16_auth_compensation_queue;
CREATE TRIGGER trg_phase16_auth_comp_updated_at
    BEFORE UPDATE ON public.phase16_auth_compensation_queue
    FOR EACH ROW
    EXECUTE FUNCTION public.touch_phase16_updated_at();

-- Explicit transactional state-transition enforcement
CREATE OR REPLACE FUNCTION public.enforce_phase16_operation_state_transition()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.state = NEW.state THEN
        IF NEW.state IN ('auth_provisioning', 'auth_compensation_pending', 'rollback_pending') THEN
            RETURN NEW;
        END IF;
        RAISE EXCEPTION 'INVALID_PHASE16_STATE_TRANSITION: Terminal or committed state % cannot be re-entered.', OLD.state;
    END IF;

    IF (OLD.state = 'auth_provisioning' AND NEW.state IN ('seed_committed', 'auth_compensation_pending'))
       OR (OLD.state = 'auth_compensation_pending' AND NEW.state = 'auth_compensation_completed')
       OR (OLD.state = 'seed_committed' AND NEW.state = 'rollback_pending')
       OR (OLD.state = 'rollback_pending' AND NEW.state = 'rollback_completed') THEN
        RETURN NEW;
    END IF;

    RAISE EXCEPTION 'INVALID_PHASE16_STATE_TRANSITION: % -> % is not permitted.', OLD.state, NEW.state;
END;
$$;

DROP TRIGGER IF EXISTS trg_phase16_op_runs_state_transition ON public.phase16_operation_runs;
CREATE TRIGGER trg_phase16_op_runs_state_transition
    BEFORE UPDATE OF state ON public.phase16_operation_runs
    FOR EACH ROW
    EXECUTE FUNCTION public.enforce_phase16_operation_state_transition();

-- Consistent least-privilege access model: postgres & service_role only; default-deny RLS
ALTER TABLE public.phase16_operation_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.phase16_seed_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.phase16_auth_compensation_queue ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.phase16_operation_runs FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.phase16_seed_ledger FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.phase16_auth_compensation_queue FROM PUBLIC, anon, authenticated;

GRANT ALL ON public.phase16_operation_runs TO postgres, service_role;
GRANT ALL ON public.phase16_seed_ledger TO postgres, service_role;
GRANT ALL ON public.phase16_auth_compensation_queue TO postgres, service_role;

DROP POLICY IF EXISTS phase16_op_runs_admin_all ON public.phase16_operation_runs;
DROP POLICY IF EXISTS phase16_ledger_admin_all ON public.phase16_seed_ledger;
DROP POLICY IF EXISTS phase16_auth_comp_admin_all ON public.phase16_auth_compensation_queue;

-- Migration schema verification guard (fails clearly if pre-existing tables are incompatible)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'phase16_seed_ledger'
          AND column_name IN ('operation_id', 'table_name', 'record_pk', 'record_kind', 'state')
        GROUP BY table_name HAVING count(*) = 5
    ) THEN
        RAISE EXCEPTION 'INCOMPATIBLE_SCHEMA: public.phase16_seed_ledger is missing required columns.';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND tablename = 'phase16_seed_ledger'
          AND indexname = 'uq_phase16_seed_ledger_active_claim'
    ) THEN
        RAISE EXCEPTION 'INCOMPATIBLE_SCHEMA: uq_phase16_seed_ledger_active_claim partial unique index is missing.';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'public.phase16_auth_compensation_queue'::regclass
          AND confrelid = 'public.phase16_operation_runs'::regclass
          AND contype = 'f' AND confdeltype = 'r'
    ) THEN
        RAISE EXCEPTION 'INCOMPATIBLE_SCHEMA: phase16_auth_compensation_queue FK (ON DELETE RESTRICT) is missing.';
    END IF;
END;
$$;
