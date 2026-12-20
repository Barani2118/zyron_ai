"""Gitleaks: finds passwords, tokens and keys that were written into files. Secret values are NEVER stored."""
import shutil
from pathlib import Path

from ...engines.normalizer import make_finding, relative_path
from ...utils.text import short
from .common import ScanResult, failed, read_json, run_command, unavailable

NAME = "gitleaks"


def parse(data, base=None):
    findings = []
    for r in data or []:
        findings.append(make_finding(
            NAME, f'Secret found: {r.get("Description") or r.get("RuleID", "secret")}', "high",
            f'{relative_path(r.get("File", "?"), base)}:{r.get("StartLine", 0)}',
            "A password, token or key is written inside this file. The value is hidden here on purpose."))
    return findings


def run(workspace, out_dir):
    if shutil.which("gitleaks") is None:
        return unavailable(NAME, "Download the gitleaks program from its GitHub releases page.")
    out = Path(out_dir) / "gitleaks.json"
    base = ["--redact", "-f", "json", "-r", str(out), "--exit-code", "0"]
    proc = run_command(["gitleaks", "dir", str(workspace), *base], timeout=300)
    if not out.exists():                     # older versions use another command name
        proc = run_command(["gitleaks", "detect", "--source", str(workspace), "--no-git", *base], timeout=300)
    if proc is None:
        return failed(NAME, "it timed out")
    if not out.exists():
        return failed(NAME, short(proc.stderr) or "no output file")
    return ScanResult(NAME, parse(read_json(out) or [], workspace))
