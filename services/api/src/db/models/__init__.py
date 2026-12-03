"""
MSGI One — Declarative SQLAlchemy 2.0 Unified Models Registry
Exports all 38 application models spanning Phases 1 through 4.
Guarantees clean metadata registration for migrations, reflection, and repository queries.
"""

# Phase 3: AI Intelligence & Audit Trail (6 models)
from src.db.models.ai import (
    AgentAction,
    AgentRun,
    ApprovalRequest,
    CareerRoleSkill,
    LearningResource,
    StudentSkill,
)
from src.db.models.base import Base

# Phase 2: Core Business Modules (7 models)
from src.db.models.core import (
    AlumniChapter,
    Event,
    EventRegistration,
    Job,
    JobApplication,
    MentorProfile,
    MentorRequest,
)

# Phase 4: Extended MVP Modules & Realtime Notifications (12 models)
from src.db.models.extended import (
    AdminAuditLog,
    Community,
    CommunityMembership,
    CourseEnrollment,
    ImpactProgramme,
    Notification,
    Project,
    ProjectMember,
    Startup,
    StartupConnectionRequest,
    VerificationRequest,
    VolunteerInterest,
)

# Phase 1: Identity, Auth & Profiles (13 models)
from src.db.models.user import (
    AlumniLocation,
    AlumniProfile,
    AuditLog,
    ConsentRecord,
    FacultyProfile,
    RecruiterProfile,
    Role,
    Skill,
    StudentProfile,
    User,
    UserPreference,
    UserRole,
    UserSkill,
)

__all__ = [  # noqa: RUF022
    "Base",
    # Phase 1
    "Role",
    "User",
    "UserRole",
    "AlumniProfile",
    "StudentProfile",
    "FacultyProfile",
    "RecruiterProfile",
    "UserPreference",
    "ConsentRecord",
    "AlumniLocation",
    "Skill",
    "UserSkill",
    "AuditLog",
    # Phase 2
    "MentorProfile",
    "MentorRequest",
    "Job",
    "JobApplication",
    "Event",
    "EventRegistration",
    "AlumniChapter",
    # Phase 3
    "CareerRoleSkill",
    "LearningResource",
    "StudentSkill",
    "AgentRun",
    "AgentAction",
    "ApprovalRequest",
    # Phase 4
    "CourseEnrollment",
    "Community",
    "CommunityMembership",
    "VerificationRequest",
    "AdminAuditLog",
    "Project",
    "ProjectMember",
    "Startup",
    "StartupConnectionRequest",
    "ImpactProgramme",
    "VolunteerInterest",
    "Notification",
]
