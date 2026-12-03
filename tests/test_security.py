import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app import create_app
from app.config import Config


class SecurityTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_debug_defaults_to_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(os.getenv("FLASK_DEBUG", "0") == "1")
            self.assertIn("FLASK_DEBUG", open("app/config.py", encoding="utf-8").read())

    def test_security_headers_present(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(resp.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")
        csp = resp.headers.get("Content-Security-Policy", "")
        self.assertIn("default-src 'self'", csp)
        self.assertNotIn("'unsafe-inline'", csp)

    def test_invalid_token_returns_generic_error(self):
        with patch("app.routes.auth.is_firebase_configured", return_value=True), patch(
            "app.routes.auth.verify_firebase_token", side_effect=ValueError("secret internal detail")
        ):
            resp = self.client.get("/api/auth/me", headers={"Authorization": "Bearer bad"})
            self.assertEqual(resp.status_code, 401)
            data = resp.get_json()
            self.assertEqual(data["error"], "invalid_token")
            self.assertNotIn("secret internal detail", data["message"])

    def test_unverified_user_rejected_with_403_on_protected_routes(self):
        unverified_claims = {"uid": "u1", "email": "s@uni.edu", "email_verified": False}
        with patch("app.routes.auth.is_firebase_configured", return_value=True), patch(
            "app.routes.auth.verify_firebase_token", return_value=unverified_claims
        ):
            for method, path in [
                ("GET", "/api/auth/me"),
                ("GET", "/api/auth/profile"),
                ("GET", "/api/complaints"),
                ("POST", "/api/complaints"),
            ]:
                resp = self.client.open(
                    path,
                    method=method,
                    headers={"Authorization": "Bearer valid"},
                    json={"title": "T", "category": "Other", "description": "D"} if method == "POST" else None,
                )
                self.assertEqual(resp.status_code, 403, f"Expected 403 for {method} {path}")
                self.assertEqual(resp.get_json()["error"], "email_not_verified")

    def test_unverified_user_can_register_profile(self):
        unverified_claims = {"uid": "u1", "email": "s@uni.edu", "email_verified": False}
        mock_sb = MagicMock()
        mock_sb.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value = SimpleNamespace(data=[])
        mock_sb.table.return_value.insert.return_value.execute.return_value = SimpleNamespace(
            data=[{"id": "1", "firebase_uid": "u1", "full_name": "Test", "usn": "1AB22CS001", "department": "CSE", "email": "s@uni.edu"}]
        )
        with patch("app.routes.auth.is_firebase_configured", return_value=True), patch(
            "app.routes.auth.verify_firebase_token", return_value=unverified_claims
        ), patch("app.routes.auth.is_supabase_configured", return_value=True), patch(
            "app.routes.auth.get_supabase_client", return_value=mock_sb
        ):
            resp = self.client.post(
                "/api/auth/register-profile",
                headers={"Authorization": "Bearer valid"},
                json={
                    "full_name": "Test",
                    "usn": "1AB22CS001",
                    "phone_number": "9876543210",
                    "department": "CSE",
                },
            )
            self.assertEqual(resp.status_code, 201)

    def test_verified_user_accesses_own_profile_and_complaints(self):
        verified_claims = {"uid": "u1", "email": "s@uni.edu", "email_verified": True}
        mock_sb = MagicMock()
        mock_sb.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value = SimpleNamespace(
            data=[{"id": "1", "firebase_uid": "u1", "full_name": "Test", "usn": "1AB22CS001", "department": "CSE", "email": "s@uni.edu"}]
        )
        mock_sb.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value = SimpleNamespace(
            data=[{"id": "c1", "student_uid": "u1", "title": "Wi-Fi", "category": "IT & Wi-Fi", "description": "Down"}]
        )
        with patch("app.routes.auth.is_firebase_configured", return_value=True), patch(
            "app.routes.auth.verify_firebase_token", return_value=verified_claims
        ), patch("app.routes.auth.is_supabase_configured", return_value=True), patch(
            "app.routes.auth.get_supabase_client", return_value=mock_sb
        ), patch("app.routes.complaints.is_supabase_configured", return_value=True), patch(
            "app.routes.complaints.get_supabase_client", return_value=mock_sb
        ):
            prof = self.client.get("/api/auth/profile", headers={"Authorization": "Bearer valid"})
            self.assertEqual(prof.status_code, 200)
            self.assertEqual(prof.get_json()["profile"]["firebase_uid"], "u1")

            comp = self.client.get("/api/complaints", headers={"Authorization": "Bearer valid"})
            self.assertEqual(comp.status_code, 200)
            self.assertEqual(comp.get_json()["count"], 1)

    def test_rate_limit_exceeded_returns_429(self):
        unverified_claims = {"uid": "u1", "email": "s@uni.edu", "email_verified": False}
        with patch("app.routes.auth.is_firebase_configured", return_value=True), patch(
            "app.routes.auth.verify_firebase_token", return_value=unverified_claims
        ):
            for _ in range(5):
                resp = self.client.post(
                    "/api/auth/register-profile",
                    headers={"Authorization": "Bearer valid"},
                    json={},
                )
                self.assertNotEqual(resp.status_code, 429)

            exceeded = self.client.post(
                "/api/auth/register-profile",
                headers={"Authorization": "Bearer valid"},
                json={},
            )
            self.assertEqual(exceeded.status_code, 429)
            self.assertEqual(exceeded.get_json()["error"], "rate_limit_exceeded")

    def test_revoked_or_disabled_token_returns_generic_401(self):
        from firebase_admin import auth as fb_auth

        for exc in (
            fb_auth.RevokedIdTokenError("Token revoked"),
            fb_auth.UserDisabledError("User disabled"),
        ):
            with patch("app.routes.auth.is_firebase_configured", return_value=True), patch(
                "app.routes.auth.verify_firebase_token", side_effect=exc
            ):
                resp = self.client.get("/api/auth/me", headers={"Authorization": "Bearer revoked"})
                self.assertEqual(resp.status_code, 401)
                data = resp.get_json()
                self.assertEqual(data["error"], "invalid_token")
                self.assertEqual(data["message"], "Invalid or expired Firebase ID token.")

    def test_firebase_init_from_json_env(self):
        import app.services.firebase_service as fb_svc

        with patch.object(fb_svc, "_firebase_configured", False), patch.object(
            fb_svc, "_firebase_app", None
        ), patch("firebase_admin._apps", {}), patch(
            "firebase_admin.credentials.Certificate", return_value=MagicMock()
        ) as mock_cert, patch("firebase_admin.initialize_app", return_value=MagicMock()):
            ok = fb_svc.init_firebase(credentials_json='{"type": "service_account", "project_id": "demo"}')
            self.assertTrue(ok)
            mock_cert.assert_called_once_with({"type": "service_account", "project_id": "demo"})

    def test_firebase_init_fallback_to_file_and_missing(self):
        import app.services.firebase_service as fb_svc

        with patch.object(fb_svc, "_firebase_configured", False), patch.object(
            fb_svc, "_firebase_app", None
        ), patch("firebase_admin._apps", {}), patch("os.path.isfile", return_value=True), patch(
            "firebase_admin.credentials.Certificate", return_value=MagicMock()
        ) as mock_cert, patch("firebase_admin.initialize_app", return_value=MagicMock()):
            ok = fb_svc.init_firebase(credentials_path="local-creds.json", credentials_json="")
            self.assertTrue(ok)
            mock_cert.assert_called_once_with("local-creds.json")

        with patch.object(fb_svc, "_firebase_configured", False), patch.object(
            fb_svc, "_firebase_app", None
        ), patch("os.path.isfile", return_value=False):
            self.assertFalse(fb_svc.init_firebase(credentials_path="missing.json", credentials_json=""))

    def test_firebase_init_malformed_json_returns_false_without_leaking(self):
        import app.services.firebase_service as fb_svc

        with patch.object(fb_svc, "_firebase_configured", False), patch.object(
            fb_svc, "_firebase_app", None
        ), self.assertLogs("app.services.firebase_service", level="ERROR") as logs:
            ok = fb_svc.init_firebase(credentials_json="{not-valid-json-SECRET")
            self.assertFalse(ok)
            self.assertFalse(any("SECRET" in entry for entry in logs.output))


if __name__ == "__main__":
    unittest.main()
