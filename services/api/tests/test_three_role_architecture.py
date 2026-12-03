"""
MSGI One — Comprehensive Three-Role Architecture & Security Test Suite
Covers Student, Alumni, Admin, Legacy Role Rejection, Privilege Escalation Prevention,
Directory Isolation, Job Referral Permissions, Community Moderation, and AI Capability RBAC.
"""

import pytest
from fastapi.testclient import TestClient

from src.ai.capabilities import execute_capability
from src.core.dependencies import AuthenticatedUser, sanitize_roles
from src.main import app
from src.routers.auth import _issue_dev_session

client = TestClient(app)


def _auth_header(user_id: str, email: str, roles: list[str]) -> dict[str, str]:
    session = _issue_dev_session(
        {"id": user_id, "email": email, "first_name": "Test", "last_name": "User", "roles": roles, "is_verified": True}
    )
    return {"Authorization": f"Bearer {session['access_token']}"}


class TestThreeRoleSecurityAllowlist:
    def test_sanitize_roles_strips_legacy_and_invalid_roles(self):
        assert sanitize_roles(["faculty"]) == ["student"]
        assert sanitize_roles(["recruiter"]) == ["student"]
        assert sanitize_roles(["corporate"]) == ["student"]
        assert sanitize_roles(["superadmin", "hacker"]) == ["student"]
        assert sanitize_roles(["alumni"]) == ["alumni"]
        assert sanitize_roles(["admin"]) == ["admin"]

    def test_dev_register_rejects_admin_and_legacy_roles(self):
        res_admin = client.post(
            "/api/v1/auth/dev-register",
            json={"email": "attacker@example.msgi.edu", "password": "Password123!", "requested_role": "admin"},
        )
        assert res_admin.status_code == 403
        assert res_admin.json()["error"]["code"] == "ADMIN_SELF_ASSIGNMENT_FORBIDDEN"

        for legacy in ("faculty", "recruiter", "corporate", "manager"):
            res_legacy = client.post(
                "/api/v1/auth/dev-register",
                json={"email": f"{legacy}.test@example.msgi.edu", "password": "Password123!", "requested_role": legacy},
            )
            assert res_legacy.status_code == 422
            assert res_legacy.json()["error"]["code"] == "INVALID_ROLE"

    def test_onboarding_rejects_admin_self_escalation_and_legacy_roles(self):
        headers = _auth_header("stu-esc-1", "stu.esc@example.msgi.edu", ["student"])
        res_admin = client.post(
            "/api/v1/users/me/onboard",
            headers=headers,
            json={"first_name": "Stu", "last_name": "Test", "requested_role": "admin"},
        )
        assert res_admin.status_code == 403

        res_recruiter = client.post(
            "/api/v1/users/me/onboard",
            headers=headers,
            json={"first_name": "Stu", "last_name": "Test", "requested_role": "recruiter"},
        )
        assert res_recruiter.status_code == 422


class TestStudentRolePermissions:
    def setup_method(self):
        self.headers = _auth_header("00000000-0000-0000-0000-000000000001", "alex.rivera@example.msgi.edu", ["student"])

    def test_student_can_discover_alumni_with_sop_filters(self):
        res = client.get("/api/v1/alumni?limit=25&logic=AND", headers=self.headers)
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["total"] == 998  # 1,000 minus 1 private opt-out and 1 unverified record
        assert len(data["items"]) == 25

    def test_student_cannot_access_student_directory_or_admin_or_moderation(self):
        assert client.get("/api/v1/alumni/msec-students", headers=self.headers).status_code == 403
        assert client.get("/api/v1/admin/verifications", headers=self.headers).status_code == 403
        assert client.get("/api/v1/admin/summary", headers=self.headers).status_code == 403
        assert client.get("/api/v1/admin/audit-logs", headers=self.headers).status_code == 403
        assert client.get("/api/v1/admin/users", headers=self.headers).status_code == 403
        assert client.get("/api/v1/communities/moderation/reports", headers=self.headers).status_code == 403

    def test_student_cannot_publish_jobs_by_default(self):
        res = client.post(
            "/api/v1/jobs",
            headers=self.headers,
            json={
                "title": "Test Role",
                "company": "Test Co",
                "location": "Chennai",
                "country": "India",
                "opportunity_type": "full_time",
                "workplace_type": "remote",
                "description": "Test description for role validation check.",
            },
        )
        assert res.status_code == 403


