import html
import unittest
from types import SimpleNamespace
from unittest import mock
from urllib.parse import parse_qsl, urlparse

from requests.structures import CaseInsensitiveDict

from backend.scanners.website import web_checker

ALLOWED = ["localhost", "127.0.0.1"]
GOOD = {"Content-Security-Policy": "default-src 'self'", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
        "Referrer-Policy": "same-origin", "Permissions-Policy": "camera=()", "Strict-Transport-Security": "max-age=1"}


def response(url, headers=None, cookies=(), status=200, text=""):
    raw = SimpleNamespace(headers=SimpleNamespace(getlist=lambda name: list(cookies)))
    return SimpleNamespace(url=url, headers=CaseInsensitiveDict(headers or {}), raw=raw, status_code=status, text=text)


def titles(findings):
    return [f["title"] for f in findings]


def vulnerable_site(url, **kwargs):
    """Behaves like the demo app: reflects input raw and crashes with a debug page on a quote."""
    parts = urlparse(url)
    params = dict(parse_qsl(parts.query))
    html_type = {"Content-Type": "text/html", "Server": "Werkzeug/3.0 Python/3.12"}
    if parts.path == "/":
        return response(url, html_type, ["visitor=guest-123; Path=/"], text='<a href="/search?q=alice">Search</a>')
    if parts.path == "/search":
        q = params.get("q", "")
        if "'" in q:
            return response(url, html_type, status=500, text="Werkzeug Debugger Traceback (most recent call last) sqlite3.OperationalError: unrecognized token")
        return response(url, html_type, text=f"<p>Results for {q}: []</p>")
    return response(url, html_type, status=404, text="not found")


def safe_site(url, **kwargs):
    parts = urlparse(url)
    params = dict(parse_qsl(parts.query))
    headers = {**GOOD, "Content-Type": "text/html"}
    if parts.path == "/":
        return response(url, headers, text='<a href="/search?q=alice">Search</a>')
    if parts.path == "/search":
        return response(url, headers, text=f"<p>Results for {html.escape(params.get('q', ''))}</p>")
    return response(url, headers, status=404, text="not found")


def no_trace(*args, **kwargs):
    return response(args[1], status=405)


class AnalyseTests(unittest.TestCase):
    def test_bare_local_app_is_flagged(self):
        found = titles(web_checker.analyse(response("http://localhost:5000/", {"Server": "Werkzeug/3.0 Python/3.12"},
                                                    ["visitor=guest-123; Path=/"])))
        for expected in ("Missing header: Content-Security-Policy", "Server header reveals the software version",
                         "Cookie 'visitor' is missing the HttpOnly flag", "Cookie 'visitor' is missing the SameSite flag"):
            self.assertIn(expected, found)
        self.assertNotIn("Missing header: Strict-Transport-Security", found)
        self.assertNotIn("Site is served over HTTP, not HTTPS", found)

    def test_well_configured_https_site_is_clean(self):
        resp = response("https://site.example/", GOOD, ["sid=1; Secure; HttpOnly; SameSite=Lax; Path=/"])
        self.assertEqual(web_checker.analyse(resp), [])

    def test_http_on_real_host_and_cors_wildcard(self):
        found = titles(web_checker.analyse(response("http://site.example/", {**GOOD, "Access-Control-Allow-Origin": "*"})))
        self.assertIn("Site is served over HTTP, not HTTPS", found)
        self.assertIn("CORS allows every website to read responses", found)

    def test_frame_ancestors_replaces_x_frame_options(self):
        headers = {**GOOD, "Content-Security-Policy": "frame-ancestors 'none'"}
        del headers["X-Frame-Options"]
        self.assertNotIn("Missing header: X-Frame-Options", titles(web_checker.analyse(response("https://s.example/", headers))))


class ProbeTests(unittest.TestCase):
    def run_scan(self, site, url="http://localhost:5000/"):
        with mock.patch("backend.scanners.website.web_checker.requests.get", side_effect=site), \
             mock.patch("backend.scanners.website.web_checker.requests.request", side_effect=no_trace), \
             mock.patch.object(web_checker, "DELAY", 0):
            return web_checker.check_url(url, ALLOWED)

    def test_vulnerable_site_is_detected(self):
        findings, warnings = self.run_scan(vulnerable_site)
        found = titles(findings)
        self.assertIn("Possible reflected XSS in parameter 'q'", found)
        self.assertIn("Possible SQL injection in parameter 'q'", found)
        self.assertIn("Detailed error pages are shown (debug mode)", found)
        self.assertTrue(all(f["source"] == "web-checker" for f in findings))

    def test_safe_site_has_no_injection_findings(self):
        findings, warnings = self.run_scan(safe_site)
        found = titles(findings)
        self.assertFalse([t for t in found if "XSS" in t or "SQL" in t or "error" in t.lower()], found)
        self.assertEqual(found, [])

    def test_page_without_parameters_gives_a_helpful_warning(self):
        def plain(url, **kw):
            return response(url, {**GOOD, "Content-Type": "text/html"}, status=200 if urlparse(url).path == "/" else 404, text="hello")
        findings, warnings = self.run_scan(plain)
        self.assertTrue(any("No page with parameters" in w for w in warnings))

    def test_exposed_env_file_is_found_and_catch_all_sites_are_skipped(self):
        def leaky(url, **kw):
            path = urlparse(url).path
            if path == "/.env":
                return response(url, {"Content-Type": "text/plain"}, text="DB_PASSWORD=hunter2\nSECRET=x")
            return response(url, {**GOOD, "Content-Type": "text/html"}, status=200 if path == "/" else 404, text="x")
        found = titles(self.run_scan(leaky)[0])
        self.assertIn("Sensitive file exposed: /.env", found)

        def catch_all(url, **kw):
            return response(url, {**GOOD, "Content-Type": "text/html"}, text="DB_PASSWORD=hunter2")
        findings, warnings = self.run_scan(catch_all)
        self.assertNotIn("Sensitive file exposed: /.env", titles(findings))
        self.assertTrue(any("answers 200 even for pages that do not exist" in w for w in warnings))

    def test_every_request_stays_on_allowed_hosts(self):
        calls = []

        def spy(url, **kw):
            calls.append(url)
            return response(url, {**GOOD, "Content-Type": "text/html"},
                            text='<a href="http://evil.example/x?q=1">x</a><a href="/s?q=1">s</a>')
        self.run_scan(spy)
        self.assertTrue(calls)
        self.assertFalse([u for u in calls if "evil.example" in u])

    def test_redirect_to_other_host_is_not_followed(self):
        redirect = response("http://localhost:5000/", {"Location": "http://evil.example/"}, status=302)
        with mock.patch("backend.scanners.website.web_checker.requests.get", return_value=redirect) as get:
            resp, warnings = web_checker.fetch("http://localhost:5000/", ALLOWED)
        self.assertEqual(get.call_count, 1)
        self.assertIn("not followed", warnings[0])

    def test_request_limit_is_enforced(self):
        count = []

        def many(url, **kw):
            count.append(url)
            links = "".join(f'<a href="/p{i}?a=1&b=2&c=3">x</a>' for i in range(30))
            return response(url, {**GOOD, "Content-Type": "text/html"}, text=links)
        with mock.patch.object(web_checker, "MAX_REQUESTS", 12):
            self.run_scan(many)
        self.assertLessEqual(len(count), 12 + 3)    # 12 probes + the start page requests


if __name__ == "__main__":
    unittest.main()
