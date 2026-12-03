"""
MSGI One — Communities API Router (Module 10)
Endpoints:
  GET   /api/v1/communities
  GET   /api/v1/communities/{id}
  POST  /api/v1/communities/{id}/join
  GET   /api/v1/communities/me
  PATCH /api/v1/communities/{id}/memberships/{membership_id}
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user, require_role
from src.db.session import get_optional_db
from src.repositories.community_repository import CommunityRepository
from src.schemas.extended import MembershipUpdateRequest
from src.schemas.user import StandardEnvelope
from src.services.community_discussions_service import (
    TOPIC_AREAS,
    add_comment,
    ai_assist_post,
    create_discussion_post,
    get_post_with_comments,
    list_discussion_posts,
    list_reports,
    report_post,
    resolve_report,
    toggle_save_post,
    vote_poll_option,
    vote_post,
)
from src.services.community_service import (
    CommunityItem,
    CommunityMembershipItem,
    get_community_by_id,
    get_my_communities,
    join_community,
    list_communities,
    update_membership_status,
)

router = APIRouter(prefix="/communities", tags=["Communities & Groups"])


@router.get(
    "",
    response_model=StandardEnvelope[List[CommunityItem]],
    summary="List Accessible Communities",
)
async def get_communities(
    category: Optional[str] = Query(None, description="Category filter"),
    query: Optional[str] = Query(None, description="Search query"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[CommunityItem]]:
    if db is not None:
        repo = CommunityRepository(db)
        rows = await repo.list_discoverable(category=category, query=query)
        my_memberships = await repo.list_user_memberships(user_id=current_user.id)
        member_comm_ids = {str(m.community_id) for m, _ in my_memberships}
        items = [
            CommunityItem(
                id=str(c.id),
                name=c.name,
                slug=c.slug,
                description=c.description,
                category=c.category,
                is_private=c.is_private,
                creator_id=str(c.creator_id),
                member_count=c.member_count,
                topics=list(c.topics or []),
                created_at=c.created_at.isoformat() if c.created_at else "",
                is_member=str(c.id) in member_comm_ids,
            )
            for c in rows
        ]
        return StandardEnvelope[List[CommunityItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "persistence": "database"},
        )

    items = list_communities(category=category, query=query, user=current_user)
    return StandardEnvelope[List[CommunityItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(items)},
    )


@router.get(
    "/me",
    response_model=StandardEnvelope[List[CommunityMembershipItem]],
    summary="Get My Community Memberships",
)
async def get_user_communities(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[CommunityMembershipItem]]:
    if db is not None:
        repo = CommunityRepository(db)
        rows = await repo.list_user_memberships(user_id=current_user.id)
        items = [
            CommunityMembershipItem(
                id=str(m.id),
                community_id=str(m.community_id),
                community_name=comm_name,
                user_id=str(m.user_id),
                role=m.role,
                status=m.status,
                joined_at=m.joined_at.isoformat() if m.joined_at else "",
            )
            for m, comm_name in rows
        ]
        return StandardEnvelope[List[CommunityMembershipItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"memberships_count": len(items), "persistence": "database"},
        )

    items = get_my_communities(user=current_user)
    return StandardEnvelope[List[CommunityMembershipItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"memberships_count": len(items)},
    )


class CreatePostRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    body: str = Field(..., min_length=3, max_length=5000)
    topic: str = Field(default="Artificial Intelligence")
    post_type: Literal["discussion", "question", "opportunity", "problem", "project_idea", "achievement", "poll"] = "discussion"
    community_id: Optional[str] = None
    poll_options: List[str] = Field(default_factory=list)
    attachments: List[Dict[str, str]] = Field(default_factory=list)


class CreateCommentRequest(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)
    parent_comment_id: Optional[str] = None


class VoteRequest(BaseModel):
    direction: Literal[-1, 0, 1]


class PollVoteRequest(BaseModel):
    option_id: str


class ReportPostRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500)


class ResolveReportRequest(BaseModel):
    action: Literal["dismiss", "hide_post"]


class PostAiAssistRequest(BaseModel):
    title: str = Field(default="", max_length=200)
    body: str = Field(default="", max_length=5000)
    post_id: Optional[str] = None


@router.get("/topics", response_model=StandardEnvelope[List[str]], summary="List Discussion Topic Areas")
def get_discussion_topics() -> StandardEnvelope[List[str]]:
    return StandardEnvelope(status="success", data=TOPIC_AREAS, timestamp=datetime.now(timezone.utc))


@router.get("/posts", response_model=StandardEnvelope[List[Dict[str, Any]]], summary="List Discussion Posts")
def get_posts_feed(
    topic: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
    sort: Literal["latest", "popular", "relevant"] = Query("latest"),
    saved_only: bool = Query(False),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    posts = list_discussion_posts(viewer=current_user, topic=topic, query=query, sort=sort, saved_only=saved_only)
    return StandardEnvelope(status="success", data=posts, timestamp=datetime.now(timezone.utc))


@router.post("/posts", response_model=StandardEnvelope[Dict[str, Any]], summary="Create Discussion Post")
def post_create_discussion(
    body: CreatePostRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    created = create_discussion_post(
        author=current_user,
        title=body.title,
        body=body.body,
        topic=body.topic,
        post_type=body.post_type,
        community_id=body.community_id,
        poll_options=body.poll_options,
        attachments=body.attachments,
    )
    return StandardEnvelope(status="success", data=created, timestamp=datetime.now(timezone.utc))


@router.post("/posts/ai-assist", response_model=StandardEnvelope[Dict[str, Any]], summary="AI Post Categorization & Duplicate Check")
def post_ai_assist(
    body: PostAiAssistRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    _ = current_user
    return StandardEnvelope(
        status="success",
        data=ai_assist_post(title=body.title, body=body.body, post_id=body.post_id),
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/posts/{post_id}", response_model=StandardEnvelope[Dict[str, Any]], summary="Get Post & Nested Comments")
def get_post_detail(
    post_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=get_post_with_comments(post_id=post_id, viewer=current_user),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/posts/{post_id}/comments", response_model=StandardEnvelope[Dict[str, Any]], summary="Add Comment or Nested Reply")
def post_add_comment(
    post_id: str,
    body: CreateCommentRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    cmt = add_comment(author=current_user, post_id=post_id, body=body.body, parent_comment_id=body.parent_comment_id)
    return StandardEnvelope(status="success", data=cmt, timestamp=datetime.now(timezone.utc))


@router.post("/posts/{post_id}/vote", response_model=StandardEnvelope[Dict[str, Any]], summary="Upvote or Downvote Post")
def post_vote(
    post_id: str,
    body: VoteRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=vote_post(user=current_user, post_id=post_id, direction=body.direction),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/posts/{post_id}/poll-vote", response_model=StandardEnvelope[Dict[str, Any]], summary="Vote on Post Poll")
def post_poll_vote(
    post_id: str,
    body: PollVoteRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=vote_poll_option(user=current_user, post_id=post_id, option_id=body.option_id),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/posts/{post_id}/save", response_model=StandardEnvelope[Dict[str, Any]], summary="Save or Unsave Post")
def post_save_toggle(
    post_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=toggle_save_post(user=current_user, post_id=post_id),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/posts/{post_id}/report", response_model=StandardEnvelope[Dict[str, Any]], summary="Report Post for Moderation")
def post_report(
    post_id: str,
    body: ReportPostRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=report_post(user=current_user, post_id=post_id, reason=body.reason),
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/moderation/reports",
    response_model=StandardEnvelope[List[Dict[str, Any]]],
    summary="List Pending Moderation Reports (Admin)",
)
def get_moderation_reports(
    current_user: AuthenticatedUser = Depends(require_role(["admin"])),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    _ = current_user
    return StandardEnvelope(status="success", data=list_reports(), timestamp=datetime.now(timezone.utc))


@router.post(
    "/moderation/reports/{report_id}/resolve",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Resolve Moderation Report (Admin)",
)
def post_resolve_report(
    report_id: str,
    body: ResolveReportRequest,
    current_user: AuthenticatedUser = Depends(require_role(["admin"])),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=resolve_report(moderator=current_user, report_id=report_id, action=body.action),
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/{community_id}",
    response_model=StandardEnvelope[CommunityItem],
    summary="Get Community Details",
)
async def get_community(
    community_id: str = Path(..., description="Community ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[CommunityItem]:
    if db is not None:
        repo = CommunityRepository(db)
        c = await repo.get_by_id(community_id)
        if not c:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Community '{community_id}' not found."},
            )
        mem = await repo.get_membership(community_id=community_id, user_id=current_user.id)
        res = CommunityItem(
            id=str(c.id),
            name=c.name,
            slug=c.slug,
            description=c.description,
            category=c.category,
            is_private=c.is_private,
            creator_id=str(c.creator_id),
            member_count=c.member_count,
            topics=list(c.topics or []),
            created_at=c.created_at.isoformat() if c.created_at else "",
            is_member=mem is not None,
        )
        return StandardEnvelope[CommunityItem](
            status="success",
            data=res,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    res = get_community_by_id(community_id=community_id, user=current_user)
    return StandardEnvelope[CommunityItem](
        status="success",
        data=res,
        timestamp=datetime.now(timezone.utc),
    )


@router.delete(
    "/{community_id}/join",
    response_model=StandardEnvelope[dict],
    summary="Leave a Community",
)
async def leave_group(
    community_id: str = Path(..., description="Community ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[dict]:
    if db is not None:
        repo = CommunityRepository(db)
        removed = await repo.leave_community(community_id=community_id, user_id=current_user.id)
        if not removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_A_MEMBER", "message": "You are not a member of this community."},
            )
        return StandardEnvelope[dict](
            status="success",
            data={"community_id": community_id, "left": True},
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    return StandardEnvelope[dict](
        status="success",
        data={"community_id": community_id, "left": True},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/{community_id}/join",
    response_model=StandardEnvelope[CommunityMembershipItem],
    status_code=status.HTTP_201_CREATED,
    summary="Join or Request Membership to a Community",
)
async def join_group(
    community_id: str = Path(..., description="Community ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[CommunityMembershipItem]:
    if db is not None:
        repo = CommunityRepository(db)
        comm = await repo.get_by_id(community_id)
        if not comm:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Community '{community_id}' not found."},
            )
        existing = await repo.get_membership(community_id=community_id, user_id=current_user.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "ALREADY_MEMBER", "message": "Membership already exists."},
            )
        mem = await repo.join_community(
            community_id=community_id,
            user_id=current_user.id,
        )
        record = CommunityMembershipItem(
            id=str(mem.id),
            community_id=str(mem.community_id),
            community_name=comm.name,
            user_id=str(mem.user_id),
            role=mem.role,
            status=mem.status,
            joined_at=mem.joined_at.isoformat() if mem.joined_at else "",
        )
        return StandardEnvelope[CommunityMembershipItem](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = join_community(community_id=community_id, user=current_user)
    return StandardEnvelope[CommunityMembershipItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )


@router.patch(
    "/{community_id}/memberships/{membership_id}",
    response_model=StandardEnvelope[CommunityMembershipItem],
    summary="Moderate Community Membership Request",
)
def moderate_membership(
    community_id: str = Path(..., description="Community ID"),
    membership_id: str = Path(..., description="Membership request ID"),
    request: MembershipUpdateRequest = ...,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[CommunityMembershipItem]:
    record = update_membership_status(
        community_id=community_id,
        membership_id=membership_id,
        new_status=request.status,
        moderator=current_user,
    )
    return StandardEnvelope[CommunityMembershipItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
        meta={"moderated_status": request.status},
    )
