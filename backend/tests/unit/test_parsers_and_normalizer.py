import json
import unittest
from pathlib import Path

from backend.engines import normalizer
from backend.scanners.source_code import bandit_scanner, gitleaks_scanner, semgrep_scanner, trivy_scanner
from backend.scanners.website import zap_scanner

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class ParserTests(unittest.TestCase):
    def test_bandit(self):
        found = bandit_scanner.parse(load("bandit.json"), base="/work")
        self.assertEqual([f["title"] for f in found], ["B608: hardcoded sql expressions", "B201: flask debug true"])
        self.assertEqual(found[0]["location"], "app.py:40")
        self.assertEqual(found[1]["severity"], "high")

    def test_semgrep(self):
        found = semgrep_scanner.parse(load("semgrep.json"), base="/work")
        self.assertEqual(found[0]["title"], "semgrep: zyron-sql-string-concat")
        self.assertEqual((found[0]["severity"], found[1]["severity"]), ("high", "medium"))
        self.assertEqual(found[1]["location"], "util.py:5")

    def test_gitleaks_never_keeps_secret_values(self):
        found = gitleaks_scanner.parse(load("gitleaks.json"), base="/work")
        self.assertEqual(found[0]["location"], "config.py:3")
        self.assertNotIn("REDACTED", json.dumps(found))
        self.assertEqual(gitleaks_scanner.parse(None), [])          # gitleaks writes null when nothing is found

    def test_trivy(self):
        found = {f["title"]: f for f in trivy_scanner.parse(load("trivy.json"))}
        vuln = found["requests 2.19.1: CVE-2018-18074"]
        self.assertEqual(vuln["severity"], "high")
        self.assertIn("2.20.0", vuln["description"])
        self.assertEqual(found["Misconfiguration: Image user should not be root"]["location"], "Dockerfile:7")
        self.assertTrue(any(t.startswith("Secret found") for t in found))

    def test_zap(self):
        found = zap_scanner.parse(load("zap.json"))
        self.assertEqual(found[0]["title"], "ZAP: Anti-clickjacking Header")
        self.assertEqual(found[0]["severity"], "medium")
        self.assertNotIn("<p>", found[0]["description"])
        self.assertEqual(found[1]["location"], "http://localhost:5000")
        self.assertEqual(zap_scanner.docker_url("http://localhost:5000/x"), "http://host.docker.internal:5000/x")


class NormalizerTests(unittest.TestCase):
    def test_merge_sorts_dedupes_and_fingerprints(self):
        a = normalizer.make_finding("bandit", "B1: x", "low", "a.py:1")
        b = normalizer.make_finding("bandit", "B2: y", "high", "b.py:2")
        merged = normalizer.merge([a, a, b])
        self.assertEqual([f["severity"] for f in merged], ["high", "low"])
        self.assertTrue(all(f["fingerprint"] for f in merged))

    def test_fingerprint_ignores_line_numbers_but_not_urls(self):
        x = normalizer.make_finding("bandit", "B1: x", "low", "app.py:10")
        y = normalizer.make_finding("bandit", "B1: x", "low", "app.py:99")
        self.assertEqual(normalizer.fingerprint(x), normalizer.fingerprint(y))
        u = normalizer.make_finding("web-checker", "t", "low", "http://localhost:5000")
        self.assertTrue(normalizer.fingerprint(u).endswith("http://localhost:5000"))

    def test_unknown_severity_becomes_info(self):
        self.assertEqual(normalizer.make_finding("x", "t", "weird", "l")["severity"], "info")


if __name__ == "__main__":
    unittest.main()
