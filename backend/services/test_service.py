"""Optional test run of a local folder's own tests (runs that project's code, so it is OFF by default)."""
from pathlib import Path

from ..engines import test_engine
from ..models import test_runs


def availability(cfg, scan):
    """Return (allowed, reason)."""
    if scan["kind"] != "folder":
        return False, "Test runs are only offered for folders on this computer. Repositories and uploads are never executed."
    if not cfg["ALLOW_TEST_RUN"]:
        return False, "Test runs are switched off. Set ALLOW_TEST_RUN=true in .env only for projects you trust, because it runs their code."
    return True, ""


def run(conn, cfg, scan, command=None):
    allowed, reason = availability(cfg, scan)
    if not allowed:
        return None, reason
    result = test_engine.run_tests(Path(scan["target"]), command=command)
    test_runs.add(conn, scan["id"], result["status"], result["output"])
    return test_runs.latest(conn, scan["id"]), None
