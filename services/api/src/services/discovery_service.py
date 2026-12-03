"""
MSGI One — Real Member Discovery & New Member Notification Service
Supports privacy-aware discovery of real authenticated accounts alongside clearly tagged
synthetic demo accounts, connection/follow actions, dismissal persistence, and
rate-limited, deduplicated new-member notifications.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from src.core.dependencies import AuthenticatedUser
from src.db.local_kv_store import load_namespace, save_item
from src.services.alumni_service import _SYNTHETIC_ALUMNI_STORE
from src.services.notifications_service import create_notification

# In-memory discovery registry hydrated from durable local SQLite store
_REAL_MEMBER_STORE: Dict[str, Dict[str, Any]] = load_namespace("real_members")
_CONNECTIONS_STORE: Dict[str, Set[str]] = {
    uid: set(ids) for uid, ids in load_namespace("connections").items()
}
_DISMISSED_STORE: Dict[str, Set[str]] = {
    uid: set(ids) for uid, ids in load_namespace("dismissed_recs").items()
}
_NOTIFIED_NEW_MEMBERS: Set[Tuple[str, str]] = set()  # (new_user_id, recipient_user_id)
_RECIPIENT_NOTIF_BUCKET: Dict[str, List[float]] = {}  # recipient_id -> timestamps

_MAX_NEW_MEMBER_NOTIFS_PER_HOUR = 5


def register_or_update_real_member(
    user_id: str,
    email: str,
    first_name: str,
    last_name: str,
    roles: List[str],
    is_verified: bool,
    is_profile_complete: bool,
    institution: Optional[str] = None,
    department: Optional[str] = None,
    graduation_year: Optional[int] = None,
    skills: Optional[List[str]] = None,
    career_interests: Optional[List[str]] = None,
    industry: Optional[str] = None,
    headline: Optional[str] = None,
    current_company: Optional[str] = None,
    current_title: Optional[str] = None,
    profile_visibility: str = "institution_only",
    discoverable: bool = True,
    new_member_notifications: bool = True,
) -> Dict[str, Any]:
    """Upsert a real authenticated user into the member discovery index."""
    existing = _REAL_MEMBER_STORE.get(user_id, {})
    is_synthetic = email.endswith(("@example.msgi.edu", "@synthetic.msgi.local"))
    record = {
        "user_id": user_id,
        "full_name": f"{first_name} {last_name}".strip(),
        "roles": roles or ["student"],
        "primary_role": (roles or ["student"])[0],
        "is_verified": is_verified,
        "is_profile_complete": is_profile_complete,
        "is_synthetic": is_synthetic,
        "provenance": "synthetic_demo" if is_synthetic else (
            "institutional_verified" if is_verified else "user_registered"
        ),
        "institution": institution or existing.get("institution") or "Meenakshi Sundararajan Engineering College",
        "department": department if department is not None else existing.get("department"),
        "graduation_year": graduation_year if graduation_year is not None else existing.get("graduation_year"),
        "skills": list(skills) if skills is not None else list(existing.get("skills", [])),
        "career_interests": (
            list(career_interests) if career_interests is not None else list(existing.get("career_interests", []))
        ),
        "industry": industry if industry is not None else existing.get("industry"),
        "headline": headline if headline is not None else existing.get("headline"),
        "current_company": current_company if current_company is not None else existing.get("current_company"),
        "current_title": current_title if current_title is not None else existing.get("current_title"),
        "profile_visibility": profile_visibility,
        "discoverable": discoverable,
        "new_member_notifications": new_member_notifications,
        "joined_at": existing.get("joined_at") or datetime.now(timezone.utc).isoformat(),
    }
    _REAL_MEMBER_STORE[user_id] = record
    save_item("real_members", user_id, record)
    return record


def _to_public_discovery_card(rec: Dict[str, Any], connected_ids: Set[str]) -> Dict[str, Any]:
    """Project member record to safe public discovery card (never exposes email/phone/resume/precise location)."""
    return {
        "user_id": rec["user_id"],
        "full_name": rec["full_name"],
        "primary_role": rec["primary_role"],
        "roles": rec["roles"],
        "institution": rec.get("institution"),
        "department": rec.get("department"),
        "graduation_year": rec.get("graduation_year"),
        "headline": rec.get("headline"),
        "current_company": rec.get("current_company"),
        "current_title": rec.get("current_title"),
        "industry": rec.get("industry"),
        "skills": list(rec.get("skills", []))[:6],
        "career_interests": list(rec.get("career_interests", []))[:4],
        "is_verified": bool(rec.get("is_verified", False)),
        "is_synthetic": bool(rec.get("is_synthetic", False)),
        "provenance": rec.get("provenance", "user_registered"),
        "joined_at": rec.get("joined_at"),
        "is_connected": rec["user_id"] in connected_ids,
    }


def _is_eligible_for_discovery(rec: Dict[str, Any], viewer: AuthenticatedUser) -> bool:
    if rec["user_id"] == viewer.id:
        return False
    if not rec.get("discoverable", True):
        return False
    if rec.get("profile_visibility") == "private":
        return False
    if not rec.get("is_profile_complete", False):
        return False
    # Only expose verified or explicitly completed non-synthetic accounts
    return bool(rec.get("is_verified", False) or rec.get("is_profile_complete", False))


def _relevance_score(candidate: Dict[str, Any], viewer_rec: Optional[Dict[str, Any]], viewer_connected: Set[str]) -> int:
    score = 0
    if not viewer_rec:
        return 1
    if candidate.get("institution") and candidate.get("institution") == viewer_rec.get("institution"):
        score += 3
    if candidate.get("department") and candidate.get("department") == viewer_rec.get("department"):
        score += 4
    if candidate.get("graduation_year") and candidate.get("graduation_year") == viewer_rec.get("graduation_year"):
        score += 2
    if candidate.get("industry") and candidate.get("industry") == viewer_rec.get("industry"):
        score += 2
    cand_skills = {s.lower() for s in candidate.get("skills", [])}
    viewer_skills = {s.lower() for s in viewer_rec.get("skills", [])}
    score += len(cand_skills & viewer_skills) * 2
    cand_interests = {s.lower() for s in candidate.get("career_interests", [])}
    viewer_interests = {s.lower() for s in viewer_rec.get("career_interests", [])}
    score += len(cand_interests & viewer_interests) * 2
    # 2nd-degree connection boost
    cand_conns = _CONNECTIONS_STORE.get(candidate["user_id"], set())
    if cand_conns & viewer_connected:
        score += 3
    return score


def get_member_discovery(viewer: AuthenticatedUser, limit: int = 12) -> Dict[str, Any]:
    """Return categorized, privacy-compliant member discovery sections."""
    connected = _CONNECTIONS_STORE.get(viewer.id, set())
    dismissed = _DISMISSED_STORE.get(viewer.id, set())
    viewer_rec = _REAL_MEMBER_STORE.get(viewer.id)

    # Combine real members + clearly tagged synthetic demo profiles
    all_candidates: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()

    for rec in _REAL_MEMBER_STORE.values():
        if rec["user_id"] not in seen_ids and _is_eligible_for_discovery(rec, viewer):
            seen_ids.add(rec["user_id"])
            all_candidates.append(rec)

    for alum in _SYNTHETIC_ALUMNI_STORE:
        uid = alum["user_id"]
        if uid in seen_ids or uid == viewer.id:
            continue
        if not alum.get("is_verified") or not alum.get("is_profile_public", True):
            continue
        seen_ids.add(uid)
        all_candidates.append(
            {
                "user_id": uid,
                "full_name": alum["full_name"],
                "roles": ["alumni"],
                "primary_role": "alumni",
                "is_verified": True,
                "is_profile_complete": True,
                "is_synthetic": True,
                "provenance": "synthetic_demo",
                "institution": "Meenakshi Sundararajan Engineering College",
                "department": alum.get("major"),
                "graduation_year": alum.get("graduation_year"),
                "skills": list(alum.get("skills", [])),
                "career_interests": [],
                "industry": alum.get("industry"),
                "headline": alum.get("headline"),
                "current_company": alum.get("current_company"),
                "current_title": alum.get("current_title"),
                "profile_visibility": "institution_only",
                "discoverable": True,
                "joined_at": "2026-11-01T00:00:00+00:00",
            }
        )

    # Recently joined (prioritize real newly registered accounts, sorted desc by joined_at)
    real_only = [c for c in all_candidates if not c.get("is_synthetic") and c["user_id"] not in dismissed]
    recently_joined = sorted(real_only, key=lambda r: r.get("joined_at", ""), reverse=True)[:limit]
    if len(recently_joined) < 4:
        # Fill with synthetic demo cards clearly marked is_synthetic=True
        demo_fill = [c for c in all_candidates if c.get("is_synthetic") and c["user_id"] not in dismissed]
        recently_joined.extend(demo_fill[: max(0, 4 - len(recently_joined))])

    non_dismissed = [c for c in all_candidates if c["user_id"] not in dismissed]
    ranked = sorted(
        non_dismissed,
        key=lambda c: (not c.get("is_synthetic"), _relevance_score(c, viewer_rec, connected)),
        reverse=True,
    )

    suggested_alumni = [c for c in ranked if "alumni" in c.get("roles", [])][:limit]
    suggested_students = [c for c in ranked if "student" in c.get("roles", [])][:limit]
    suggested_professionals = [
        c
        for c in ranked
        if any(r in ("alumni", "faculty", "recruiter") for r in c.get("roles", []))
    ][:limit]

    return {
        "recently_joined": [_to_public_discovery_card(c, connected) for c in recently_joined],
        "people_you_may_know": [_to_public_discovery_card(c, connected) for c in ranked[:limit]],
        "suggested_alumni": [_to_public_discovery_card(c, connected) for c in suggested_alumni],
        "suggested_students": [_to_public_discovery_card(c, connected) for c in suggested_students],
        "suggested_professionals": [_to_public_discovery_card(c, connected) for c in suggested_professionals],
    }


def connect_member(actor: AuthenticatedUser, target_user_id: str) -> Dict[str, Any]:
    """Connect/follow a discoverable member and notify them if permitted."""
    if actor.id == target_user_id:
        return {"connected": False, "target_user_id": target_user_id, "reason": "self"}
    conns = _CONNECTIONS_STORE.setdefault(actor.id, set())
    already_connected = target_user_id in conns
    conns.add(target_user_id)
    save_item("connections", actor.id, sorted(conns))
    if not already_connected:
        target_rec = _REAL_MEMBER_STORE.get(target_user_id)
        if not target_rec or target_rec.get("new_member_notifications", True):
            actor_name = f"{actor.first_name or ''} {actor.last_name or ''}".strip() or "A member"
            create_notification(
                user_id=target_user_id,
                event_type="connection_received",
                entity_id=actor.id,
                title="New Connection",
                message=f"{actor_name} connected with you on MSGI One.",
                payload={"user_id": actor.id, "route": f"/(tabs)/profile?userId={actor.id}"},
            )
    return {"connected": True, "target_user_id": target_user_id, "already_connected": already_connected}


def dismiss_recommendation(actor: AuthenticatedUser, target_user_id: str) -> Dict[str, Any]:
    """Dismiss a member recommendation so it is hidden from future discovery lists."""
    dismissed = _DISMISSED_STORE.setdefault(actor.id, set())
    dismissed.add(target_user_id)
    save_item("dismissed_recs", actor.id, sorted(dismissed))
    return {"dismissed": True, "target_user_id": target_user_id}


def notify_peers_of_new_member(new_member: Dict[str, Any]) -> int:
    """
    Notify relevant peers when a real user completes onboarding and opts into discovery.
    Enforces relevance matching, deduplication, notification preferences, and hourly rate limiting.
    """
    if new_member.get("is_synthetic"):
        return 0
    if not new_member.get("discoverable", True) or new_member.get("profile_visibility") == "private":
        return 0
    if not new_member.get("is_profile_complete", False):
        return 0

    now_ts = datetime.now(timezone.utc).timestamp()
    new_uid = new_member["user_id"]
    sent_count = 0

    for recipient_id, recipient in _REAL_MEMBER_STORE.items():
        if recipient_id == new_uid:
            continue
        if not recipient.get("new_member_notifications", True):
            continue
        if (new_uid, recipient_id) in _NOTIFIED_NEW_MEMBERS:
            continue

        # Relevance check: same institution, department, or overlapping interests/skills
        same_inst = bool(
            new_member.get("institution") and new_member.get("institution") == recipient.get("institution")
        )
        same_dept = bool(
            new_member.get("department") and new_member.get("department") == recipient.get("department")
        )
        overlap_skills = bool(
            {s.lower() for s in new_member.get("skills", [])}
            & {s.lower() for s in recipient.get("skills", [])}
        )
        if not (same_inst or same_dept or overlap_skills):
            continue

        # Hourly rate limit per recipient
        bucket = [t for t in _RECIPIENT_NOTIF_BUCKET.get(recipient_id, []) if now_ts - t < 3600]
        if len(bucket) >= _MAX_NEW_MEMBER_NOTIFS_PER_HOUR:
            _RECIPIENT_NOTIF_BUCKET[recipient_id] = bucket
            continue

        bucket.append(now_ts)
        _RECIPIENT_NOTIF_BUCKET[recipient_id] = bucket
        _NOTIFIED_NEW_MEMBERS.add((new_uid, recipient_id))

        create_notification(
            user_id=recipient_id,
            event_type="new_member_joined",
            entity_id=new_uid,
            title="New Member Joined MSGI One",
            message=f"A new member from your institution ({new_member['full_name']}) has joined MSGI One.",
            payload={
                "user_id": new_uid,
                "route": f"/(tabs)/profile?userId={new_uid}",
            },
        )
        sent_count += 1

    return sent_count
