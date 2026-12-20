"""Shows which scanners are installed and whether the settings are ready.   python scripts/check_tools.py"""
import importlib.util
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.config import Config  # noqa: E402


def line(name, ok, note=""):
    print(f"  [{'OK' if ok else '--'}] {name:<18} {note}")


print(f"Python {sys.version.split()[0]}")
line("Website checker", True, "built in")
line("Bandit", importlib.util.find_spec("bandit") is not None, "pip install bandit")
line("Semgrep", shutil.which("semgrep"), "optional")
line("Gitleaks", shutil.which("gitleaks"), "optional")
line("Trivy", shutil.which("trivy"), "optional")
line("Git", shutil.which("git"), "needed for GitHub repositories")
line("Docker", shutil.which("docker"), "optional, only for the ZAP scan")
line("Gemini key", bool(Config.GEMINI_API_KEY), "set GEMINI_API_KEY in .env (offline library is used otherwise)")
line("google-genai", importlib.util.find_spec("google.genai") is not None if importlib.util.find_spec("google") else False, "pip install google-genai")
line("SECRET_KEY", bool(os.environ.get("SECRET_KEY")), "set it in .env")
print(f"  Allowed websites: {', '.join(Config.ALLOWED_HOSTS)}")
