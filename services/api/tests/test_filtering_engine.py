"""
MSGI One — Shared Two-Stage Filtering Engine & NL-to-Filter Accuracy Tests
"""

import pytest

from src.ai.capabilities import execute_capability
from src.core.dependencies import AuthenticatedUser
from src.services.alumni_service import _SYNTHETIC_ALUMNI_STORE
from src.services.filtering_engine import (
    DomainFilterConfig,
    FilterCriteria,
    execute_two_stage_filter,
    extract_structured_filters_from_nl,
)


def _student() -> AuthenticatedUser:
    return AuthenticatedUser(
        id="stu-test-1",
        email="stu@example.msgi.edu",
        roles=["student"],
        is_verified=True,
        is_active=True,
    )


def _alumni_cfg() -> DomainFilterConfig:
    return DomainFilterConfig(
        domain="alumni",
        searchable_fields=["full_name", "headline", "current_company", "major", "industry", "city", "country", "skills"],
        eligibility_fn=lambda r, _u: bool(r.get("is_profile_public", True)) and bool(r.get("is_verified", False)),
    )


def test_stage_a_mandatory_eligibility_never_overridden():
    user = _student()
    res = execute_two_stage_filter(
        _SYNTHETIC_ALUMNI_STORE,
        _alumni_cfg(),
        FilterCriteria(query="Confidential Staff", limit=50),
        user,
    )
    assert res["total"] == 0
    assert all(r["id"] != "alumni-private-test" for r in res["items"])
    assert all(r["id"] != "alumni-unverified-test" for r in res["items"])

    inactive = AuthenticatedUser(id="inactive-1", email="in@example.msgi.edu", roles=["student"], is_active=False)
    res_in = execute_two_stage_filter(_SYNTHETIC_ALUMNI_STORE, _alumni_cfg(), FilterCriteria(), inactive)
    assert res_in["total"] == 0


def test_exact_partial_and_or_exclude_numeric_and_dedup():
    user = _student()
    # Duplicate injection test
    records = [_SYNTHETIC_ALUMNI_STORE[0], _SYNTHETIC_ALUMNI_STORE[0], _SYNTHETIC_ALUMNI_STORE[1], _SYNTHETIC_ALUMNI_STORE[3]]
    res_and = execute_two_stage_filter(
        records,
        _alumni_cfg(),
        FilterCriteria(
            exact_filters={"graduation_year": 2021},
            partial_filters={"country": "japan"},
            logic="AND",
        ),
        user,
    )
    assert res_and["total"] == 1
    assert res_and["items"][0]["id"] == "alumni-kenji-sato"

    # OR + multi-select + exclude
    res_or = execute_two_stage_filter(
        records,
        _alumni_cfg(),
        FilterCriteria(
            partial_filters={"country": ["Japan", "Germany"]},
            exclude_filters={"major": "Computer Science"},
            logic="OR",
        ),
        user,
    )
    assert res_or["total"] == 1
    assert res_or["items"][0]["id"] == "alumni-kenji-sato"

    # Numeric range
    res_range = execute_two_stage_filter(
        records,
        _alumni_cfg(),
        FilterCriteria(numeric_ranges={"graduation_year": (2019, 2020)}),
        user,
    )
    assert res_range["total"] == 1
    assert res_range["items"][0]["id"] == "alumni-ananya-sharma"


def test_date_range_null_handling_and_synonyms():
    user = _student()
    sample = [
        {"id": "e1", "title": "AI Summit", "start_time": "2026-12-10T10:00:00+00:00", "skills": ["Kubernetes"], "industry": "Cloud Computing"},
        {"id": "e2", "title": "Old Event", "start_time": "2024-01-10T10:00:00+00:00", "skills": None, "industry": None},
    ]
    cfg = DomainFilterConfig(domain="events", searchable_fields=["title", "industry"], skill_fields=["skills"])
    res = execute_two_stage_filter(
        sample,
        cfg,
        FilterCriteria(date_ranges={"start_time": ("2026-01-01T00:00:00+00:00", "2026-12-31T23:59:59+00:00")}, skills=["k8s"]),
        user,
    )
    assert res["total"] == 1
    assert res["items"][0]["id"] == "e1"


def test_nl_to_structured_filter_and_explainable_reasons():
    nl = extract_structured_filters_from_nl(
        "Find Information Technology alumni from 2021 working in software companies in Japan who are available for mentorship."
    )
    assert nl["department"] == "Information Technology"
    assert nl["graduation_year"] == 2021
    assert nl["industry"] == "software"
    assert nl["country"] == "Japan"
    assert nl["mentor_opt_in"] is True

    res = execute_two_stage_filter(
        _SYNTHETIC_ALUMNI_STORE,
        _alumni_cfg(),
        FilterCriteria(
            exact_filters={"graduation_year": nl["graduation_year"], "mentor_opt_in": True},
            partial_filters={"major": nl["department"], "industry": nl["industry"], "country": nl["country"]},
            logic="AND",
        ),
        _student(),
    )
    assert res["total"] >= 1
    assert res["items"][0]["id"] == "alumni-kenji-sato"
    assert len(res["match_metadata"][0]["reasons"]) >= 3


def test_no_result_relaxation_never_fabricates():
    res = execute_two_stage_filter(
        _SYNTHETIC_ALUMNI_STORE,
        _alumni_cfg(),
        FilterCriteria(exact_filters={"graduation_year": 1995}, partial_filters={"country": "Japan"}, logic="AND"),
        _student(),
    )
    assert res["total"] == 0
    assert res["items"] == []
    assert len(res["relaxation_suggestions"]) >= 1


@pytest.mark.asyncio
async def test_cross_agent_nl_capability_execution():
    out = await execute_capability(
        "alumni_discovery",
        prompt="Find Information Technology alumni from 2021 working in software companies in Japan who are available for mentorship.",
        user=_student(),
        limit=5,
    )
    assert out.status == "success"
    assert len(out.items) >= 1
    assert out.items[0]["id"] == "alumni-kenji-sato"
    assert "extracted_filters" in out.summary_data
