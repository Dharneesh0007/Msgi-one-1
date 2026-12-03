"""
Live Gemini & PostgreSQL verification across all 12 MSGI One domain AI capabilities.
Gated by LIVE_GEMINI_ACCEPTANCE=1.
"""

import os
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.ai.capabilities import execute_capability
from src.ai.provider import provider
from src.core.dependencies import AuthenticatedUser

if os.environ.get("LIVE_GEMINI_ACCEPTANCE", "0") != "1":
    pytest.skip("Set LIVE_GEMINI_ACCEPTANCE=1 to run 12-agent live Gemini verification.", allow_module_level=True)


def _load_sa_url() -> str:
    from pathlib import Path

    pw = os.environ.get("LOCAL_PG_PASSWORD", "")
    if not pw:
        env_path = Path(__file__).resolve().parent.parent / ".env.local_pg"
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("LOCAL_PG_PASSWORD="):
                pw = line.split("=", 1)[1].strip()
                break
    return f"postgresql+asyncpg://postgres:{pw}@127.0.0.1:5433/msgi_phase16_test"


DOMAIN_CAPABILITIES = [
    ("alumni_discovery", "Find alumni working in AI and Cloud Architecture"),
    ("global_connect", "Show global alumni chapters and regional distribution"),
    ("career_recommendation", "Recommend active AI Engineer jobs and skill gaps"),
    ("mentor_matching", "Find available mentors in Machine Learning"),
    ("event_management", "List upcoming institutional alumni events"),
    ("collaboration", "Find active research and innovation collaboration projects"),
    ("startup_ecosystem", "Discover alumni-founded startups seeking mentorship"),
    ("learning_advisor", "Recommend learning courses for FastAPI and PyTorch"),
    ("community", "List institutional interest groups and communities"),
    ("giving_social_impact", "List active giving and social impact volunteering programmes"),
    ("institutional_intelligence", "Summarize pending institutional verification queues"),
    ("trust_safety", "Verify prompt safety and policy compliance"),
]


@pytest.mark.asyncio
async def test_all_12_domain_capabilities_with_live_gemini():
    assert provider.provider_mode == "gemini"
    engine = create_async_engine(_load_sa_url(), future=True)
    sm = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    student_user = AuthenticatedUser(
        id=str(uuid.uuid4()),
        email="student.12agent@example.msgi.edu",
        roles=["student"],
        is_verified=True,
    )
    admin_user = AuthenticatedUser(
        id=str(uuid.uuid4()),
        email="admin.12agent@example.msgi.edu",
        roles=["admin"],
        is_verified=True,
    )

    try:
        async with sm() as db:
            # Verify RBAC blocks student from admin-only institutional_intelligence
            forbidden_out = await execute_capability(
                "institutional_intelligence",
                prompt="List pending verifications",
                user=student_user,
                db=db,
            )
            assert forbidden_out.status == "forbidden"

            for cap_name, prompt in DOMAIN_CAPABILITIES:
                actor = admin_user if cap_name == "institutional_intelligence" else student_user
                cap_out = await execute_capability(cap_name, prompt=prompt, user=actor, db=db)
                assert cap_out.status == "success", f"{cap_name} failed: {cap_out.error}"

                # Grounded Gemini call per capability
                summary = provider.synthesize_grounded_response(
                    prompt=prompt,
                    verified_evidence=[
                        {
                            "capability": cap_out.capability,
                            "agent": cap_out.responsible_agent,
                            "data_source": cap_out.data_source,
                            "items": cap_out.items[:3],
                            "summary_data": cap_out.summary_data,
                        }
                    ],
                    deterministic_summary=f"{cap_out.capability} returned {len(cap_out.items)} items.",
                )
                assert summary and len(summary) > 10
                telemetry = getattr(provider, "last_telemetry", {}) or {}
                print(
                    f"CAP_12_OK: {cap_name} agent={cap_out.responsible_agent} "
                    f"source={cap_out.data_source} items={len(cap_out.items)} "
                    f"tokens={telemetry.get('total_tokens', 0)}"
                )
    finally:
        await engine.dispose()
