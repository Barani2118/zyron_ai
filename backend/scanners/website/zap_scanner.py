"""OWASP ZAP baseline scan (optional). Runs ZAP inside Docker, so it needs Docker Desktop and ENABLE_ZAP=true."""
import shutil
from pathlib import Path
from urllib.parse import urlparse, urlunparse

from ...engines.normalizer import make_finding
from ...utils.text import short
from ..source_code.common import ScanResult, failed, read_json, run_command, unavailable

NAME = "zap"
RISK = {"3": "high", "2": "medium", "1": "low", "0": "info"}


def parse(data):
    findings = []
    for site in (data or {}).get("site", []):
        for alert in site.get("alerts", []):
            instances = alert.get("instances") or [{}]
            findings.append(make_finding(
                "zap", f'ZAP: {alert.get("name") or alert.get("alert")}', RISK.get(str(alert.get("riskcode")), "info"),
                instances[0].get("uri") or site.get("@name", "?"),
                f'{alert.get("desc", "")} {alert.get("solution", "")}'.replace("<p>", "").replace("</p>", " ")))
    return findings


def docker_url(url):
    """Inside Docker, 'localhost' means the container itself, so point it at the host computer."""
    parts = urlparse(url)
    if (parts.hostname or "").lower() in ("localhost", "127.0.0.1"):
        netloc = "host.docker.internal" + (f":{parts.port}" if parts.port else "")
        return urlunparse(parts._replace(netloc=netloc))
    return url


def run(url, out_dir):
    if shutil.which("docker") is None:
        return unavailable(NAME, "Install Docker Desktop to use the optional ZAP scan.")
    out_dir = Path(out_dir).resolve()
    proc = run_command(["docker", "run", "--rm", "-v", f"{out_dir}:/zap/wrk:rw", "ghcr.io/zaproxy/zaproxy:stable",
                        "zap-baseline.py", "-t", docker_url(url), "-J", "zap.json", "-I"], timeout=900)
    if proc is None:
        return failed(NAME, "it timed out")
    data = read_json(out_dir / "zap.json")
    if data is None:
        return failed(NAME, short(proc.stderr) or "no output file")
    return ScanResult(NAME, parse(data))
