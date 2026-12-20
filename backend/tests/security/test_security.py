"""Security tests: the checks that matter most for a security tool."""
import unittest
from pathlib import Path

from backend.security import throttle
from backend.tests.helpers import CODE, SQL, ApiTestCase, make_zip, patch_scanners

PROTECTED_GET = ["/api/scans/1", "/api/scans/1/findings", "/api/scans/1/report", "/api/scans/1/report.md", "/api/scans/1/export",
                 "/api/scans/1/tests", "/api/history", "/api/dashboard", "/api/notifications", "/api/settings"]
PROTECTED_POST = ["/api/scans", "/api/scans/upload", "/api/scans/1/rescan", "/api/scans/1/explain-all", "/api/scans/1/tests",
                  "/api/findings/1/explain", "/api/findings/1/decision", "/api/notifications/read"]


class AccessControl(ApiTestCase):
    def test_every_protected_endpoint_requires_login(self):
        client = self.app.test_client()
        for url in PROTECTED_GET:
            self.assertEqual(client.get(url).status_code, 401, url)
        for url in PROTECTED_POST:
            self.assertEqual(self.post(client, url).status_code, 401, url)

    def test_post_without_csrf_token_is_rejected_even_when_logged_in(self):
        client = self.logged_in_client()
        for url in ("/api/scans", "/api/notifications/read", "/api/auth/logout"):
            self.assertEqual(client.post(url, json={}).status_code, 400, url)
            self.assertEqual(client.post(url, json={}, headers={"X-CSRF-Token": "wrong"}).status_code, 400, url)

    def test_users_cannot_read_or_change_each_others_data(self):
        owner, intruder = self.logged_in_client("owner_1"), self.logged_in_client("intruder_1")
        with patch_scanners([SQL]):
            scan_id = self.upload(owner, "/api/scans/upload", {"app.py": CODE}).get_json()["scan_id"]
        finding_id = owner.get(f"/api/scans/{scan_id}/findings").get_json()["findings"][0]["id"]
        for url in (f"/api/scans/{scan_id}", f"/api/scans/{scan_id}/findings", f"/api/scans/{scan_id}/report",
                    f"/api/scans/{scan_id}/report.md", f"/api/scans/{scan_id}/export", f"/api/scans/{scan_id}/tests"):
            self.assertEqual(intruder.get(url).status_code, 404, url)
        for url in (f"/api/findings/{finding_id}/explain", f"/api/scans/{scan_id}/explain-all",
                    f"/api/scans/{scan_id}/rescan", f"/api/scans/{scan_id}/tests"):
            self.assertEqual(self.post(intruder, url).status_code, 404, url)
        self.assertEqual(self.post(intruder, f"/api/findings/{finding_id}/decision", {"decision": "approved"}).status_code, 404)
        self.assertEqual(intruder.get("/api/history").get_json()["scans"], [])
        self.assertEqual(intruder.get("/api/dashboard").get_json()["dashboard"]["scans_total"], 0)

    def test_login_lockout_after_repeated_failures(self):
        client = self.logged_in_client("victim_1")
        client = self.app.test_client()
        for _ in range(5):
            self.assertEqual(self.post(client, "/api/auth/login", {"username": "victim_1", "password": "wrong-password"}).status_code, 401)
        locked = self.post(client, "/api/auth/login", {"username": "victim_1", "password": "password123"})
        self.assertEqual(locked.status_code, 429)
        throttle.reset_all()

    def test_session_cookie_flags_and_password_hashing(self):
        client = self.app.test_client()
        cookie = " ".join(client.get("/api/auth/csrf").headers.getlist("Set-Cookie"))
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.post(client, "/api/auth/register", {"username": "cookie_1", "password": "password123"})
        import sqlite3
        conn = sqlite3.connect(self.config["DATABASE"])
        try:
            stored = conn.execute("SELECT password_hash FROM users").fetchone()[0]
        finally:
            conn.close()
        self.assertNotIn("password123", stored)
        self.assertTrue(stored.startswith(("scrypt:", "pbkdf2:")))


