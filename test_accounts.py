import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
import accounts, dashboard


class Access(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, value in [
            ("accounts.DB", Path(tmp.name) / "users.db"),
            ("dashboard.jobs", {"j": {"state": "complete"}}),
        ]:
            p = patch(name, value)
            p.start()
            self.addCleanup(p.stop)
        self.admin = self.client()
        self.setup = {
            "mode": "setup",
            "name": "First",
            "email": "first@example.com",
            "club": "Test",
            "password": "test-only-password",
        }
        self.assertEqual(
            self.admin.post("/api/login", json=self.setup).status_code, 200
        )

    def client(self):
        return TestClient(
            dashboard.app,
            base_url="http://localhost",
            headers={"origin": "http://localhost"},
        )

    def join(self, role):
        c = self.client()
        email = role + "@example.com"
        invite = self.admin.post(
            "/api/team", json=dict(action="invite", email=email, role=role)
        ).json()
        body = dict(
            self.setup, mode="join", email=email, code=invite["code"], role="Admin"
        )
        self.assertEqual(c.post("/api/login", json=body).status_code, 200)
        self.assertEqual(c.get("/api/session").json()["user"]["role"], role)
        self.assertEqual(self.client().post("/api/login", json=body).status_code, 400)
        return c

    def test_roles(self):
        for role in accounts.ROLES:
            c = self.join(role)
            manager = role in ("Admin", "President")
            self.assertEqual(c.get("/api/team").status_code, 200 if manager else 403)
            self.assertEqual(
                c.post("/api/team", json=dict(action="rename", club="New")).status_code,
                200 if manager else 403,
            )
            self.assertEqual(
                c.post("/api/approval", json=dict(id="j", approved=True)).status_code,
                403 if role == "Officer" else 200,
            )
            if role == "Officer":
                for cmd in ["SAVE\nExample | body", "TAG 1 foo", "delete 1"]:
                    self.assertEqual(
                        c.post(
                            "/api/tool", json=dict(role="organizer", text=cmd)
                        ).status_code,
                        403,
                    )
        self.assertTrue(self.admin.get("/api/state").json()["approved"]["j"])

    def test_sessions(self):
        c = self.client()
        self.assertEqual(c.get("/api/state").status_code, 401)
        for path in ["plan", "tool", "team", "approval", "partner"]:
            self.assertEqual(c.post("/api/" + path, json={}).status_code, 401)
        self.assertEqual(c.post("/api/login", json=self.setup).status_code, 409)
        self.assertEqual(
            c.post(
                "/api/login", json=dict(self.setup, mode="login", password="wrong")
            ).status_code,
            401,
        )
        self.assertEqual(
            c.post("/api/login", json=dict(self.setup, mode="login")).status_code, 200
        )
        self.assertEqual(
            c.post("/api/team", json={"action": "remove", "id": 1}).status_code, 400
        )
        self.assertEqual(
            c.post(
                "/api/logout", json={}, headers={"origin": "http://elsewhere"}
            ).status_code,
            403,
        )
        token = c.cookies.get(accounts.COOKIE)
        c.post("/api/logout", json={})
        c.cookies.set(accounts.COOKIE, token)
        self.assertEqual(c.get("/api/state").status_code, 401)

    def test_membership_changes(self):
        c = self.join("President")
        uid = c.get("/api/session").json()["user"]["id"]
        self.admin.post("/api/team", json=dict(action="role", role="Officer", id=uid))
        self.assertEqual(c.get("/api/team").status_code, 403)
        self.admin.post("/api/team", json=dict(action="remove", id=uid))
        self.assertEqual(c.get("/api/state").status_code, 401)
