"""
MSGI One — Shared Two-Stage AI Filtering, Ranking & NL-to-Filter Engine
Reused across all MSGI One domain services and AI agent capabilities.

Architecture:
  Stage A — Mandatory Eligibility Filtering (auth, active, RBAC, visibility, consent).
            NEVER overridden by relevance scores.
  Stage B — Domain Filtering, Weighted Relevance Ranking, Explainable Match Reasons,
            Deduplication, Pagination, and No-Result Optional Filter Relaxation.
"""

import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from src.core.dependencies import AuthenticatedUser

# Documented synonym sets for semantic/terminology expansion
SYNONYM_GROUPS: List[Set[str]] = [
    {"software", "it", "saas", "cloud computing", "artificial intelligence", "technology", "e-commerce", "fintech", "cybersecurity", "software / it"},
    {"ai", "artificial intelligence", "machine learning", "ml", "deep learning", "nlp", "langgraph", "pytorch", "llm"},
    {"k8s", "kubernetes", "docker", "devops", "sre", "cloud"},
    {"js", "javascript", "typescript", "react", "react native", "node.js"},
    {"backend", "fastapi", "spring boot", "go", "python", "java", "microservices", "distributed systems"},
    {"robotics", "autonomous", "ros 2", "embedded c++", "control systems"},
    {"japan", "tokyo", "osaka"},
    {"india", "chennai", "bengaluru", "hyderabad", "pune"},
    {"usa", "us", "united states", "san francisco", "seattle"},
    {"germany", "berlin", "munich"},
]

# Documented default ranking weights per domain (sum = 1.0)
DOMAIN_RANKING_WEIGHTS: Dict[str, Dict[str, float]] = {
    "alumni": {"skills": 0.30, "industry": 0.20, "location": 0.15, "department": 0.15, "availability": 0.20},
    "students": {"skills": 0.35, "career_goal": 0.30, "department": 0.20, "year": 0.15},
    "career": {"skills": 0.40, "industry": 0.20, "location": 0.15, "opportunity_type": 0.15, "keyword": 0.10},
    "mentorship": {"skills": 0.30, "topics": 0.30, "industry": 0.15, "location": 0.10, "availability": 0.15},
    "events": {"category": 0.30, "location": 0.25, "keyword": 0.30, "availability": 0.15},
    "learning": {"skills": 0.45, "difficulty": 0.20, "keyword": 0.25, "format": 0.10},
    "communities": {"category": 0.35, "keyword": 0.45, "activity": 0.20},
    "collaboration": {"skills": 0.45, "domain": 0.30, "keyword": 0.25},
    "startups": {"industry": 0.35, "stage": 0.30, "keyword": 0.35},
    "impact": {"category": 0.40, "location": 0.25, "keyword": 0.35},
    "global_connect": {"country": 0.45, "industry": 0.25, "keyword": 0.30},
    "notifications": {"category": 0.35, "unread": 0.40, "keyword": 0.25},
}


def expand_synonyms(term: str) -> Set[str]:
    """Return normalized term plus any documented synonyms."""
    t = (term or "").strip().lower()
    if not t:
        return set()
    expanded = {t}
    for group in SYNONYM_GROUPS:
        if t in group or any(t in g for g in group if len(t) >= 3):
            expanded.update(group)
    return expanded


def _get_field(record: Any, key: str, default: Any = None) -> Any:
    if isinstance(record, dict):
        return record.get(key, default)
    return getattr(record, key, default)


def _as_list(val: Any) -> List[str]:
    if val is None:
        return []
    if isinstance(val, (list, tuple, set)):
        return [str(v).strip() for v in val if v is not None and str(v).strip()]
    return [p.strip() for p in str(val).split(",") if p.strip()]


def _parse_iso_dt(val: Any) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val
    try:
        return datetime.fromisoformat(str(val))
    except ValueError:
        return None


@dataclass
class FilterCriteria:
    query: str = ""
    exact_filters: Dict[str, Any] = field(default_factory=dict)
    partial_filters: Dict[str, Any] = field(default_factory=dict)
    exclude_filters: Dict[str, Any] = field(default_factory=dict)
    numeric_ranges: Dict[str, Tuple[Optional[float], Optional[float]]] = field(default_factory=dict)
    date_ranges: Dict[str, Tuple[Optional[str], Optional[str]]] = field(default_factory=dict)
    skills: List[str] = field(default_factory=list)
    use_synonyms: bool = True
    logic: str = "AND"  # AND | OR
    sort_by: str = "relevance"
    page: int = 1
    limit: int = 20


