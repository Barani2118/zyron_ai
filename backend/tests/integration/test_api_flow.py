"""End-to-end API journeys. Real scanners are replaced by fakes so the tests are fast and need no internet."""
import importlib.util
import unittest
from pathlib import Path
from unittest import mock

import requests

from backend.engines.normalizer import make_finding
from backend.tests.helpers import CODE, SECRET, SQL, ApiTestCase, make_zip, patch_scanners

XSS = make_finding("web-checker", "Possible reflected XSS in parameter 'q'", "high", "http://localhost:5000/search", "Reflected.")
HEADER = make_finding("web-checker", "Missing header: X-Frame-Options", "low", "http://localhost:5000/", "No header.")
DEMO = Path(__file__).resolve().parents[1] / "fixtures" / "vulnerable_demo_app"


def website_scan(findings, notes=()):
    return mock.patch("backend.services.job_service.web_checker.check_url", return_value=(list(findings), list(notes)))


class WebsiteJourney(ApiTestCase):
    def test_full_journey_scan_explain_approve_rescan_report(self):
        client = self.logged_in_client()
        with website_scan([XSS, HEADER]):
            response = self.post(client, "/api/scans", {"kind": "website", "target": "localhost:5000"})
        self.assertEqual(response.status_code, 201)
        scan_id = response.get_json()["scan_id"]

        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual((scan["status"], scan["progress"], scan["total"]), ("done", 100, 2))
        self.assertEqual(scan["severity"]["high"], 1)
        self.assertTrue(any("Contacting the website" in e["message"] for e in scan["events"]))

        findings = client.get(f"/api/scans/{scan_id}/findings").get_json()
        self.assertEqual(findings["findings"][0]["severity"], "high")            # most severe first
        self.assertNotIn("fingerprint", findings["findings"][0])
        xss_id = findings["findings"][0]["id"]

        # filters
        only_low = client.get(f"/api/scans/{scan_id}/findings?severity=low").get_json()["findings"]
        self.assertEqual([f["severity"] for f in only_low], ["low"])
        self.assertEqual(len(client.get(f"/api/scans/{scan_id}/findings?q=XSS").get_json()["findings"]), 1)

        # approval needs a suggested fix first
        self.assertEqual(self.post(client, f"/api/findings/{xss_id}/decision", {"decision": "approved"}).status_code, 400)
        explained = self.post(client, f"/api/findings/{xss_id}/explain").get_json()["finding"]
        self.assertIn("escape", explained["ai_fix"])
        self.assertIn("offline library", explained["ai_provider"])
        self.assertEqual(self.post(client, f"/api/findings/{xss_id}/decision", {"decision": "approved"}).get_json()["finding"]["decision"], "approved")
        self.assertEqual(self.post(client, f"/api/findings/{xss_id}/decision", {"decision": "banana"}).status_code, 400)
        batch = self.post(client, f"/api/scans/{scan_id}/explain-all").get_json()
        self.assertEqual(batch["explained"], 1)           # only the other finding was still unexplained

        # the developer fixes the XSS and restarts the site; re-scan shows it gone
        with website_scan([HEADER]):
            new_id = self.post(client, f"/api/scans/{scan_id}/rescan").get_json()["scan_id"]
        new_scan = client.get(f"/api/scans/{new_id}").get_json()["scan"]
        self.assertEqual(new_scan["parent_scan_id"], scan_id)
        self.assertEqual((new_scan["comparison"]["before"], new_scan["comparison"]["after"],
                          new_scan["comparison"]["passed"]), (2, 1, 1))
        old = client.get(f"/api/scans/{scan_id}/findings?decision=approved").get_json()["findings"][0]
        self.assertEqual(old["retest_result"], "passed")

        # report, markdown export, fix export
        report = client.get(f"/api/scans/{scan_id}/report").get_json()["report"]
        self.assertEqual(len(report["approved"]), 1)
        self.assertIn("Limitations", client.get(f"/api/scans/{scan_id}/report.md").get_data(as_text=True))
        export = client.get(f"/api/scans/{scan_id}/export")
        self.assertIn("attachment", export.headers["Content-Disposition"])
        self.assertIn("reflected XSS", export.get_data(as_text=True))
        self.assertTrue((Path(self.tmp.name) / "patches" / f"scan_{scan_id}_approved_fixes.md").exists())

        # history, dashboard, notifications
        history = client.get("/api/history?kind=website").get_json()["scans"]
        self.assertEqual([s["id"] for s in history], [new_id, scan_id])
        self.assertEqual(client.get("/api/history?status=failed").get_json()["scans"], [])
        dash = client.get("/api/dashboard").get_json()["dashboard"]
        self.assertEqual(dash["findings_open"], 1)                  # latest scan only: re-scans are not double counted
        self.assertEqual(dash["scans_total"], 2)
        self.assertEqual(dash["decisions"]["pending"], 1)
        notes = client.get("/api/notifications").get_json()
        self.assertEqual(notes["unread"], 2)
        self.post(client, "/api/notifications/read")
        self.assertEqual(client.get("/api/notifications").get_json()["unread"], 0)

    def test_failed_retest_when_the_issue_is_still_there(self):
        client = self.logged_in_client()
        with website_scan([XSS]):
            scan_id = self.post(client, "/api/scans", {"kind": "website", "target": "http://localhost:5000"}).get_json()["scan_id"]
        xss_id = client.get(f"/api/scans/{scan_id}/findings").get_json()["findings"][0]["id"]
        self.post(client, f"/api/findings/{xss_id}/explain")
        self.post(client, f"/api/findings/{xss_id}/decision", {"decision": "approved"})
        with website_scan([XSS]):
            self.post(client, f"/api/scans/{scan_id}/rescan")
        self.assertEqual(client.get(f"/api/scans/{scan_id}/findings").get_json()["findings"][0]["retest_result"], "failed")

    def test_unreachable_website_fails_with_a_friendly_message_and_skips_retest(self):
        client = self.logged_in_client()
        with mock.patch("backend.services.job_service.web_checker.check_url", side_effect=requests.ConnectionError("down")):
            scan_id = self.post(client, "/api/scans", {"kind": "website", "target": "http://localhost:5000"}).get_json()["scan_id"]
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual(scan["status"], "failed")
        self.assertIn("Is your app running", scan["note"])
        self.assertEqual(self.post(client, f"/api/scans/{scan_id}/rescan").status_code, 400)   # only finished scans can be re-scanned
        self.assertIn("failed", client.get("/api/notifications").get_json()["items"][0]["message"])

    def test_rescan_with_an_incomplete_scan_does_not_claim_a_pass(self):
        client = self.logged_in_client()
        with website_scan([XSS]):
            scan_id = self.post(client, "/api/scans", {"kind": "website", "target": "http://localhost:5000"}).get_json()["scan_id"]
        xss_id = client.get(f"/api/scans/{scan_id}/findings").get_json()["findings"][0]["id"]
        self.post(client, f"/api/findings/{xss_id}/explain")
        self.post(client, f"/api/findings/{xss_id}/decision", {"decision": "approved"})
        with website_scan([]), mock.patch.dict(self.app.config, {"ENABLE_ZAP": True}), \
                mock.patch("backend.services.job_service.zap_scanner.run") as zap:
            from backend.scanners.source_code.common import ScanResult
            zap.return_value = ScanResult("zap", [], "ZAP failed", available=True, ran=False)
            self.post(client, f"/api/scans/{scan_id}/rescan")
        self.assertEqual(client.get(f"/api/scans/{scan_id}/findings").get_json()["findings"][0]["retest_result"], "not run")


