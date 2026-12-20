import tempfile
import unittest
import zipfile
from pathlib import Path

from backend.security.repo_url import parse_github_url
from backend.security.safe_zip import UnsafeZip, safe_extract
from backend.security.url_scope import host_allowed, validate_url

ALLOWED = ["localhost", "127.0.0.1"]


class UrlScopeTests(unittest.TestCase):
    def test_localhost_with_port_is_allowed_and_scheme_added(self):
        self.assertEqual(validate_url("localhost:5000", ALLOWED), ("http://localhost:5000", None))

    def test_blocked_inputs(self):
        for bad in ("https://example.com", "ftp://localhost", "http://user:pw@localhost", "", "http://localhost:notaport",
                    "http://169.254.169.254/latest/meta-data", "http://localhost@evil.example/", "file:///etc/passwd"):
            url, error = validate_url(bad, ALLOWED)
            self.assertIsNone(url, bad)
            self.assertTrue(error, bad)

    def test_host_allowed(self):
        self.assertTrue(host_allowed("http://LOCALHOST:5000/x", ALLOWED))
        self.assertFalse(host_allowed("http://evil.example/", ALLOWED))


class RepoUrlTests(unittest.TestCase):
    def test_valid_addresses(self):
        for value in ("https://github.com/octocat/Hello-World", "https://github.com/octocat/Hello-World.git",
                      "github.com/octocat/Hello-World/", "https://github.com/a_b/c.d-e"):
            url, label, error = parse_github_url(value)
            self.assertIsNone(error, value)
            self.assertTrue(url.startswith("https://github.com/"))
        self.assertEqual(parse_github_url("https://github.com/octocat/Hello-World.git")[1], "octocat/Hello-World")

    def test_dangerous_addresses_are_rejected(self):
        for bad in ("--upload-pack=touch /tmp/x", "https://gitlab.com/a/b", "http://github.com/a/b", "git@github.com:a/b.git",
                    "ext::sh -c touch% /tmp/x", "https://github.com/a/b/../../c", "https://github.com/-evil/repo",
                    "https://github.com/a/b?x=1", "https://github.com.evil.com/a/b", "file:///etc/passwd", "", "https://github.com/a"):
            self.assertIsNotNone(parse_github_url(bad)[2], bad)


class SafeZipTests(unittest.TestCase):
    def make(self, tmp, members):
        path = Path(tmp) / "x.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in members:
                archive.writestr(name, content)
        return path

    def test_normal_zip_is_extracted(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = self.make(tmp, [("app/main.py", "print(1)"), ("README.md", "hi")])
            dest = safe_extract(archive, Path(tmp) / "out")
            self.assertTrue((dest / "app" / "main.py").is_file())

    def test_zip_slip_and_absolute_paths_are_blocked(self):
        for name in ("../evil.py", "a/../../evil.py", "/etc/evil.py", "C:/evil.py"):
            with tempfile.TemporaryDirectory() as tmp:
                archive = self.make(tmp, [(name, "x")])
                with self.assertRaises(UnsafeZip, msg=name):
                    safe_extract(archive, Path(tmp) / "out")
                self.assertFalse((Path(tmp) / "evil.py").exists())

    def test_symlink_and_zip_bomb_are_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "link.zip"
            with zipfile.ZipFile(path, "w") as archive:
                info = zipfile.ZipInfo("link")
                info.external_attr = (0o120777 << 16)
                archive.writestr(info, "/etc/passwd")
            with self.assertRaises(UnsafeZip):
                safe_extract(path, Path(tmp) / "out1")
            bomb = self.make(tmp, [("big.txt", "0" * 3_000_000)])
            with self.assertRaises(UnsafeZip):
                safe_extract(bomb, Path(tmp) / "out2", max_total_mb=1)
            many = self.make(tmp, [(f"f{i}.txt", "x") for i in range(30)])
            with self.assertRaises(UnsafeZip):
                safe_extract(many, Path(tmp) / "out3", max_files=10)


if __name__ == "__main__":
    unittest.main()
