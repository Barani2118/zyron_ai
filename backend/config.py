"""All settings come from environment variables (the .env file). Nothing secret is stored in code."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _flag(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _list(name, default):
    return [item.strip().lower() for item in os.environ.get(name, default).split(",") if item.strip()]


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


class Config:
    ROOT_DIR = str(ROOT)
    FRONTEND_DIR = str(ROOT / "frontend")
    STORAGE_DIR = os.environ.get("STORAGE_DIR") or str(ROOT / "storage")
    DATABASE = os.environ.get("DATABASE_PATH") or str(Path(STORAGE_DIR) / "zyron.db")

    # If SECRET_KEY is missing a random one is made, so everybody is logged out on every restart.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest").strip()
    MAX_EXPLAIN_ALL = _int("MAX_EXPLAIN_ALL", 8)          # protects the Gemini free-tier limit

    # Website scanning is allowed ONLY for these hosts. Add a host only if you own it or have written permission.
    ALLOWED_HOSTS = _list("ALLOWED_HOSTS", "localhost,127.0.0.1")
    ALLOW_LOCAL_FOLDERS = _flag("ALLOW_LOCAL_FOLDERS", True)   # scan a folder on this computer (turn OFF when deployed)
    ALLOW_TEST_RUN = _flag("ALLOW_TEST_RUN", False)            # run a folder's own tests (runs its code: keep OFF unless you trust it)
    ENABLE_ZAP = _flag("ENABLE_ZAP", False)                    # optional OWASP ZAP baseline scan through Docker
    REGISTRATION_OPEN = _flag("REGISTRATION_OPEN", True)
    SEMGREP_CONFIGS = _list("SEMGREP_CONFIGS", "")             # extra Semgrep rule packs, for example p/owasp-top-ten

    MAX_UPLOAD_MB = _int("MAX_UPLOAD_MB", 20)
    MAX_CONTENT_LENGTH = (_int("MAX_UPLOAD_MB", 20) + 1) * 1024 * 1024
    MAX_REPO_MB = _int("MAX_REPO_MB", 200)
    SCAN_WORKERS = _int("SCAN_WORKERS", 2)
    SYNC_JOBS = False                                           # tests set this to True

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _flag("COOKIES_SECURE", False)

    SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()          # prepared, not connected by default
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "").strip()
