"""
MSGI One — Gemini-Powered Resume Builder & ATS PDF Generator
Generates structured, non-fabricated resumes using user-supplied facts,
supports multiple versions, templates, section regeneration, and pure-Python ATS PDF export.
"""

import json
import textwrap
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from src.ai.provider import provider
from src.core.config import settings
from src.core.dependencies import AuthenticatedUser
from src.db.local_kv_store import load_namespace, save_item


class ProjectEntry(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    description: str = Field(default="", max_length=1000)
    technologies: List[str] = Field(default_factory=list)
    contribution: Optional[str] = Field(default=None, max_length=500)


class ExperienceEntry(BaseModel):
    organization: str = Field(..., min_length=1, max_length=150)
    role: str = Field(..., min_length=1, max_length=150)
    duration: str = Field(default="", max_length=80)
    highlights: List[str] = Field(default_factory=list)


class ResumeProfileInput(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=150)
    email: Optional[str] = Field(default=None, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=40)
    location: Optional[str] = Field(default=None, max_length=120)
    institution: Optional[str] = Field(default="Meenakshi Sundararajan Engineering College", max_length=200)
    department: Optional[str] = Field(default=None, max_length=120)
    degree: Optional[str] = Field(default=None, max_length=120)
    graduation_year: Optional[int] = Field(default=None, ge=1950, le=2035)
    gpa: Optional[str] = Field(default=None, max_length=30)
    headline: Optional[str] = Field(default=None, max_length=200)
    target_role: Optional[str] = Field(default=None, max_length=150)
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    projects: List[ProjectEntry] = Field(default_factory=list)
    internships: List[ExperienceEntry] = Field(default_factory=list)
    work_experience: List[ExperienceEntry] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    courses: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    extracurriculars: List[str] = Field(default_factory=list)
    preferred_roles: List[str] = Field(default_factory=list)
    portfolio_url: Optional[str] = Field(default=None, max_length=300)
    linkedin_url: Optional[str] = Field(default=None, max_length=300)
    github_url: Optional[str] = Field(default=None, max_length=300)


class StructuredResumeContent(BaseModel):
    professional_summary: str = Field(..., min_length=10, max_length=1500)
    education_line: str = Field(default="")
    skills_grouped: Dict[str, List[str]] = Field(default_factory=dict)
    experience_bullets: List[Dict[str, Any]] = Field(default_factory=list)
    project_bullets: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    links: List[str] = Field(default_factory=list)


class ResumeTemplateInfo(BaseModel):
    id: Literal["classic_ats", "modern_executive", "academic_cv"]
    name: str
    description: str
    accent_hex: str


RESUME_TEMPLATES: List[ResumeTemplateInfo] = [
    ResumeTemplateInfo(
        id="classic_ats",
        name="Classic ATS",
        description="Single-column, clean hierarchy optimized for applicant tracking systems.",
        accent_hex="#0B1E3D",
    ),
    ResumeTemplateInfo(
        id="modern_executive",
        name="Modern Executive",
        description="Structured two-tier header with navy/gold institutional emphasis.",
        accent_hex="#C9A227",
    ),
    ResumeTemplateInfo(
        id="academic_cv",
        name="Academic & Research CV",
        description="Highlights coursework, projects, publications, and academic honors.",
        accent_hex="#1E3A5F",
    ),
]


# user_id -> list of saved resume dicts (hydrated from local durable SQLite store)
_RESUME_VERSIONS_STORE: Dict[str, List[Dict[str, Any]]] = load_namespace("resumes")


def compute_resume_completeness(data: ResumeProfileInput) -> Dict[str, Any]:
    """Calculate completeness score (0-100) and missing sections without fabricating data."""
    checks = [
        ("Full Name", bool(data.full_name.strip())),
        ("Education", bool(data.institution and (data.degree or data.department))),
        ("Technical Skills", bool(data.technical_skills or data.programming_languages or data.tools)),
        ("Projects", bool(data.projects)),
        ("Experience / Internships", bool(data.work_experience or data.internships)),
        ("Certifications / Courses", bool(data.certifications or data.courses)),
        ("Achievements / Extracurriculars", bool(data.achievements or data.extracurriculars)),
        ("Portfolio / LinkedIn / GitHub", bool(data.portfolio_url or data.linkedin_url or data.github_url)),
    ]
    completed = sum(1 for _, ok in checks if ok)
    missing = [label for label, ok in checks if not ok]
    score = round((completed / len(checks)) * 100)
    return {"completeness_score": score, "missing_sections": missing}


def _deterministic_resume_content(data: ResumeProfileInput) -> StructuredResumeContent:
    """Format strictly user-supplied facts into a clean ATS-friendly resume structure."""
    role_focus = data.target_role or (data.preferred_roles[0] if data.preferred_roles else None) or data.headline or "Software & Engineering"
    all_skills = list(dict.fromkeys([*data.programming_languages, *data.technical_skills, *data.tools]))
    skill_preview = ", ".join(all_skills[:5]) if all_skills else "core academic and analytical foundations"
    edu_parts = [p for p in [data.degree, data.department, data.institution] if p]
    if data.graduation_year:
        edu_parts.append(f"Class of {data.graduation_year}")
    if data.gpa:
        edu_parts.append(f"GPA: {data.gpa}")
    education_line = " | ".join(edu_parts)

    summary = (
        f"{data.full_name} — {role_focus} candidate"
        + (f" at {data.institution}" if data.institution else "")
        + f" with verified experience in {skill_preview}."
    )

    exp_bullets: List[Dict[str, Any]] = []
    for entry in [*data.work_experience, *data.internships]:
        exp_bullets.append(
            {
                "organization": entry.organization,
                "role": entry.role,
                "duration": entry.duration,
                "highlights": [h for h in entry.highlights if h.strip()] or [f"Contributed as {entry.role} at {entry.organization}."],
            }
        )

    proj_bullets: List[Dict[str, Any]] = []
    for proj in data.projects:
        bullets = [proj.description] if proj.description else []
        if proj.contribution:
            bullets.append(f"Contribution: {proj.contribution}")
        proj_bullets.append(
            {
                "title": proj.title,
                "technologies": proj.technologies,
                "bullets": bullets,
            }
        )

    links = [u for u in [data.linkedin_url, data.github_url, data.portfolio_url] if u]
    skills_grouped: Dict[str, List[str]] = {}
    if data.programming_languages:
        skills_grouped["Languages"] = data.programming_languages
    if data.technical_skills:
        skills_grouped["Technical"] = data.technical_skills
    if data.tools:
        skills_grouped["Tools"] = data.tools
    if data.soft_skills:
        skills_grouped["Soft Skills"] = data.soft_skills

    return StructuredResumeContent(
        professional_summary=summary,
        education_line=education_line,
        skills_grouped=skills_grouped,
        experience_bullets=exp_bullets,
        project_bullets=proj_bullets,
        certifications=[*data.certifications, *data.courses],
        achievements=[*data.achievements, *data.extracurriculars],
        links=links,
    )


def generate_resume_preview(data: ResumeProfileInput, template_id: str = "classic_ats") -> Dict[str, Any]:
    """Generate structured resume content via Gemini (when live) or deterministic formatter, never inventing facts."""
    completeness = compute_resume_completeness(data)
    content = _deterministic_resume_content(data)
    ai_mode = "deterministic"

    if provider.provider_mode == "gemini" and settings.GEMINI_API_KEY:
        try:
            client = provider._get_client()
            from google.genai import types

            system_prompt = (
                "You are an ATS resume editor for MSGI One. "
                "Improve wording, clarity, and structure ONLY using facts provided in the input JSON. "
                "NEVER invent qualifications, degrees, companies, grades, certifications, or skills. "
                "If a section has no data, return an empty list or empty string for it."
            )
            response = client.models.generate_content(
                model=provider.model_name,
                contents=f"Format and polish this resume input strictly without fabricating facts:\n{json.dumps(data.model_dump())}",
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                    response_mime_type="application/json",
                    response_schema=StructuredResumeContent,
                ),
            )
            if response and response.text:
                content = StructuredResumeContent.model_validate_json(response.text)
                ai_mode = "gemini"
        except Exception:
            # Fall back safely to deterministic formatting of user-supplied facts
            ai_mode = "deterministic"

    return {
        "template_id": template_id if template_id in ("classic_ats", "modern_executive", "academic_cv") else "classic_ats",
        "ai_mode": ai_mode,
        "completeness_score": completeness["completeness_score"],
        "missing_sections": completeness["missing_sections"],
        "input_profile": data.model_dump(),
        "content": content.model_dump(),
    }