class SourceJourney(ApiTestCase):
    def test_upload_scan_collects_snippets_and_hides_secret_lines(self):
        client = self.logged_in_client()
        with patch_scanners([SQL, SECRET]):
            response = self.upload(client, "/api/scans/upload", {"app.py": CODE}, name="my project.zip")
        self.assertEqual(response.status_code, 201, response.get_json())
        scan_id = response.get_json()["scan_id"]
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual((scan["status"], scan["kind"], scan["total"]), ("done", "upload", 2))
        by_title = {f["title"][:4]: f for f in client.get(f"/api/scans/{scan_id}/findings").get_json()["findings"]}
        self.assertIn("SELECT", by_title["B608"]["code_snippet"])
        self.assertEqual(by_title["B105"]["code_snippet"], "")                  # the secret line is never kept
        self.assertFalse((Path(self.tmp.name) / "scan-workspaces" / f"scan_{scan_id}").exists())   # workspace is cleaned up
        self.assertFalse((Path(self.tmp.name) / "temp" / f"upload_{scan_id}.zip").exists())

    def test_rescan_of_an_upload_needs_the_fixed_zip(self):
        client = self.logged_in_client()
        with patch_scanners([SQL]):
            scan_id = self.upload(client, "/api/scans/upload", {"app.py": CODE}).get_json()["scan_id"]
            self.assertEqual(self.post(client, f"/api/scans/{scan_id}/rescan").status_code, 400)
            fixed = self.upload(client, f"/api/scans/{scan_id}/rescan", {"app.py": CODE})
        self.assertEqual(fixed.status_code, 201)

    def test_repo_scan_uses_the_github_client_and_cleans_up(self):
        client = self.logged_in_client()

        def fake_clone(url, dest, max_mb=200, timeout=240):
            Path(dest).mkdir(parents=True)
            (Path(dest) / "app.py").write_text(CODE)
            return True, "ok"
        with patch_scanners([SQL]), mock.patch("backend.services.job_service.github.clone_public_repo", side_effect=fake_clone) as clone:
            scan_id = self.post(client, "/api/scans", {"kind": "repo", "target": "https://github.com/octocat/Hello-World.git"}).get_json()["scan_id"]
        self.assertEqual(clone.call_args[0][0], "https://github.com/octocat/Hello-World")
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual((scan["status"], scan["label"]), ("done", "octocat/Hello-World"))
        self.assertFalse((Path(self.tmp.name) / "scan-workspaces" / f"scan_{scan_id}").exists())

    def test_failed_download_gives_a_clear_message(self):
        client = self.logged_in_client()
        with mock.patch("backend.services.job_service.github.clone_public_repo", return_value=(False, "Could not download the repository.")):
            scan_id = self.post(client, "/api/scans", {"kind": "repo", "target": "https://github.com/a/b"}).get_json()["scan_id"]
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual((scan["status"], scan["note"]), ("failed", "Could not download the repository."))

    def test_folder_scan_and_no_scanner_available(self):
        client = self.logged_in_client()
        folder = Path(self.tmp.name) / "proj"
        folder.mkdir()
        (folder / "app.py").write_text(CODE)
        with patch_scanners([SQL]):
            scan_id = self.post(client, "/api/scans", {"kind": "folder", "target": str(folder)}).get_json()["scan_id"]
        self.assertEqual(client.get(f"/api/scans/{scan_id}").get_json()["scan"]["status"], "done")
        self.assertTrue(folder.exists() and (folder / "app.py").exists())         # a local folder is never deleted

        from backend.scanners.source_code import bandit_scanner, gitleaks_scanner, semgrep_scanner, trivy_scanner
        from backend.scanners.source_code.common import unavailable
        stack = [mock.patch.object(m, "run", lambda *a, _m=m, **k: unavailable(_m.NAME, "x"))
                 for m in (bandit_scanner, semgrep_scanner, gitleaks_scanner, trivy_scanner)]
        for patcher in stack:
            patcher.start()
        try:
            scan_id = self.post(client, "/api/scans", {"kind": "folder", "target": str(folder)}).get_json()["scan_id"]
        finally:
            for patcher in stack:
                patcher.stop()
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual(scan["status"], "failed")
        self.assertIn("No scanner could run", scan["note"])

    @unittest.skipUnless(importlib.util.find_spec("bandit"), "Bandit is not installed here (pip install bandit)")
    def test_real_bandit_finds_the_planted_bugs_in_the_demo_app(self):
        client = self.logged_in_client()
        scan_id = self.post(client, "/api/scans", {"kind": "folder", "target": str(DEMO)}).get_json()["scan_id"]
        scan = client.get(f"/api/scans/{scan_id}").get_json()["scan"]
        self.assertEqual(scan["status"], "done", scan["note"])
        titles = " ".join(f["title"] for f in client.get(f"/api/scans/{scan_id}/findings").get_json()["findings"])
        for test_id in ("B105", "B608", "B605", "B201"):
            self.assertIn(test_id, titles)


