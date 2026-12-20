"""Trivy: checks libraries for known vulnerabilities and files for secrets and configuration mistakes."""
import shutil
from pathlib import Path

from ...engines.normalizer import make_finding
from ...utils.text import short
from .common import ScanResult, failed, read_json, run_command, unavailable

NAME = "trivy"
SEVERITY = {"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium", "LOW": "low", "UNKNOWN": "info"}


def parse(data):
    findings = []
    for result in (data or {}).get("Results") or []:
        target = result.get("Target", "?")
        for v in result.get("Vulnerabilities") or []:
            fixed = v.get("FixedVersion") or "none listed"
            findings.append(make_finding(
                NAME, f'{v.get("PkgName")} {v.get("InstalledVersion")}: {v.get("VulnerabilityID")}',
                SEVERITY.get(v.get("Severity"), "info"), target,
                f'{v.get("Title") or "Known vulnerability."} Fix versions: {fixed}'))
        for m in result.get("Misconfigurations") or []:
            line = (m.get("CauseMetadata") or {}).get("StartLine") or 0
            findings.append(make_finding(
                NAME, f'Misconfiguration: {m.get("Title") or m.get("ID")}', SEVERITY.get(m.get("Severity"), "info"),
                f"{target}:{line}" if line else target, f'{m.get("Message", "")} {m.get("Resolution", "")}'))
        for s in result.get("Secrets") or []:
            findings.append(make_finding(
                NAME, f'Secret found: {s.get("Title") or s.get("RuleID")}', "high",
                f'{target}:{s.get("StartLine", 0)}', "A secret is written inside this file. The value is hidden here on purpose."))
    return findings


def run(workspace, out_dir):
    if shutil.which("trivy") is None:
        return unavailable(NAME, "Download it from the Trivy releases page (needs internet once to get its database).")
    out = Path(out_dir) / "trivy.json"
    proc = run_command(["trivy", "fs", "--quiet", "--format", "json", "--scanners", "vuln,secret,misconfig",
                        "--skip-dirs", "node_modules,.git", "-o", str(out), str(workspace)], timeout=600)
    if proc is None:
        return failed(NAME, "it timed out")
    data = read_json(out)
    if data is None:
        return failed(NAME, short(proc.stderr) or "no output file")
    return ScanResult(NAME, parse(data))
