"""Helpers shared by all source-code scanners."""
import json
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

SKIP_DIRS = {"venv", ".venv", "env", "node_modules", "site-packages", "__pycache__", ".git", "storage", ".idea", ".vscode"}


@dataclass
class ScanResult:
    name: str
    findings: list = field(default_factory=list)
    warning: str = ""
    available: bool = True    # the tool exists on this computer
    ran: bool = True          # it ran and produced a result


def unavailable(name, how_to_install):
    return ScanResult(name, [], f"{name} is not installed, so it was skipped. {how_to_install}", available=False, ran=False)


def failed(name, why):
    return ScanResult(name, [], f"{name} did not produce a result: {why}", available=True, ran=False)


def run_command(cmd, timeout, cwd=None):
    """Scanners exit with a non-zero code when they FIND problems, so the exit code is not an error."""
    try:
        return subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace",
                              timeout=timeout, cwd=cwd, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None
    except OSError:
        return None


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def find_files(folder, suffixes):
    files = []
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.endswith(".egg-info")]
        files.extend(os.path.join(root, n) for n in names if n.endswith(suffixes))
    return sorted(files)
