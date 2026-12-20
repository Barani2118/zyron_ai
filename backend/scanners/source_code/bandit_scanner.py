"""Bandit: finds risky patterns in Python code (SQL built from text, shell commands, hardcoded passwords...)."""
import importlib.util
import json
import sys
from pathlib import Path

from ...engines.normalizer import make_finding, relative_path
from ...utils.text import short
from .common import ScanResult, failed, find_files, read_json, run_command, unavailable

NAME = "bandit"
MAX_FILES, CHUNK = 500, 60     # limits keep the Windows command line short and the scan fast


def parse(data, base=None):
    findings = []
    for r in (data or {}).get("results", []):
        findings.append(make_finding(
            NAME,
            f'{r.get("test_id", "B000")}: {r.get("test_name", "").replace("_", " ")}',
            r.get("issue_severity", "low"),
            f'{relative_path(r.get("filename", "?"), base)}:{r.get("line_number", 0)}',
            r.get("issue_text", "")))
    return findings


def run(workspace, out_dir):
    if importlib.util.find_spec("bandit") is None:
        return unavailable(NAME, "Install it with: pip install bandit")
    files = find_files(workspace, (".py",))
    if not files:
        return ScanResult(NAME, [], "Bandit: no Python files were found.")
    warning = ""
    if len(files) > MAX_FILES:
        files, warning = files[:MAX_FILES], f"Bandit scanned only the first {MAX_FILES} Python files."

    out_dir = Path(out_dir)
    merged = {"results": []}
    for start in range(0, len(files), CHUNK):
        part = out_dir / f"bandit.part{start}.json"
        proc = run_command([sys.executable, "-m", "bandit", "-q", "-f", "json", "-o", str(part),
                            *files[start:start + CHUNK]], timeout=300)
        if proc is None:
            return failed(NAME, "it timed out")
        data = read_json(part)
        if data is None:
            return failed(NAME, short(proc.stderr) or "no output file")
        part.unlink(missing_ok=True)
        merged["results"].extend(data.get("results", []))
    (out_dir / "bandit.json").write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return ScanResult(NAME, parse(merged, workspace), warning)
