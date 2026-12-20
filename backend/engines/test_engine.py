"""Runs a project's OWN tests in a throw-away copy. This executes the project's code, so it is OFF by default."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IGNORE = shutil.ignore_patterns("venv", ".venv", "env", ".git", "node_modules", "__pycache__", "storage")
MAX_COPY_MB = 100
DEFAULT_COMMAND = [sys.executable, "-m", "pytest", "-q", "-x", "--maxfail=1"]


def _size_mb(folder):
    return sum(p.stat().st_size for p in Path(folder).rglob("*") if p.is_file()) / (1024 * 1024)


def run_tests(folder, command=None, timeout=120):
    """Return {"status": passed|failed|error, "output": text}."""
    folder = Path(folder)
    if not folder.is_dir():
        return {"status": "error", "output": "The folder does not exist any more."}
    with tempfile.TemporaryDirectory(prefix="zyron-test-") as tmp:
        copy = Path(tmp) / "project"
        try:
            shutil.copytree(folder, copy, ignore=IGNORE)
            if _size_mb(copy) > MAX_COPY_MB:
                return {"status": "error", "output": f"The project is bigger than {MAX_COPY_MB} MB."}
            proc = subprocess.run(command or DEFAULT_COMMAND, cwd=copy, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=timeout, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return {"status": "error", "output": f"The tests took longer than {timeout} seconds."}
        except (OSError, shutil.Error) as exc:
            return {"status": "error", "output": f"Could not run the tests: {exc}"}
    output = (proc.stdout + proc.stderr).strip()[-4000:]
    return {"status": "passed" if proc.returncode == 0 else "failed", "output": output}