class ScanTargetGates(ApiTestCase):
    def test_websites_outside_the_allowed_list_are_refused(self):
        client = self.logged_in_client()
        for target in ("https://example.com", "http://169.254.169.254/latest", "http://user:pw@localhost/", "ftp://localhost", "http://localhost@evil.example"):
            response = self.post(client, "/api/scans", {"kind": "website", "target": target})
            self.assertEqual(response.status_code, 400, target)
        self.assertEqual(client.get("/api/history").get_json()["scans"], [])

    def test_repo_addresses_cannot_inject_git_options_or_other_hosts(self):
        client = self.logged_in_client()
        for target in ("--upload-pack=touch /tmp/pwned", "ext::sh -c touch% /tmp/pwned", "https://gitlab.com/a/b",
                       "file:///etc", "https://github.com/a/b;rm -rf /", "https://github.com/a/b/../c"):
            self.assertEqual(self.post(client, "/api/scans", {"kind": "repo", "target": target}).status_code, 400, target)

    def test_folder_scanning_can_be_switched_off_and_bad_paths_fail(self):
        client = self.logged_in_client()
        self.assertEqual(self.post(client, "/api/scans", {"kind": "folder", "target": str(Path(self.tmp.name) / "nope")}).status_code, 400)
        self.app.config["ALLOW_LOCAL_FOLDERS"] = False
        response = self.post(client, "/api/scans", {"kind": "folder", "target": self.tmp.name})
        self.assertEqual(response.status_code, 400)
        self.assertIn("switched off", response.get_json()["error"])

    def test_unknown_kind_and_garbage_json(self):
        client = self.logged_in_client()
        self.assertEqual(self.post(client, "/api/scans", {"kind": "shell", "target": "ls"}).status_code, 400)
        self.assertEqual(client.post("/api/scans", data="not json", content_type="application/json",
                                     headers={"X-CSRF-Token": self.csrf(client)}).status_code, 400)


class UploadGates(ApiTestCase):
    def test_zip_slip_upload_fails_safely_and_writes_nothing_outside(self):
        client = self.logged_in_client()
        with patch_scanners([]):
            scan_id = self.upload(client, "/api/scans/upload", {"../../evil.py": "x"}).get_json()["scan_id"]
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual(scan["status"], "failed")
        self.assertIn("Unsafe path", scan["note"])
        self.assertFalse((Path(self.tmp.name).parent / "evil.py").exists())
        self.assertFalse((Path(self.tmp.name) / "evil.py").exists())

    def test_non_zip_empty_and_oversized_uploads_are_refused(self):
        import io
        client = self.logged_in_client()
        bad = self.post(client, "/api/scans/upload", data={"file": (io.BytesIO(b"hello"), "x.zip")}, content_type="multipart/form-data")
        self.assertEqual(bad.status_code, 400)
        none = self.post(client, "/api/scans/upload", data={}, content_type="multipart/form-data")
        self.assertEqual(none.status_code, 400)
        big = make_zip({"a.txt": "0" * (2 * 1024 * 1024)})          # MAX_UPLOAD_MB is 1 in tests, and this ZIP compresses small
        padded = big + b"\0" * (2 * 1024 * 1024)
        huge = self.post(client, "/api/scans/upload", data={"file": (io.BytesIO(padded), "big.zip")}, content_type="multipart/form-data")
        self.assertIn(huge.status_code, (400, 413))


class ResponseHardening(ApiTestCase):
    def test_security_headers_on_api_and_static_files(self):
        client = self.app.test_client()
        for url in ("/api/health", "/", "/css/main.css"):
            headers = client.get(url).headers
            self.assertIn("script-src 'self'", headers["Content-Security-Policy"], url)
            self.assertEqual(headers["X-Content-Type-Options"], "nosniff", url)
            self.assertEqual(headers["X-Frame-Options"], "DENY", url)
        self.assertEqual(client.get("/api/health").headers["Cache-Control"], "no-store")

    def test_path_traversal_and_unknown_api_paths(self):
        client = self.app.test_client()
        for url in ("/../backend/config.py", "/..%2fbackend%2fconfig.py", "/%2e%2e/.env", "/js/../../.env"):
            self.assertEqual(client.get(url).status_code, 404, url)
        response = client.get("/api/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["ok"])

    def test_server_errors_do_not_leak_details(self):
        from unittest import mock
        client = self.logged_in_client()
        with mock.patch("backend.routes.dashboard_routes.dashboard_service.build", side_effect=RuntimeError("secret path /etc/x")):
            response = client.get("/api/dashboard")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("/etc/x", response.get_data(as_text=True))

    def test_hostile_text_is_stored_and_returned_as_data(self):
        """Findings can contain attacker-controlled text (site content, file names). The API returns it as JSON;
        the front end must render it with textContent (checked in the front-end tests)."""
        from backend.engines.normalizer import make_finding
        from unittest import mock
        client = self.logged_in_client()
        evil = make_finding("web-checker", "<img src=x onerror=alert(1)>", "low", "http://localhost:5000", "<script>alert(1)</script>")
        with mock.patch("backend.services.job_service.web_checker.check_url", return_value=([evil], [])):
            scan_id = self.post(client, "/api/scans", {"kind": "website", "target": "http://localhost:5000"}).get_json()["scan_id"]
        response = client.get(f"/api/scans/{scan_id}/findings")
        self.assertEqual(response.mimetype, "application/json")
        self.assertEqual(response.get_json()["findings"][0]["title"], "<img src=x onerror=alert(1)>")


if __name__ == "__main__":
    unittest.main()
