"""Clones a PUBLIC GitHub repository (no login, no token). The address is validated before it gets here."""
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path


def _force_remove(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)        # Windows keeps .git files read-only
    func(path)


def remove_tree(path):
    if not Path(path).exists():
        return
    option = {"onexc": _force_remove} if sys.version_info >= (3, 12) else {"onerror": _force_remove}
    shutil.rmtree(path, **option)


def dir_size_mb(folder):
    return sum(p.stat().st_size for p in Path(folder).rglob("*") if p.is_file()) / (1024 * 1024)


def clone_public_repo(clean_url, dest, max_mb=200, timeout=240):
    """Return (ok, message). Only the latest snapshot is downloaded (--depth 1)."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "echo"}
    try:
        proc = subprocess.run(
            ["git", "clone", "--depth", "1", "--single-branch", "--no-tags", "--", clean_url, str(dest)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env,
            stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return False, "Git is not installed on this computer."
    except subprocess.TimeoutExpired:
        remove_tree(dest)
        return False, "The download took too long (weak internet?). Try again."
    if proc.returncode != 0:
        remove_tree(dest)
        return False, "Could not download the repository. Is it public and is the address correct?"
    remove_tree(Path(dest) / ".git")
    if dir_size_mb(dest) > max_mb:
        remove_tree(dest)
        return False, f"The repository is bigger than {max_mb} MB."
    return True, "Repository downloaded."
