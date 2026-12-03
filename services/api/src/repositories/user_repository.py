"""
MSGI One — User & Identity Asynchronous Repository
Principle: Martin Fowler (Repository Pattern) & Kleppmann (Single Source of Truth).
Manages persistence for Users, Roles, UserRoles, and Sub-type Profiles.
"""

import uuid as _uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.db.models.extended import VerificationRequest
from src.db.models.user import Role, User, UserPreference, UserRole
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> Optional[User]:
        """Fetch user by unique email address."""
        result = await self.session.execute(
            select(User)
            .where(User.email == email.strip().lower())
            .options(
                selectinload(User.user_roles).joinedload(UserRole.role),
                selectinload(User.student_profile),
                selectinload(User.alumni_profile),
                selectinload(User.preferences),
            )
        )
        return result.scalars().first()

    async def get_with_relations(self, user_id: str) -> Optional[User]:
        """Fetch user by ID with eager loading of all profile relations.

        Returns None for non-UUID identifiers instead of raising a PostgreSQL
        casting exception, which would surface as a 500 error.
        """
        # Only PostgreSQL rejects non-UUID strings with a cast error; SQLite
        # UUIDString columns accept arbitrary string IDs in unit tests.
        bind = self.session.bind
        if bind is not None and bind.dialect.name == "postgresql":
            try:
                _uuid.UUID(str(user_id))
            except (ValueError, AttributeError):
                return None

        result = await self.session.execute(
            select(User)
            .where(User.id == user_id)
            .options(
                selectinload(User.user_roles).joinedload(UserRole.role),
                selectinload(User.student_profile),
                selectinload(User.alumni_profile),
                selectinload(User.preferences),
            )
        )
        return result.scalars().first()

    async def update_profile_fields(
        self,
        user_id: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        avatar_url: Optional[str] = None,
    ) -> Optional[User]:
        """Update permitted profile attributes."""
        user = await self.get_with_relations(user_id)
        if not user:
            return None
        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if avatar_url is not None:
            user.avatar_url = avatar_url
        await self.session.flush()
        return user

    async def ensure_user(
        self,
        user_id: str,
        email: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        requested_role: str = "student",
        is_verified: bool = False,
    ) -> User:
        """Idempotently ensure User, default role, preferences, and verification request exist."""
        safe_role = requested_role if requested_role in ("student", "alumni", "faculty", "recruiter") else "student"
        existing = await self.get_with_relations(user_id)
        if not existing:
            # Also check by email in case of partial-failure retry with same email
            existing_by_email = await self.get_by_email(email)
            if existing_by_email:
                existing = existing_by_email

        if not existing:
            user = User(
                id=user_id,
                email=email.strip().lower(),
                first_name=first_name,
                last_name=last_name,
                requested_role=safe_role,
                is_verified=is_verified,
                is_active=True,
            )
            self.session.add(user)
            await self.session.flush()
        else:
            user = existing

        # Ensure default least-privilege 'student' role exists if user has no roles
        existing_roles = (
            await self.session.execute(select(UserRole).where(UserRole.user_id == user.id))
        ).scalars().all()
        if not existing_roles:
            role_row = (await self.session.execute(select(Role).where(Role.id == "student"))).scalars().first()
            if not role_row:
                self.session.add(Role(id="student", description="Default student role"))
                await self.session.flush()
            self.session.add(UserRole(user_id=user.id, role_id="student"))

        # Ensure default user preferences exist
        existing_pref = (
            await self.session.execute(select(UserPreference).where(UserPreference.user_id == user.id))
        ).scalars().first()
        if not existing_pref:
            self.session.add(UserPreference(user_id=user.id))

        # Automatically stage verification request for privileged affiliations
        if safe_role in ("alumni", "faculty", "recruiter") and not user.is_verified:
            existing_vr = (
                await self.session.execute(
                    select(VerificationRequest).where(
                        VerificationRequest.user_id == user.id,
                        VerificationRequest.requested_role == safe_role,
                    )
                )
            ).scalars().first()
            if not existing_vr:
                self.session.add(
                    VerificationRequest(
                        user_id=user.id,
                        requested_role=safe_role,
                        evidence_payload={"source": "auto_registration", "email": user.email},
                        status="pending",
                    )
                )

        await self.session.flush()
        return await self.get_with_relations(user.id) or user