@dataclass
class DomainFilterConfig:
    domain: str
    id_field: str = "id"
    searchable_fields: List[str] = field(default_factory=list)
    skill_fields: List[str] = field(default_factory=lambda: ["skills"])
    eligibility_fn: Optional[Callable[[Any, AuthenticatedUser], bool]] = None
    ranking_weights: Dict[str, float] = field(default_factory=dict)


def extract_structured_filters_from_nl(prompt: str, domain: str = "alumni") -> Dict[str, Any]:
    """
    Convert natural-language queries into validated structured filter criteria.
    Deterministic extraction (zero external dependency), safe against SQL/prompt injection.
    """
    text = (prompt or "").strip()
    low = text.lower()
    extracted: Dict[str, Any] = {"domain": domain}

    # Year / Batch (e.g. 2012..2030)
    years = [int(y) for y in re.findall(r"\b(20[1-3][0-9])\b", low)]
    if years:
        if len(years) >= 2 and any(k in low for k in ("between", "from", "to", "-")):
            extracted["min_year"] = min(years)
            extracted["max_year"] = max(years)
        else:
            extracted["graduation_year"] = years[0]

    # Departments
    dept_map = {
        "information technology": "Information Technology",
        "computer science": "Computer Science",
        "cse": "Computer Science",
        "ai & data science": "AI & Data Science",
        "data science": "AI & Data Science",
        "ece": "ECE",
        "eee": "EEE",
        "mechanical": "Mechanical Engineering",
        "civil": "Civil Engineering",
    }
    for kw, canonical in dept_map.items():
        if re.search(rf"\b{re.escape(kw)}\b", low):
            extracted["department"] = canonical
            break

    # Country / Location
    for c_kw, canonical in (
        ("japan", "Japan"),
        ("tokyo", "Tokyo"),
        ("india", "India"),
        ("bengaluru", "Bengaluru"),
        ("chennai", "Chennai"),
        ("united states", "United States"),
        ("usa", "United States"),
        ("san francisco", "San Francisco"),
        ("germany", "Germany"),
        ("berlin", "Berlin"),
        ("singapore", "Singapore"),
        ("london", "London"),
        ("uk", "United Kingdom"),
        ("canada", "Canada"),
        ("australia", "Australia"),
    ):
        if re.search(rf"\b{re.escape(c_kw)}\b", low):
            if canonical in ("Japan", "India", "United States", "Germany", "Singapore", "United Kingdom", "Canada", "Australia"):
                extracted["country"] = canonical
            else:
                extracted["location"] = canonical
            break

    # Industry
    for ind_kw in ("software", "artificial intelligence", "cloud computing", "fintech", "e-commerce", "automotive", "robotics", "cybersecurity", "saas", "semiconductors"):
        if ind_kw in low:
            extracted["industry"] = ind_kw
            break

    # Flags
    if any(k in low for k in ("mentor", "mentorship", "guidance", "guide")):
        extracted["mentor_opt_in"] = True
    if any(k in low for k in ("higher studies", "masters", "ms ", "m.s", "phd", "mba", "m.tech")):
        extracted["higher_studies"] = True
    if any(k in low for k in ("founder", "startup", "entrepreneur")):
        extracted["entrepreneur"] = True

    # Skills
    known_skills = ["python", "pytorch", "fastapi", "java", "react native", "typescript", "go", "aws", "gcp", "azure", "docker", "kubernetes", "langgraph", "ros 2", "sql", "nlp"]
    matched_skills = [sk for sk in known_skills if re.search(rf"\b{re.escape(sk)}\b", low)]
    if matched_skills:
        extracted["skills"] = matched_skills

    # OR vs AND hint
    if re.search(r"\b(or|either)\b", low) and not re.search(r"\band\b", low):
        extracted["logic"] = "OR"

    return extracted


def _match_value(candidate: Any, target_val: Any, exact: bool, use_synonyms: bool) -> bool:
    if candidate is None:
        return False
    targets = _as_list(target_val) if not isinstance(target_val, bool) else [target_val]
    if not targets:
        return True

    if isinstance(candidate, bool):
        return any(bool(t) == candidate for t in targets)

    cand_list = _as_list(candidate) if isinstance(candidate, (list, tuple, set)) else [str(candidate).strip()]
    cand_lower = [c.lower() for c in cand_list if c]
    if not cand_lower:
        return False

    for t in targets:
        t_low = str(t).strip().lower()
        if not t_low:
            continue
        if exact:
            if any(c == t_low for c in cand_lower):
                return True
        else:
            terms = expand_synonyms(t_low) if use_synonyms else {t_low}
            if any(term in c for c in cand_lower for term in terms):
                return True
    return False


