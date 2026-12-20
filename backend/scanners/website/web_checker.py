"""Website scanner for ONE allowed address, for example your own app on http://localhost:5000.
It sends a small number of ordinary GET requests (plus one TRACE request) and studies the answers.
It never tries to break in: the test inputs contain only harmless marker text."""
import random
import re
import string
import time
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

import requests

from ...engines.normalizer import make_finding
from ...security.url_scope import host_allowed

USER_AGENT = "Zyron-AI-StudentProject/1.0 (security check of my own site)"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}
TIMEOUT = 10
DELAY = 0.05        # pause between requests, to be gentle with the server
MAX_REQUESTS = 60   # hard limit of extra requests per scan
MAX_PAGES = 8       # how many pages with parameters are tested

# header name, severity, why it matters
SECURITY_HEADERS = [
    ("Content-Security-Policy", "medium", "Limits where scripts can load from, which makes cross-site scripting (XSS) much harder."),
    ("X-Content-Type-Options", "low", "Stops the browser from guessing file types. It should be set to 'nosniff'."),
    ("X-Frame-Options", "low", "Stops other sites from showing this page inside a hidden frame (clickjacking)."),
    ("Referrer-Policy", "low", "Controls how much of the page address is shared with other sites."),
    ("Permissions-Policy", "info", "Switches off browser features (camera, location...) that the site does not need."),
    ("Strict-Transport-Security", "medium", "Forces the browser to use HTTPS on every later visit."),
]

# path, title, severity, description, test that recognises the real file
SENSITIVE_PATHS = [
    ("/.env", "Sensitive file exposed: /.env", "high",
     "The .env file usually holds passwords and API keys, and anyone can download it.",
     lambda text: re.search(r"^[A-Za-z_][A-Za-z0-9_]*=.+", text, re.M) is not None),
    ("/.git/HEAD", "Git folder exposed: /.git/HEAD", "high",
     "The .git folder is public, so anyone can download your source code and its history.",
     lambda text: text.startswith("ref:")),
    ("/backup.sql", "Database backup exposed: /backup.sql", "high",
     "A database backup can be downloaded by anyone.",
     lambda text: "INSERT INTO" in text or "CREATE TABLE" in text),
    ("/phpinfo.php", "phpinfo page exposed: /phpinfo.php", "medium",
     "This page shows server settings that help an attacker.",
     lambda text: "phpinfo()" in text or "PHP Version" in text),
    ("/server-status", "Server status page exposed: /server-status", "medium",
     "This page shows live server details that help an attacker.",
     lambda text: "Server Version" in text or "Apache Server Status" in text),
]

SQL_ERRORS = re.compile(r"sqlite3\.\w*Error|unrecognized token|SQL syntax|MySQLdb|psycopg2|SQLSTATE|ORA-\d{5}|"
                        r"syntax error at or near|Unclosed quotation mark", re.I)
DEBUG_MARKERS = ("Werkzeug Debugger", "Traceback (most recent call last)")


def _is_html(response):
    return "html" in response.headers.get("Content-Type", "").lower()


def _text(response):
    return (response.text or "")[:200000]


def with_param(url, name, value):
    """The same URL, but with one query parameter set to a new value."""
    parts = urlparse(url)
    pairs = [(k, value if k == name else v) for k, v in parse_qsl(parts.query, keep_blank_values=True)]
    return urlunparse(parts._replace(query=urlencode(pairs)))


def fetch(url, allowed_hosts, timeout=TIMEOUT, max_redirects=3):
    """GET the page. Redirects are followed only when they stay on an allowed host."""
    warnings = []
    current = url
    response = None
    for _ in range(max_redirects + 1):
        response = requests.get(current, timeout=timeout, allow_redirects=False,
                                headers={"User-Agent": USER_AGENT})
        if response.status_code in (301, 302, 303, 307, 308) and response.headers.get("Location"):
            target = urljoin(current, response.headers["Location"])
            if not host_allowed(target, allowed_hosts):
                warnings.append(f"A redirect to {urlparse(target).hostname} was not followed because that host is not allowed.")
                return response, warnings
            current = target
            continue
        return response, warnings
    warnings.append("Too many redirects; stopped following them.")
    return response, warnings