class TestingModule(ApiTestCase):
    def test_tests_are_off_by_default_and_never_for_uploads_or_repos(self):
        client = self.logged_in_client()
        with patch_scanners([]):
            upload_id = self.upload(client, "/api/scans/upload", {"app.py": CODE}).get_json()["scan_id"]
        info = client.get(f"/api/scans/{upload_id}/tests").get_json()
        self.assertFalse(info["allowed"])
        self.assertIn("never executed", info["reason"])
        self.assertEqual(self.post(client, f"/api/scans/{upload_id}/tests").status_code, 403)

    def test_folder_test_run_only_when_switched_on(self):
        client = self.logged_in_client()
        folder = Path(self.tmp.name) / "proj"
        folder.mkdir()
        (folder / "app.py").write_text(CODE)
        with patch_scanners([]):
            scan_id = self.post(client, "/api/scans", {"kind": "folder", "target": str(folder)}).get_json()["scan_id"]
        self.assertIn("switched off", client.get(f"/api/scans/{scan_id}/tests").get_json()["reason"])
        self.assertEqual(self.post(client, f"/api/scans/{scan_id}/tests").status_code, 403)
        self.app.config["ALLOW_TEST_RUN"] = True
        fake = {"status": "passed", "output": "1 passed"}
        with mock.patch("backend.services.test_service.test_engine.run_tests", return_value=fake):
            result = self.post(client, f"/api/scans/{scan_id}/tests").get_json()["latest"]
        self.assertEqual(result["status"], "passed")
        self.assertEqual(client.get(f"/api/scans/{scan_id}/tests").get_json()["latest"]["output"], "1 passed")