def list_user_resumes(user: AuthenticatedUser) -> Dict[str, Any]:
    versions = list(_RESUME_VERSIONS_STORE.get(user.id, []))
    return {
        "versions": versions,
        "templates": [t.model_dump() for t in RESUME_TEMPLATES],
    }


def save_resume_version(
    user: AuthenticatedUser,
    title: str,
    template_id: str,
    input_profile: ResumeProfileInput,
    content: StructuredResumeContent,
    target_role: Optional[str] = None,
    visibility: Literal["private", "recruiters_only", "public"] = "private",
    is_primary: bool = True,
    confirm_replace: bool = False,
) -> Dict[str, Any]:
    versions = _RESUME_VERSIONS_STORE.setdefault(user.id, [])
    has_primary = any(v.get("is_primary") for v in versions)
    if is_primary and has_primary and not confirm_replace:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CONFIRM_REPLACE_REQUIRED",
                "message": "A primary resume already exists. Pass confirm_replace=true to replace it or save as a variant.",
            },
        )
    if is_primary:
        for v in versions:
            v["is_primary"] = False

    completeness = compute_resume_completeness(input_profile)
    now_iso = datetime.now(timezone.utc).isoformat()
    record = {
        "id": str(uuid.uuid4()),
        "user_id": user.id,
        "title": title.strip() or "Primary Resume",
        "template_id": template_id,
        "target_role": target_role,
        "visibility": visibility,
        "is_primary": is_primary,
        "completeness_score": completeness["completeness_score"],
        "missing_sections": completeness["missing_sections"],
        "input_profile": input_profile.model_dump(),
        "content": content.model_dump(),
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    versions.insert(0, record)
    save_item("resumes", user.id, versions)
    return record


def update_resume_version(
    user: AuthenticatedUser,
    resume_id: str,
    title: Optional[str] = None,
    template_id: Optional[str] = None,
    visibility: Optional[str] = None,
    content: Optional[StructuredResumeContent] = None,
) -> Dict[str, Any]:
    versions = _RESUME_VERSIONS_STORE.get(user.id, [])
    target = next((v for v in versions if v["id"] == resume_id), None)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESUME_NOT_FOUND", "message": "Resume version not found."},
        )
    if title is not None:
        target["title"] = title.strip() or target["title"]
    if template_id is not None:
        target["template_id"] = template_id
    if visibility is not None:
        target["visibility"] = visibility
    if content is not None:
        target["content"] = content.model_dump()
    target["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_item("resumes", user.id, versions)
    return target


def regenerate_resume_section(user: AuthenticatedUser, resume_id: str, section: str) -> Dict[str, Any]:
    versions = _RESUME_VERSIONS_STORE.get(user.id, [])
    target = next((v for v in versions if v["id"] == resume_id), None)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESUME_NOT_FOUND", "message": "Resume version not found."},
        )
    profile_input = ResumeProfileInput(**target["input_profile"])
    regenerated = generate_resume_preview(profile_input, template_id=target["template_id"])
    new_content = regenerated["content"]
    if section in target["content"] and section in new_content:
        target["content"][section] = new_content[section]
    elif section == "summary":
        target["content"]["professional_summary"] = new_content["professional_summary"]
    target["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_item("resumes", user.id, versions)
    return target


def _escape_pdf_text(text: str) -> str:
    safe = text.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_ats_pdf_bytes(resume: Dict[str, Any]) -> bytes:
    """Build a valid, ATS-friendly PDF 1.4 document using pure Python (no external binaries)."""
    profile = resume.get("input_profile", {})
    content = resume.get("content", {})

    lines: List[tuple[str, int]] = []
    full_name = profile.get("full_name", "MSGI One Member")
    lines.append((full_name.upper(), 16))

    contact_parts = [p for p in [profile.get("email"), profile.get("phone"), profile.get("location")] if p]
    if contact_parts:
        lines.append((" | ".join(contact_parts), 9))
    if content.get("links"):
        lines.append((" | ".join(content["links"]), 9))
    lines.append(("", 8))

    def add_section(heading: str, body_lines: List[str]) -> None:
        if not body_lines:
            return
        lines.append((heading.upper(), 11))
        for raw_line in body_lines:
            for wrapped in textwrap.wrap(raw_line, width=88) or [""]:
                lines.append((wrapped, 10))
        lines.append(("", 6))

    if content.get("professional_summary"):
        add_section("Professional Summary", [content["professional_summary"]])
    if content.get("education_line"):
        add_section("Education", [content["education_line"]])

    skills_grouped = content.get("skills_grouped") or {}
    if skills_grouped:
        skill_lines = [f"{cat}: {', '.join(vals)}" for cat, vals in skills_grouped.items() if vals]
        add_section("Skills", skill_lines)

    exp_list = content.get("experience_bullets") or []
    if exp_list:
        exp_lines: List[str] = []
        for exp in exp_list:
            header = f"{exp.get('role', '')} - {exp.get('organization', '')}"
            if exp.get('duration'):
                header += f" ({exp['duration']})"
            exp_lines.append(header)
            for b in exp.get("highlights", []):
                exp_lines.append(f"  * {b}")
        add_section("Experience", exp_lines)

    proj_list = content.get("project_bullets") or []
    if proj_list:
        proj_lines: List[str] = []
        for p in proj_list:
            techs = ", ".join(p.get("technologies") or [])
            proj_lines.append(f"{p.get('title', 'Project')}" + (f" [{techs}]" if techs else ""))
            for b in p.get("bullets", []):
                proj_lines.append(f"  * {b}")
        add_section("Projects", proj_lines)

    if content.get("certifications"):
        add_section("Certifications & Courses", [f"* {c}" for c in content["certifications"]])
    if content.get("achievements"):
        add_section("Achievements", [f"* {a}" for a in content["achievements"]])

    # Render single-page or multi-page stream commands
    stream_cmds: List[str] = ["BT"]
    y = 750
    for text, size in lines[:58]:
        if y < 55:
            break
        if text:
            font = "/F2" if size >= 11 else "/F1"
            stream_cmds.append(f"{font} {size} Tf")
            stream_cmds.append(f"1 0 0 1 54 {y} Tm ({_escape_pdf_text(text)}) Tj")
        y -= (size + 4)
    stream_cmds.append("ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        f"6 0 obj << /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1") + stream_bytes + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1"))
    return bytes(pdf)
