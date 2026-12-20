"""Checks what the user asks us to scan, before anything is stored or started."""
from pathlib import Path

from ..security.repo_url import parse_github_url
from ..security.url_scope import validate_url

KINDS = ("website", "repo", "folder")


def validate_new_scan(payload, config):
    """Return ({kind, target, label}, error)."""
    kind = (payload.get("kind") or "").strip()
    raw = (payload.get("target") or "").strip()
    if kind not in KINDS:
        return None, "Choose website, repo or folder."

    if kind == "website":
        url, error = validate_url(raw, config["ALLOWED_HOSTS"])
        return ({"kind": kind, "target": url, "label": url}, None) if not error else (None, error)

    if kind == "repo":
        url, label, error = parse_github_url(raw)
        return ({"kind": kind, "target": url, "label": label}, None) if not error else (None, error)

    if not config["ALLOW_LOCAL_FOLDERS"]:
        return None, "Scanning a folder on this computer is switched off on this server."
    if not raw:
        return None, "Enter the folder path of the project."
    try:
        path = Path(raw).expanduser().resolve()
    except (OSError, RuntimeError):
        return None, "That path is not valid."
    if not path.is_dir():
        return None, "That folder does not exist."
    return {"kind": kind, "target": str(path), "label": path.name or str(path)}, None
