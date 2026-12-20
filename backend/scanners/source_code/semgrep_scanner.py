"""Semgrep: pattern rules for many languages. Uses our own offline rules (scanner-config/semgrep) by default."""
import shutil
from pathlib import Path

from ...engines.normalizer import make_finding, relative_path
from ...utils.text import short
from .common import ScanResult, failed, read_json, run_command, unavailable

NAME = "semgrep"
SEVERITY = {"ERROR": "high", "WARNING": "medium", "INFO": "low"}
RULES = Path(__file__).resolve().parents[3] / "scanner-config" / "semgrep" / "zyron-rules.yml"


def parse(data, base=None):
    findings = []
    for r in (data or {}).get("results", []):
        extra = r.get("extra", {})
        findings.append(make_finding(
            NAME, "semgrep: " + r.get("check_id", "rule").split(".")[-1],
            SEVERITY.get(extra.get("severity"), "low"),
            f'{relative_path(r.get("path", "?"), base)}:{r.get("start", {}).get("line", 0)}',
            extra.get("message", "")))
    return findings


def run(workspace, out_dir, extra_configs=()):
    if shutil.which("semgrep") is None:
        return unavailable(NAME, "See the setup guide (it may need WSL or Docker on Windows).")
    out = Path(out_dir) / "semgrep.json"
    configs = [str(RULES)] if RULES.exists() else []
    configs += list(extra_configs)
    if not configs:
        configs = ["p/owasp-top-ten"]
    cmd = ["semgrep", "scan", "--json", "--quiet", "--metrics=off", "--disable-version-check", "-o", str(out)]
    for config in configs:
        cmd += ["--config", config]
    proc = run_command(cmd + [str(workspace)], timeout=600)
    if proc is None:
        return failed(NAME, "it timed out")
    data = read_json(out)
    if data is None:
        return failed(NAME, short(proc.stderr) or "no output file")
    return ScanResult(NAME, parse(data, workspace))
