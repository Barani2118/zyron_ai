"""Shared test helpers."""
import io
import os
import tempfile
import unittest
import zipfile
from contextlib import ExitStack
from unittest import mock

from backend.app import create_app
from backend.engines.normalizer import make_finding
from backend.scanners.source_code import bandit_scanner, gitleaks_scanner, semgrep_scanner, trivy_scanner
from backend.scanners.source_code.common import ScanResult
from backend.security import throttle

SQL = make_finding("bandit", "B608: hardcoded sql expressions", "medium", "app.py:3", "Possible SQL injection")
SECRET = make_finding("bandit", "B105: hardcoded password string", "low", "app.py:2", "Possible hardcoded password")
CODE = 'import sqlite3\nSECRET = "abc"\nq = "SELECT " + x\n'


def make_zip(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def patch_scanners(bandit_findings):
    """Replace all four source scanners with fakes, so tests do not depend on installed tools."""
    stack = ExitStack()
    for module in (bandit_scanner, semgrep_scanner, gitleaks_scanner, trivy_scanner):
        findings = bandit_findings if module is bandit_scanner else []
        stack.enter_context(mock.patch.object(
            module, "run", lambda *a, _m=module, _f=findings, **k: ScanResult(_m.NAME, list(_f))))
    return stack


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        throttle.reset_all()
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.config = {"TESTING": True, "SYNC_JOBS": True, "STORAGE_DIR": self.tmp.name,
                       "DATABASE": os.path.join(self.tmp.name, "test.db"), "SECRET_KEY": "test-secret",
                       "GEMINI_API_KEY": "", "ALLOWED_HOSTS": ["localhost"], "ALLOW_LOCAL_FOLDERS": True,
                       "ALLOW_TEST_RUN": False, "ENABLE_ZAP": False, "REGISTRATION_OPEN": True, "MAX_UPLOAD_MB": 1}
        self.app = create_app(self.config)

    def tearDown(self):
        self.tmp.cleanup()

    def csrf(self, client):
        client.get("/api/auth/csrf")
        with client.session_transaction() as session:
            return session["csrf"]

    def post(self, client, url, payload=None, **kwargs):
        if "data" in kwargs:
            return client.post(url, headers={"X-CSRF-Token": self.csrf(client)}, **kwargs)
        return client.post(url, json=payload if payload is not None else {},
                           headers={"X-CSRF-Token": self.csrf(client)})

    def logged_in_client(self, username="student1"):
        client = self.app.test_client()
        self.post(client, "/api/auth/register", {"username": username, "password": "password123"})
        response = self.post(client, "/api/auth/login", {"username": username, "password": "password123"})
        self.assertEqual(response.status_code, 200, response.get_json())
        return client

    def upload(self, client, url, files, name="project.zip"):
        return self.post(client, url, data={"file": (io.BytesIO(make_zip(files)), name)},
                         content_type="multipart/form-data")