class SettingsAndAuth(ApiTestCase):
    def test_settings_report_tools_and_never_the_key(self):
        client = self.logged_in_client()
        self.app.config["GEMINI_API_KEY"] = "SECRET-KEY-VALUE"
        text = client.get("/api/settings").get_data(as_text=True)
        self.assertNotIn("SECRET-KEY-VALUE", text)
        settings = client.get("/api/settings").get_json()["settings"]
        self.assertTrue(settings["gemini"]["configured"])
        self.assertTrue(any(t["name"] == "Website checker" and t["available"] for t in settings["tools"]))

    def test_me_login_logout(self):
        client = self.app.test_client()
        self.assertIsNone(client.get("/api/auth/me").get_json()["user"])
        client = self.logged_in_client("alice_1")
        self.assertEqual(client.get("/api/auth/me").get_json()["user"]["username"], "alice_1")
        self.post(client, "/api/auth/logout")
        self.assertIsNone(client.get("/api/auth/me").get_json()["user"])

    def test_registration_validation_duplicates_and_closed_signup(self):
        client = self.app.test_client()
        self.assertEqual(self.post(client, "/api/auth/register", {"username": "a", "password": "password123"}).status_code, 400)
        self.assertEqual(self.post(client, "/api/auth/register", {"username": "bob_ok", "password": "short"}).status_code, 400)
        self.assertEqual(self.post(client, "/api/auth/register", {"username": "bob_ok", "password": "password123"}).status_code, 200)
        self.assertEqual(self.post(client, "/api/auth/register", {"username": "bob_ok", "password": "password123"}).status_code, 409)
        self.app.config["REGISTRATION_OPEN"] = False
        self.assertEqual(self.post(client, "/api/auth/register", {"username": "carol_1", "password": "password123"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