class TestAlumniRolePermissions:
    def setup_method(self):
        self.headers = _auth_header("00000000-0000-0000-0000-000000000002", "kenji.sato@example.msgi.edu", ["alumni"])

    def test_alumni_can_discover_students_and_alumni_peers(self):
        stu_res = client.get("/api/v1/alumni/msec-students?limit=25", headers=self.headers)
        assert stu_res.status_code == 200
        assert stu_res.json()["data"]["total"] == 1000
        # Ensure no private email leaks on student items
        for item in stu_res.json()["data"]["items"]:
            assert "email" not in item or item["email"] is None

        alu_res = client.get("/api/v1/alumni?limit=25", headers=self.headers)
        assert alu_res.status_code == 200
        assert alu_res.json()["data"]["total"] == 998

    def test_alumni_can_publish_job_referrals(self):
        res = client.post(
            "/api/v1/jobs",
            headers=self.headers,
            json={
                "title": "Backend Engineer (Alumni Referral)",
                "company": "Rakuten Symphony",
                "location": "Tokyo",
                "country": "Japan",
                "opportunity_type": "full_time",
                "workplace_type": "hybrid",
                "description": "Referral from MSEC Alumni.",
            },
        )
        assert res.status_code == 201

    def test_alumni_cannot_access_admin_governance_or_moderation(self):
        assert client.get("/api/v1/admin/verifications", headers=self.headers).status_code == 403
        assert client.get("/api/v1/admin/users", headers=self.headers).status_code == 403
        assert client.get("/api/v1/admin/audit-logs", headers=self.headers).status_code == 403
        assert client.get("/api/v1/communities/moderation/reports", headers=self.headers).status_code == 403


class TestAdminRolePermissions:
    def setup_method(self):
        self.headers = _auth_header("00000000-0000-0000-0000-000000000003", "sarah.jenkins@example.msgi.edu", ["admin"])

    def test_admin_governance_summary_users_audit_and_moderation(self):
        sum_res = client.get("/api/v1/admin/summary", headers=self.headers)
        assert sum_res.status_code == 200
        s_data = sum_res.json()["data"]
        assert s_data["total_students"] == 1000
        assert s_data["total_alumni"] == 1000

        users_res = client.get("/api/v1/admin/users", headers=self.headers)
        assert users_res.status_code == 200
        assert len(users_res.json()["data"]) >= 3

        audit_res = client.get("/api/v1/admin/audit-logs", headers=self.headers)
        assert audit_res.status_code == 200

        mod_res = client.get("/api/v1/communities/moderation/reports", headers=self.headers)
        assert mod_res.status_code == 200

    def test_admin_role_assignment_rejects_invalid_roles(self):
        res = client.post(
            "/api/v1/admin/users/00000000-0000-0000-0000-000000000001/role",
            headers=self.headers,
            json={"role": "faculty"},
        )
        assert res.status_code == 422


@pytest.mark.asyncio
async def test_ai_capability_rbac_for_three_roles():
    student = AuthenticatedUser(id="s1", email="s@example.msgi.edu", roles=["student"], is_verified=True)
    alumni = AuthenticatedUser(id="a1", email="a@example.msgi.edu", roles=["alumni"], is_verified=True)
    admin = AuthenticatedUser(id="ad1", email="ad@example.msgi.edu", roles=["admin"], is_verified=True)

    # General capability allowed for all 3
    assert (await execute_capability("alumni_discovery", "AI", student)).status == "success"
    assert (await execute_capability("alumni_discovery", "AI", alumni)).status == "success"
    assert (await execute_capability("alumni_discovery", "AI", admin)).status == "success"

    # Admin-only capabilities denied for student, alumni, and legacy faculty
    for cap in ("analytics", "institutional_intelligence"):
        assert (await execute_capability(cap, "metrics", student)).status == "forbidden"
        assert (await execute_capability(cap, "metrics", alumni)).status == "forbidden"
        assert (await execute_capability(cap, "metrics", admin)).status == "success"