def execute_two_stage_filter(
    records: List[Any],
    config: DomainFilterConfig,
    criteria: FilterCriteria,
    user: AuthenticatedUser,
) -> Dict[str, Any]:
    """
    Execute Stage A (Mandatory Eligibility) followed by Stage B (Domain Filtering,
    Weighted Relevance Ranking, Explainable Match Reasons, Pagination & No-Result Relaxation).
    """
    t0 = time.perf_counter()

    if not user.is_active:
        return {
            "items": [],
            "total": 0,
            "page": criteria.page,
            "limit": criteria.limit,
            "total_pages": 0,
            "elapsed_ms": 0.0,
            "relaxation_suggestions": ["Account is inactive."],
        }

    # ── Stage A: Mandatory Eligibility Filtering & Deduplication ──
    eligible: List[Any] = []
    seen_ids: Set[str] = set()
    for rec in records:
        if config.eligibility_fn is not None and not config.eligibility_fn(rec, user):
            continue
        rec_id = str(_get_field(rec, config.id_field, "")).strip().lower()
        if rec_id:
            if rec_id in seen_ids:
                continue
            seen_ids.add(rec_id)
        eligible.append(rec)

    logic = (criteria.logic or "AND").strip().upper()
    if logic not in ("AND", "OR"):
        logic = "AND"
    weights = config.ranking_weights or DOMAIN_RANKING_WEIGHTS.get(config.domain, {"skills": 0.5, "keyword": 0.5})

    # Track per-criterion pass counts on eligible set for intelligent no-result diagnostics
    criterion_hits: Dict[str, int] = {}

    # ── Stage B: Domain Filtering + Relevance Scoring ──
    scored: List[Tuple[float, Any, List[str]]] = []
    q_low = (criteria.query or "").strip().lower()

    for rec in eligible:
        # 1. Exclude conditions always eliminate matching records
        excluded = False
        for field_name, ex_val in criteria.exclude_filters.items():
            if ex_val is not None and _match_value(_get_field(rec, field_name), ex_val, exact=False, use_synonyms=False):
                excluded = True
                break
        if excluded:
            continue

        # 2. Keyword query filter (across configured authorized fields)
        kw_matched = True
        if q_low:
            haystack = " ".join(str(_get_field(rec, f, "") or "") for f in config.searchable_fields).lower()
            tokens = [tok for tok in re.split(r"\s+", q_low) if tok]
            kw_matched = all(
                any(syn in haystack for syn in (expand_synonyms(tok) if criteria.use_synonyms else {tok}))
                for tok in tokens
            )
            criterion_hits["query"] = criterion_hits.get("query", 0) + (1 if kw_matched else 0)
            if not kw_matched:
                continue

        # 3. Structured criteria checks (AND / OR)
        checks: List[bool] = []
        reasons: List[str] = []
        score = 0.0

        if q_low and kw_matched:
            score += weights.get("keyword", 0.15)
            reasons.append(f"Matched keyword '{criteria.query.strip()}'")

        for field_name, val in criteria.exact_filters.items():
            if val is None or val == "" or val is False:
                continue
            ok = _match_value(_get_field(rec, field_name), val, exact=True, use_synonyms=False)
            checks.append(ok)
            criterion_hits[field_name] = criterion_hits.get(field_name, 0) + (1 if ok else 0)
            if ok:
                score += weights.get(field_name, 0.20)
                reasons.append(f"Matched {field_name}: {val}")

        for field_name, val in criteria.partial_filters.items():
            if val is None or val == "":
                continue
            ok = _match_value(_get_field(rec, field_name), val, exact=False, use_synonyms=criteria.use_synonyms)
            checks.append(ok)
            criterion_hits[field_name] = criterion_hits.get(field_name, 0) + (1 if ok else 0)
            if ok:
                score += weights.get(field_name, 0.20)
                reasons.append(f"Matched {field_name}: {_get_field(rec, field_name)}")

        for field_name, (min_v, max_v) in criteria.numeric_ranges.items():
            raw = _get_field(rec, field_name)
            try:
                num = float(raw) if raw is not None else None
            except (TypeError, ValueError):
                num = None
            ok = num is not None and (min_v is None or num >= min_v) and (max_v is None or num <= max_v)
            checks.append(ok)
            criterion_hits[field_name] = criterion_hits.get(field_name, 0) + (1 if ok else 0)
            if ok:
                score += 0.15
                reasons.append(f"{field_name} in range ({int(num)})")

        for field_name, (start_s, end_s) in criteria.date_ranges.items():
            dt = _parse_iso_dt(_get_field(rec, field_name))
            s_dt = _parse_iso_dt(start_s)
            e_dt = _parse_iso_dt(end_s)
            ok = dt is not None and (s_dt is None or dt >= s_dt) and (e_dt is None or dt <= e_dt)
            checks.append(ok)
            criterion_hits[field_name] = criterion_hits.get(field_name, 0) + (1 if ok else 0)
            if ok:
                score += 0.15
                reasons.append("Date within requested window")

        if criteria.skills:
            rec_skills: List[str] = []
            for sf in config.skill_fields:
                rec_skills.extend(_as_list(_get_field(rec, sf)))
            matched_sk = [
                sk for sk in criteria.skills
                if _match_value(rec_skills, sk, exact=False, use_synonyms=criteria.use_synonyms)
            ]
            ok = len(matched_sk) > 0
            checks.append(ok)
            criterion_hits["skills"] = criterion_hits.get("skills", 0) + (1 if ok else 0)
            if ok:
                overlap_ratio = len(matched_sk) / max(1, len(criteria.skills))
                score += weights.get("skills", 0.35) * overlap_ratio
                reasons.append(f"Matched skills: {', '.join(matched_sk[:3])}")

        if checks:
            passed = all(checks) if logic == "AND" else any(checks)
            if not passed:
                continue

        # Bonus for verified / mentor availability when ranking
        if _get_field(rec, "mentor_opt_in") is True:
            score += weights.get("availability", 0.10)
            if not any("mentor" in r.lower() for r in reasons):
                reasons.append("Available for mentorship")

        scored.append((round(min(score, 1.0), 4), rec, reasons))

    # Sorting
    sort_mode = (criteria.sort_by or "relevance").strip().lower()
    if sort_mode == "name_asc":
        scored.sort(key=lambda t: str(_get_field(t[1], "full_name") or _get_field(t[1], "title") or _get_field(t[1], "name") or "").lower())
    elif sort_mode == "year_desc":
        scored.sort(key=lambda t: -int(_get_field(t[1], "graduation_year") or _get_field(t[1], "expected_graduation_year") or 0))
    elif sort_mode == "year_asc":
        scored.sort(key=lambda t: int(_get_field(t[1], "graduation_year") or _get_field(t[1], "expected_graduation_year") or 9999))
    elif sort_mode == "company_asc":
        scored.sort(key=lambda t: str(_get_field(t[1], "current_company") or _get_field(t[1], "company") or "zzz").lower())
    elif sort_mode == "date_asc":
        scored.sort(key=lambda t: str(_get_field(t[1], "start_time") or _get_field(t[1], "created_at") or "9999"))
    elif sort_mode == "date_desc":
        scored.sort(key=lambda t: str(_get_field(t[1], "created_at") or ""), reverse=True)
    else:
        scored.sort(key=lambda t: -t[0])

    total = len(scored)
    page = max(1, criteria.page)
    limit = max(1, min(100, criteria.limit))
    start = (page - 1) * limit
    page_slice = scored[start : start + limit]

    relaxation_suggestions: List[str] = []
    if total == 0 and eligible:
        restrictive = [k for k, cnt in criterion_hits.items() if cnt == 0]
        if restrictive:
            relaxation_suggestions.append(f"No eligible records matched: {', '.join(restrictive)}. Try relaxing these optional filters.")
        if logic == "AND" and len(criterion_hits) > 1:
            relaxation_suggestions.append("Switch filter combination from AND to OR to broaden matches.")

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "items": [t[1] for t in page_slice],
        "match_metadata": [{"score": t[0], "reasons": t[2]} for t in page_slice],
        "total": total,
        "eligible_count": len(eligible),
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit if total > 0 else 0,
        "elapsed_ms": elapsed_ms,
        "relaxation_suggestions": relaxation_suggestions,
    }