def _set_cookie_headers(response):
    try:
        return response.raw.headers.getlist("Set-Cookie")
    except AttributeError:
        value = response.headers.get("Set-Cookie")
        return [value] if value else []


def analyse(response):
    """Passive checks: only read the headers and cookies the server already sent."""
    url = response.url
    headers = response.headers
    host = (urlparse(url).hostname or "").lower()
    is_https = url.lower().startswith("https://")
    findings = []

    if not is_https and host not in LOOPBACK:
        findings.append(make_finding("web-checker", "Site is served over HTTP, not HTTPS", "medium", url,
                                     "Traffic can be read or changed on the network. Use HTTPS."))

    csp = headers.get("Content-Security-Policy", "")
    for name, severity, why in SECURITY_HEADERS:
        if name == "Strict-Transport-Security" and not is_https:
            continue
        if name in headers:
            continue
        if name == "X-Frame-Options" and "frame-ancestors" in csp.lower():
            continue
        findings.append(make_finding("web-checker", f"Missing header: {name}", severity, url, why))

    if headers.get("Access-Control-Allow-Origin", "").strip() == "*":
        findings.append(make_finding("web-checker", "CORS allows every website to read responses", "low", url,
                                     "Access-Control-Allow-Origin is '*', so any website can read the answers of this server."))

    server = headers.get("Server", "")
    if re.search(r"\d", server):
        findings.append(make_finding("web-checker", "Server header reveals the software version", "low", url,
                                     f"The server says '{server}'. Attackers use this to look for known bugs."))
    if "X-Powered-By" in headers:
        findings.append(make_finding("web-checker", "X-Powered-By header reveals the technology", "low", url,
                                     f"The server says '{headers['X-Powered-By']}'. Remove this header."))

    for cookie in _set_cookie_headers(response):
        name = cookie.split("=", 1)[0].strip()
        lowered = cookie.lower()
        if "httponly" not in lowered:
            findings.append(make_finding("web-checker", f"Cookie '{name}' is missing the HttpOnly flag", "medium", url,
                                         "JavaScript on the page can read this cookie, so an XSS bug could steal it."))
        if is_https and "secure" not in lowered:
            findings.append(make_finding("web-checker", f"Cookie '{name}' is missing the Secure flag", "medium", url,
                                         "The browser may send this cookie over plain HTTP."))
        if "samesite" not in lowered:
            findings.append(make_finding("web-checker", f"Cookie '{name}' is missing the SameSite flag", "low", url,
                                         "Without SameSite, other sites can more easily trigger actions with this cookie (CSRF)."))
    return findings


