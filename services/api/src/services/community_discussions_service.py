"""
MSGI One — Communities Reddit-Style Discussion & Moderation Service
Supports posts (text, questions, opportunities, polls), nested comments,
upvotes/downvotes, saved posts, sorting, rate limiting, reporting/moderation,
and Gemini/deterministic AI post categorization, duplicate detection, and thread summaries.
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Set

from fastapi import HTTPException, status

from src.ai.provider import provider
from src.core.config import settings
from src.core.dependencies import AuthenticatedUser
from src.db.local_kv_store import load_namespace, save_item

TOPIC_AREAS = [
    "Artificial Intelligence",
    "Programming",
    "Placement Preparation",
    "Higher Education",
    "Startups",
    "Project Collaboration",
    "College Life",
    "Alumni Discussions",
]

_POST_RATE_LIMIT_WINDOW = 60
_POST_RATE_LIMIT_MAX = 10
_POST_RATE_BUCKETS: Dict[str, List[float]] = {}

_POSTS_STORE: List[Dict[str, Any]] = [
    {
        "id": "post-ai-roadmap-01",
        "community_id": "comm-ai-guild",
        "topic": "Artificial Intelligence",
        "post_type": "discussion",
        "title": "How to transition from Python basics to LangGraph & Agentic AI roles?",
        "body": "Sharing a structured path we used at Rakuten Symphony: start with FastAPI + Pydantic v2, then build stateful graphs with human-in-the-loop checkpoints and pgvector RAG.",
        "author_id": "user-kenji-001",
        "author_name": "Kenji Sato",
        "author_role": "alumni",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"user-kenji-001"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-01T10:00:00+00:00",
    },
    {
        "id": "post-placement-02",
        "community_id": "comm-placement",
        "topic": "Placement Preparation",
        "post_type": "question",
        "title": "What system design topics are most asked for 2026 SDE internships?",
        "body": "Preparing for upcoming campus placement drives. Should we focus more on caching, rate limiting, and SQL indexing or microservices?",
        "author_id": "00000000-0000-0000-0000-000000000001",
        "author_name": "Alex Rivera",
        "author_role": "student",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"00000000-0000-0000-0000-000000000001", "user-kenji-001"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-02T09:30:00+00:00",
    },
    {
        "id": "post-linkedin-sf-03",
        "community_id": "comm-ai-guild",
        "topic": "Artificial Intelligence",
        "post_type": "discussion",
        "title": "From MSEC Chennai to ML Systems Lead in San Francisco — 5 Career Lessons for 2026 Grads",
        "body": "Proud to share that our distributed inference team just shipped a 3x latency reduction! For juniors asking how to break into tier-1 AI teams: (1) Ship 2 end-to-end projects with real benchmarks, (2) Master SQL + Python profiling, (3) Don't hesitate to reach out to alumni on MentorMatch.",
        "author_id": "demo-sf-1",
        "author_name": "Priya Sharma (Demo)",
        "author_role": "alumni",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"user-kenji-001", "demo-sf-1", "demo-blr-1", "demo-chennai-1", "demo-london-1"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-02T14:20:00+00:00",
    },
    {
        "id": "post-naukri-jobs-04",
        "community_id": "comm-placement",
        "topic": "Placement Preparation",
        "post_type": "opportunity",
        "title": "[Naukri/CareerBridge Hiring Pulse] 2026 Chennai & Bengaluru Backend SDE Trends + Referral Slots",
        "body": "Hiring managers across Zoho, PayPal, and Flipkart are prioritizing REST/FastAPI design, PostgreSQL query tuning, and clean Git workflows over rote memorization. I have 4 direct referral slots open in CareerBridge -> Referrals for MSEC 2025/2026 batches.",
        "author_id": "demo-chennai-1",
        "author_name": "Karthik Subramanian (Demo)",
        "author_role": "alumni",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"demo-chennai-1", "demo-chennai-2", "demo-blr-2", "00000000-0000-0000-0000-000000000001"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-02T16:45:00+00:00",
    },
    {
        "id": "post-reddit-poll-05",
        "community_id": "comm-ai-guild",
        "topic": "Programming",
        "post_type": "poll",
        "title": "[Poll] Which backend & AI stack are MSEC alumni engineering teams adopting fastest in 2026?",
        "body": "Curious what everyone is running in production right now — vote below and drop your stack reasoning in the thread!",
        "author_id": "demo-blr-1",
        "author_name": "Rohan Verma (Demo)",
        "author_role": "alumni",
        "poll_options": [
            {"id": "opt-py", "label": "Python + FastAPI + LangGraph", "voters": {"user-kenji-001", "demo-sf-1", "demo-chennai-2"}},
            {"id": "opt-go", "label": "Go + Kubernetes + Kafka", "voters": {"demo-blr-1", "demo-sg-1"}},
            {"id": "opt-ts", "label": "TypeScript + Next.js + Postgres", "voters": {"demo-chennai-3"}},
            {"id": "opt-java", "label": "Java + Spring Boot Microservices", "voters": {"demo-chennai-1"}},
        ],
        "attachments": [],
        "upvotes": {"demo-blr-1", "user-kenji-001", "demo-sg-1"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-02T18:10:00+00:00",
    },
    {
        "id": "post-reddit-ama-06",
        "community_id": "comm-higher-ed",
        "topic": "Higher Education",
        "post_type": "question",
        "title": "AMA: MS in Autonomous Systems (Germany) vs Direct Industry Role — Funding, Visas & Prep",
        "body": "Completed my M.Sc. after graduating from MSEC and now work at Bosch Mobility in Berlin. Happy to answer questions on APS certificates, German public university applications, IELTS/GRE waivers, and student research assistantships.",
        "author_id": "demo-berlin-1",
        "author_name": "Aditya Kulkarni (Demo)",
        "author_role": "alumni",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"demo-berlin-1", "demo-tokyo-2"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-03T06:15:00+00:00",
    },
    {
        "id": "post-startup-sg-07",
        "community_id": "comm-startups",
        "topic": "Startups",
        "post_type": "opportunity",
        "title": "Looking for 2 MSEC Founding Engineers (Geo-Spatial & Mobile) for Seed-Stage SaaS in Singapore",
        "body": "We're building real-time fleet & cold-chain telemetry for Southeast Asia. Looking for builders strong in React Native, Go, or PostGIS. Remote-friendly or Singapore relocation supported.",
        "author_id": "demo-sg-1",
        "author_name": "Neha Iyer (Demo)",
        "author_role": "alumni",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"demo-sg-1", "demo-london-2", "demo-chennai-3"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-03T08:00:00+00:00",
    },
    {
        "id": "post-proj-collab-08",
        "community_id": "comm-ai-guild",
        "topic": "Project Collaboration",
        "post_type": "discussion",
        "title": "Open-Source Call: Bilingual Tamil/English Campus Accessibility Assistant (Contributors Welcome)",
        "body": "Building an open-source voice & document helper for incoming engineering students. Need help with frontend accessibility, Whisper/HF datasets, and Playwright E2E tests.",
        "author_id": "demo-chennai-2",
        "author_name": "Divya Krishnan (Demo)",
        "author_role": "alumni",
        "poll_options": [],
        "attachments": [],
        "upvotes": {"demo-chennai-2", "00000000-0000-0000-0000-000000000001"},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": "2026-12-03T09:20:00+00:00",
    },
]

_COMMENTS_STORE: List[Dict[str, Any]] = [
    {
        "id": "cmt-001",
        "post_id": "post-placement-02",
        "parent_comment_id": None,
        "author_id": "user-kenji-001",
        "author_name": "Kenji Sato",
        "author_role": "alumni",
        "body": "Focus on SQL indexing, idempotency, rate limiting, and clean API contracts before jumping to distributed queues.",
        "upvotes": {"00000000-0000-0000-0000-000000000001"},
        "downvotes": set(),
        "created_at": "2026-12-02T10:15:00+00:00",
    },
    {
        "id": "cmt-002",
        "post_id": "post-placement-02",
        "parent_comment_id": "cmt-001",
        "author_id": "00000000-0000-0000-0000-000000000001",
        "author_name": "Alex Rivera",
        "author_role": "student",
        "body": "Thank you! Practicing PostgreSQL indexing and FastAPI rate limiters this week.",
        "upvotes": set(),
        "downvotes": set(),
        "created_at": "2026-12-02T11:00:00+00:00",
    },
    {
        "id": "cmt-003",
        "post_id": "post-linkedin-sf-03",
        "parent_comment_id": None,
        "author_id": "demo-chennai-1",
        "author_name": "Karthik Subramanian (Demo)",
        "author_role": "alumni",
        "body": "Huge congrats Priya! Benchmarking real latency numbers in a portfolio repo is the #1 differentiator we look for in interviews too.",
        "upvotes": {"demo-sf-1", "user-kenji-001"},
        "downvotes": set(),
        "created_at": "2026-12-02T15:05:00+00:00",
    },
    {
        "id": "cmt-004",
        "post_id": "post-naukri-jobs-04",
        "parent_comment_id": None,
        "author_id": "demo-blr-2",
        "author_name": "Ananya Sharma (Demo)",
        "author_role": "alumni",
        "body": "100% agree — also recommend adding clear architectural trade-offs in your Resume Studio summary.",
        "upvotes": {"demo-chennai-1"},
        "downvotes": set(),
        "created_at": "2026-12-02T17:12:00+00:00",
    },
    {
        "id": "cmt-005",
        "post_id": "post-reddit-poll-05",
        "parent_comment_id": None,
        "author_id": "user-kenji-001",
        "author_name": "Kenji Sato",
        "author_role": "alumni",
        "body": "Python + FastAPI + LangGraph for AI orchestration, paired with Rust/Go microservices for high-throughput gateways.",
        "upvotes": {"demo-blr-1", "demo-sf-1"},
        "downvotes": set(),
        "created_at": "2026-12-02T19:00:00+00:00",
    },
]

_REPORTS_STORE: List[Dict[str, Any]] = []

# Hydrate persisted community posts & comments from durable local SQLite store
for _p in load_namespace("community_posts").values():
    if not any(existing["id"] == _p["id"] for existing in _POSTS_STORE):
        _p["upvotes"] = set(_p.get("upvotes", []))
        _p["downvotes"] = set(_p.get("downvotes", []))
        _p["saved_by"] = set(_p.get("saved_by", []))
        _POSTS_STORE.insert(0, _p)

for _c in load_namespace("community_comments").values():
    if not any(existing["id"] == _c["id"] for existing in _COMMENTS_STORE):
        _c["upvotes"] = set(_c.get("upvotes", []))
        _c["downvotes"] = set(_c.get("downvotes", []))
        _COMMENTS_STORE.append(_c)


def _serialize_post(post: Dict[str, Any], viewer: AuthenticatedUser) -> Dict[str, Any]:
    comments_for_post = [c for c in _COMMENTS_STORE if c["post_id"] == post["id"]]
    up = len(post["upvotes"])
    down = len(post["downvotes"])
    viewer_vote = 1 if viewer.id in post["upvotes"] else (-1 if viewer.id in post["downvotes"] else 0)
    return {
        "id": post["id"],
        "community_id": post.get("community_id"),
        "topic": post["topic"],
        "post_type": post["post_type"],
        "title": post["title"],
        "body": post["body"],
        "author_id": post["author_id"],
        "author_name": post["author_name"],
        "author_role": post["author_role"],
        "poll_options": [
            {"id": opt["id"], "label": opt["label"], "votes": len(opt["voters"]), "voted": viewer.id in opt["voters"]}
            for opt in post.get("poll_options", [])
        ],
        "attachments": post.get("attachments", []),
        "score": up - down,
        "upvotes_count": up,
        "downvotes_count": down,
        "viewer_vote": viewer_vote,
        "is_saved": viewer.id in post.get("saved_by", set()),
        "comment_count": len(comments_for_post),
        "created_at": post["created_at"],
    }


def _serialize_comment(c: Dict[str, Any], viewer: AuthenticatedUser) -> Dict[str, Any]:
    up = len(c["upvotes"])
    down = len(c["downvotes"])
    viewer_vote = 1 if viewer.id in c["upvotes"] else (-1 if viewer.id in c["downvotes"] else 0)
    return {
        "id": c["id"],
        "post_id": c["post_id"],
        "parent_comment_id": c.get("parent_comment_id"),
        "author_id": c["author_id"],
        "author_name": c["author_name"],
        "author_role": c["author_role"],
        "body": c["body"],
        "score": up - down,
        "viewer_vote": viewer_vote,
        "created_at": c["created_at"],
    }


def list_discussion_posts(
    viewer: AuthenticatedUser,
    topic: Optional[str] = None,
    query: Optional[str] = None,
    sort: Literal["latest", "popular", "relevant"] = "latest",
    saved_only: bool = False,
) -> List[Dict[str, Any]]:
    visible = [p for p in _POSTS_STORE if not p.get("is_hidden")]
    if topic:
        visible = [p for p in visible if p["topic"].lower() == topic.strip().lower()]
    if saved_only:
        visible = [p for p in visible if viewer.id in p.get("saved_by", set())]
    if query and query.strip():
        q = query.strip().lower()
        visible = [
            p
            for p in visible
            if q in p["title"].lower() or q in p["body"].lower() or q in p["topic"].lower()
        ]

    serialized = [_serialize_post(p, viewer) for p in visible]
    if sort == "popular":
        serialized.sort(key=lambda p: (p["score"], p["comment_count"]), reverse=True)
    elif sort == "relevant":
        serialized.sort(key=lambda p: (p["comment_count"] + p["score"]), reverse=True)
    else:
        serialized.sort(key=lambda p: p["created_at"], reverse=True)
    return serialized


def create_discussion_post(
    author: AuthenticatedUser,
    title: str,
    body: str,
    topic: str = "Artificial Intelligence",
    post_type: str = "discussion",
    community_id: Optional[str] = None,
    poll_options: Optional[List[str]] = None,
    attachments: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    now = time.monotonic()
    bucket = [ts for ts in _POST_RATE_BUCKETS.get(author.id, []) if now - ts < _POST_RATE_LIMIT_WINDOW]
    if len(bucket) >= _POST_RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": "RATE_LIMIT_EXCEEDED", "message": "Posting too frequently. Please wait a minute."},
        )
    bucket.append(now)
    _POST_RATE_BUCKETS[author.id] = bucket

    author_name = f"{author.first_name or ''} {author.last_name or ''}".strip() or author.email.split("@")[0]
    opts = [
        {"id": f"opt-{idx}-{uuid.uuid4().hex[:6]}", "label": lbl.strip(), "voters": set()}
        for idx, lbl in enumerate(poll_options or [])
        if lbl.strip()
    ]
    post = {
        "id": f"post-{uuid.uuid4().hex[:10]}",
        "community_id": community_id,
        "topic": topic if topic in TOPIC_AREAS else "Alumni Discussions",
        "post_type": post_type,
        "title": title.strip(),
        "body": body.strip(),
        "author_id": author.id,
        "author_name": author_name,
        "author_role": (author.roles or ["student"])[0],
        "poll_options": opts,
        "attachments": attachments or [],
        "upvotes": {author.id},
        "downvotes": set(),
        "saved_by": set(),
        "is_hidden": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _POSTS_STORE.insert(0, post)
    save_item(
        "community_posts",
        post["id"],
        {
            **post,
            "upvotes": sorted(post["upvotes"]),
            "downvotes": sorted(post["downvotes"]),
            "saved_by": sorted(post["saved_by"]),
        },
    )
    return _serialize_post(post, author)


def get_post_with_comments(post_id: str, viewer: AuthenticatedUser) -> Dict[str, Any]:
    post = next((p for p in _POSTS_STORE if p["id"] == post_id and not p.get("is_hidden")), None)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "POST_NOT_FOUND", "message": "Discussion post not found."},
        )
    comments = [_serialize_comment(c, viewer) for c in _COMMENTS_STORE if c["post_id"] == post_id]
    return {"post": _serialize_post(post, viewer), "comments": comments}


def add_comment(
    author: AuthenticatedUser,
    post_id: str,
    body: str,
    parent_comment_id: Optional[str] = None,
) -> Dict[str, Any]:
    post = next((p for p in _POSTS_STORE if p["id"] == post_id and not p.get("is_hidden")), None)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "POST_NOT_FOUND", "message": "Discussion post not found."},
        )
    if parent_comment_id:
        parent = next((c for c in _COMMENTS_STORE if c["id"] == parent_comment_id and c["post_id"] == post_id), None)
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PARENT_COMMENT_NOT_FOUND", "message": "Parent comment not found."},
            )
    author_name = f"{author.first_name or ''} {author.last_name or ''}".strip() or author.email.split("@")[0]
    cmt = {
        "id": f"cmt-{uuid.uuid4().hex[:10]}",
        "post_id": post_id,
        "parent_comment_id": parent_comment_id,
        "author_id": author.id,
        "author_name": author_name,
        "author_role": (author.roles or ["student"])[0],
        "body": body.strip(),
        "upvotes": {author.id},
        "downvotes": set(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _COMMENTS_STORE.append(cmt)
    save_item(
        "community_comments",
        cmt["id"],
        {
            **cmt,
            "upvotes": sorted(cmt["upvotes"]),
            "downvotes": sorted(cmt["downvotes"]),
        },
    )
    return _serialize_comment(cmt, author)


def vote_post(user: AuthenticatedUser, post_id: str, direction: Literal[-1, 0, 1]) -> Dict[str, Any]:
    post = next((p for p in _POSTS_STORE if p["id"] == post_id), None)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "POST_NOT_FOUND", "message": "Post not found."})
    post["upvotes"].discard(user.id)
    post["downvotes"].discard(user.id)
    if direction == 1:
        post["upvotes"].add(user.id)
    elif direction == -1:
        post["downvotes"].add(user.id)
    return _serialize_post(post, user)


def vote_poll_option(user: AuthenticatedUser, post_id: str, option_id: str) -> Dict[str, Any]:
    post = next((p for p in _POSTS_STORE if p["id"] == post_id), None)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "POST_NOT_FOUND", "message": "Post not found."})
    found = False
    for opt in post.get("poll_options", []):
        opt["voters"].discard(user.id)
        if opt["id"] == option_id:
            opt["voters"].add(user.id)
            found = True
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "OPTION_NOT_FOUND", "message": "Poll option not found."})
    return _serialize_post(post, user)


def toggle_save_post(user: AuthenticatedUser, post_id: str) -> Dict[str, Any]:
    post = next((p for p in _POSTS_STORE if p["id"] == post_id), None)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "POST_NOT_FOUND", "message": "Post not found."})
    saved: Set[str] = post.setdefault("saved_by", set())
    if user.id in saved:
        saved.discard(user.id)
    else:
        saved.add(user.id)
    return _serialize_post(post, user)


def report_post(user: AuthenticatedUser, post_id: str, reason: str) -> Dict[str, Any]:
    post = next((p for p in _POSTS_STORE if p["id"] == post_id), None)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "POST_NOT_FOUND", "message": "Post not found."})
    rep = {
        "id": f"rep-{uuid.uuid4().hex[:8]}",
        "post_id": post_id,
        "post_title": post["title"],
        "reported_by": user.id,
        "reason": reason.strip(),
        "status": "pending_review",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _REPORTS_STORE.append(rep)
    return rep


def list_reports() -> List[Dict[str, Any]]:
    return list(_REPORTS_STORE)


def resolve_report(moderator: AuthenticatedUser, report_id: str, action: Literal["dismiss", "hide_post"]) -> Dict[str, Any]:
    rep = next((r for r in _REPORTS_STORE if r["id"] == report_id), None)
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "REPORT_NOT_FOUND", "message": "Report not found."})
    rep["status"] = "resolved"
    rep["resolution"] = action
    rep["resolved_by"] = moderator.id
    if action == "hide_post":
        post = next((p for p in _POSTS_STORE if p["id"] == rep["post_id"]), None)
        if post:
            post["is_hidden"] = True
    return rep


def ai_assist_post(title: str, body: str, post_id: Optional[str] = None) -> Dict[str, Any]:
    """Categorize post, detect likely duplicates, and summarize thread using Gemini or deterministic logic."""
    text_lower = f"{title} {body}".lower()
    suggested_topic = "Alumni Discussions"
    if any(k in text_lower for k in ("ai", "llm", "langgraph", "machine learning", "gemini")):
        suggested_topic = "Artificial Intelligence"
    elif any(k in text_lower for k in ("internship", "placement", "interview", "resume")):
        suggested_topic = "Placement Preparation"
    elif any(k in text_lower for k in ("startup", "founder", "pitch", "mvp")):
        suggested_topic = "Startups"
    elif any(k in text_lower for k in ("python", "react", "typescript", "api", "sql")):
        suggested_topic = "Programming"

    # Duplicate detection via token overlap
    words = {w for w in text_lower.split() if len(w) > 3}
    duplicates = []
    for p in _POSTS_STORE:
        if p["id"] == post_id or p.get("is_hidden"):
            continue
        p_words = {w for w in f"{p['title']} {p['body']}".lower().split() if len(w) > 3}
        if words and len(words & p_words) / max(1, len(words)) >= 0.35:
            duplicates.append({"id": p["id"], "title": p["title"]})

    thread_summary = None
    if post_id:
        comments = [c["body"] for c in _COMMENTS_STORE if c["post_id"] == post_id]
        if comments:
            thread_summary = f"Thread has {len(comments)} replies. Key takeaway: {comments[0][:180]}"

    ai_mode = "deterministic"
    if provider.provider_mode == "gemini" and settings.GEMINI_API_KEY:
        try:
            client = provider._get_client()
            resp = client.models.generate_content(
                model=provider.model_name,
                contents=f"Suggest one concise improvement tip (under 40 words) for this community post:\nTitle: {title}\nBody: {body}",
            )
            if resp and resp.text:
                thread_summary = resp.text.strip()
                ai_mode = "gemini"
        except Exception:
            ai_mode = "deterministic"

    return {
        "suggested_topic": suggested_topic,
        "potential_duplicates": duplicates[:3],
        "summary_or_suggestion": thread_summary or "Add concrete context, tools used, or what you already tried to get faster replies.",
        "ai_mode": ai_mode,
    }
