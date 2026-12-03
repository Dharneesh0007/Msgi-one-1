# MSGI One — Production Deployment Runbook

## 1. Pre-Deployment Checklist
1. Confirm target environment variables in `services/api/.env`:
   - `ENVIRONMENT=production` (or `staging`)
   - `USE_IN_MEMORY_FALLBACK=false`
   - `DATABASE_URL=postgresql+asyncpg://...` with `certs/prod-ca-2021.crt`
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` (or `JWT_ALGORITHM=ES256` with JWKS)
   - `AI_PROVIDER=gemini`, `GEMINI_API_KEY=<secret>`, `GEMINI_MODEL=gemini-2.5-flash`
2. Run read-only Phase 16 preflight before any migration or seed:
   ```powershell
   python scripts/seed_phase16_staging.py
   ```
   Verify `writes_executed: 0`.
3. Apply migrations in order (`20261118000001` through `20261128000001`) only after explicit change-control approval.
4. Start API and verify:
   - `GET /health` -> `200 OK`
   - `GET /api/v1/ai/provider-status` (authenticated) -> `live_llm_active: true`, `gemini_key_configured: true`
5. Build Android release bundle via EAS:
   ```powershell
   cd apps/mobile && eas build --platform android --profile production
   ```

## 2. Rollback Procedure
- For Phase 16 synthetic data, run read-only inspection first (`python scripts/rollback_phase16_staging.py`), then `--execute` only with explicit authorization.
- For application releases, revert to the previous container/Render deployment and restore database via Supabase PITR if a schema rollback is required.