class _Probe:
    """The few extra requests. Every request goes through get(), which enforces the allowed-host list
    and the request limit."""

    def __init__(self, start_url, allowed_hosts):
        self.start = start_url
        self.allowed = allowed_hosts
        self.count = 0
        self.findings = []
        self.warnings = []
        self._limit_reported = False

    def get(self, url):
        if not host_allowed(url, self.allowed):
            return None
        if self.count >= MAX_REQUESTS:
            if not self._limit_reported:
                self.warnings.append("The request limit was reached, so some checks were skipped.")
                self._limit_reported = True
            return None
        self.count += 1
        time.sleep(DELAY)
        try:
            return requests.get(url, timeout=TIMEOUT, allow_redirects=False, headers={"User-Agent": USER_AGENT})
        except requests.RequestException:
            return None

    def check_sensitive_paths(self):
        parts = urlparse(self.start)
        origin = f"{parts.scheme}://{parts.netloc}"
        nonsense = "".join(random.choices(string.ascii_lowercase, k=10))
        baseline = self.get(f"{origin}/zyron-{nonsense}.txt")
        if baseline is None:
            return
        if baseline.status_code == 200:
            self.warnings.append("This site answers 200 even for pages that do not exist, so the exposed-file check was skipped.")
            return
        for path, title, severity, description, looks_right in SENSITIVE_PATHS:
            response = self.get(origin + path)
            if response is not None and response.status_code == 200 and looks_right(_text(response)[:5000]):
                self.findings.append(make_finding("web-checker", title, severity, origin + path, description))

    def check_trace(self):
        if self.count >= MAX_REQUESTS:
            return
        self.count += 1
        try:
            response = requests.request("TRACE", self.start, timeout=TIMEOUT, allow_redirects=False,
                                        headers={"User-Agent": USER_AGENT})
        except requests.RequestException:
            return
        if response.status_code == 200 and (response.text or "").upper().startswith("TRACE "):
            self.findings.append(make_finding(
                "web-checker", "HTTP TRACE method is enabled", "low", self.start,
                "The server repeats back whole requests to the TRACE method, which can help attackers steal header data."))

    def pages_with_parameters(self, response):
        base = response.url
        netloc = urlparse(base).netloc
        candidates = [base]
        if _is_html(response):
            for href in re.findall(r'href=["\']([^"\'#]+)', _text(response), re.I):
                full = urljoin(base, href)
                parts = urlparse(full)
                if parts.scheme in ("http", "https") and parts.netloc == netloc:
                    candidates.append(full)
        pages, seen = [], set()
        for url in candidates:
            parts = urlparse(url)
            names = tuple(sorted(k for k, _ in parse_qsl(parts.query, keep_blank_values=True)))
            if names and (parts.path, names) not in seen:
                seen.add((parts.path, names))
                pages.append(url)
        return pages[:MAX_PAGES]

    def check_parameters(self, response):
        pages = self.pages_with_parameters(response)
        if not pages:
            self.warnings.append("No page with parameters (like ?q=) was found, so the input checks were skipped. "
                                 "Add the exact page address as a target, for example http://localhost:5000/search?q=test")
            return
        origin = f"{urlparse(self.start).scheme}://{urlparse(self.start).netloc}"
        debug_reported = False
        for url in pages:
            baseline = self.get(url)
            if baseline is None:
                continue
            base_text = _text(baseline)
            location = urlunparse(urlparse(url)._replace(query="", fragment=""))
            for name, value in parse_qsl(urlparse(url).query, keep_blank_values=True):
                # Test 1: send harmless marker text and see if it comes back unchanged inside the page.
                marker = "zyron" + "".join(random.choices(string.ascii_lowercase, k=6))
                payload = f'{marker}<b>"x'
                reply = self.get(with_param(url, name, payload))
                if reply is not None and _is_html(reply) and payload in _text(reply):
                    self.findings.append(make_finding(
                        "web-checker", f"Possible reflected XSS in parameter '{name}'", "high", location,
                        f"The text sent in '{name}' comes back in the page without being made safe, so an attacker "
                        "could place a script there (cross-site scripting)."))

                # Test 2: add one quote character and look for a database error or a crash.
                reply = self.get(with_param(url, name, value + "'"))
                if reply is None:
                    continue
                text = _text(reply)
                if SQL_ERRORS.search(text) and not SQL_ERRORS.search(base_text):
                    self.findings.append(make_finding(
                        "web-checker", f"Possible SQL injection in parameter '{name}'", "high", location,
                        f"One quote character in '{name}' made the server show a database error, so the input "
                        "probably goes straight into an SQL query (SQL injection)."))
                elif reply.status_code >= 500 and baseline.status_code < 500:
                    self.findings.append(make_finding(
                        "web-checker", f"Server error when parameter '{name}' receives a quote", "medium", location,
                        f"One quote character in '{name}' made the server fail with status {reply.status_code}. "
                        "Unexpected input is not handled safely and may be an injection point."))
                if (not debug_reported and any(m in text for m in DEBUG_MARKERS)
                        and not any(m in base_text for m in DEBUG_MARKERS)):
                    debug_reported = True
                    self.findings.append(make_finding(
                        "web-checker", "Detailed error pages are shown (debug mode)", "high", origin,
                        "An error page showed code, file paths or a debugger. Debug mode must be off on a real site."))


def check_url(url, allowed_hosts):
    """Scan one allowed address. Returns (findings, warnings). Raises requests exceptions when unreachable."""
    response, warnings = fetch(url, allowed_hosts)
    if response.status_code >= 400:
        warnings.append(f"The server answered with status {response.status_code}, so this is the result for that page.")
    findings = analyse(response)

    probe = _Probe(response.url, allowed_hosts)
    probe.check_sensitive_paths()
    probe.check_trace()
    probe.check_parameters(response)
    return findings + probe.findings, warnings + probe.warnings
