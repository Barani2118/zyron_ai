"""Runs ONE scan from start to finish. Called in a background thread by the job runner."""
import logging
import zipfile
from pathlib import Path

import requests

from ..engines import normalizer, retest_engine
from ..integrations.github import client as github
from ..models import database, notifications, scans
from ..models import findings as findings_model
from ..scanners.source_code import bandit_scanner, gitleaks_scanner, semgrep_scanner, trivy_scanner
from ..scanners.website import web_checker, zap_scanner
from ..security.safe_zip import UnsafeZip, safe_extract
from ..utils.snippets import read_snippet, wants_snippet
from ..utils.time_utils import now

log = logging.getLogger("zyron.scan")
SOURCE_SCANNERS = (bandit_scanner, semgrep_scanner, gitleaks_scanner, trivy_scanner)


class ScanProblem(Exception):
    """An expected problem. The message is safe to show to the user."""


def upload_path(cfg, scan_id):
    return Path(cfg["STORAGE_DIR"]) / "temp" / f"upload_{scan_id}.zip"


def workspace_path(cfg, scan_id):
    return Path(cfg["STORAGE_DIR"]) / "scan-workspaces" / f"scan_{scan_id}"


def report_dir(cfg, scan_id):
    return Path(cfg["STORAGE_DIR"]) / "reports" / f"scan_{scan_id}"


def _step(conn, scan_id, progress, stage):
    scans.update(conn, scan_id, progress=progress, stage=stage)
    scans.add_event(conn, scan_id, stage)


def _prepare_workspace(cfg, conn, scan):
    """Return (folder, created_by_us)."""
    kind, scan_id = scan["kind"], scan["id"]
    if kind == "folder":
        folder = Path(scan["target"])
        if not folder.is_dir():
            raise ScanProblem("The folder does not exist any more.")
        return folder, False

    dest = workspace_path(cfg, scan_id)
    if dest.exists():
        github.remove_tree(dest)
    if kind == "upload":
        _step(conn, scan_id, 10, "Unpacking the uploaded ZIP safely")
        archive = upload_path(cfg, scan_id)
        if not archive.exists():
            raise ScanProblem("The uploaded file is missing. Upload it again.")
        try:
            safe_extract(archive, dest)
        except UnsafeZip as exc:
            raise ScanProblem(str(exc))
        except zipfile.BadZipFile:
            raise ScanProblem("That file is not a valid ZIP.")
        return dest, True

    _step(conn, scan_id, 10, "Downloading the GitHub repository")
    ok, message = github.clone_public_repo(scan["target"], dest, cfg["MAX_REPO_MB"])
    if not ok:
        raise ScanProblem(message)
    return dest, True


def _scan_website(cfg, conn, scan, out_dir):
    scan_id = scan["id"]
    _step(conn, scan_id, 20, "Contacting the website")
    try:
        _step(conn, scan_id, 35, "Checking headers, cookies, exposed files and inputs")
        findings, notes = web_checker.check_url(scan["target"], cfg["ALLOWED_HOSTS"])
    except requests.RequestException as exc:
        raise ScanProblem(f"Could not reach the website ({type(exc).__name__}). Is your app running?")
    complete = True
    if cfg["ENABLE_ZAP"]:
        _step(conn, scan_id, 65, "Running the OWASP ZAP baseline scan (this can take a few minutes)")
        zap = zap_scanner.run(scan["target"], out_dir)
        if zap.warning:
            notes.append(zap.warning)
        findings = findings + zap.findings
        complete = not (zap.available and not zap.ran)
    return findings, notes, complete


def _scan_source(cfg, conn, scan, workspace, out_dir):
    scan_id = scan["id"]
    findings, notes, results = [], [], []
    for index, module in enumerate(SOURCE_SCANNERS):
        _step(conn, scan_id, 25 + index * 15, f"Running {module.NAME}")
        if module is semgrep_scanner:
            result = module.run(workspace, out_dir, cfg["SEMGREP_CONFIGS"])
        else:
            result = module.run(workspace, out_dir)
        results.append(result)
        if result.warning:
            notes.append(result.warning)
        findings += result.findings
        scans.add_event(conn, scan_id, f"{module.NAME}: {len(result.findings)} finding(s)" if result.ran
                        else f"{module.NAME}: skipped")
    if not any(r.ran for r in results):
        raise ScanProblem("No scanner could run. Install Bandit with: pip install bandit")
    complete = all(r.ran for r in results if r.available)
    return findings, notes, complete


def run_scan_job(cfg, scan_id):
    conn = database.connect(cfg["DATABASE"])
    workspace, created = None, False
    try:
        scan = scans.get(conn, scan_id)
        scans.update(conn, scan_id, status="running", stage="Starting", progress=5)
        scans.add_event(conn, scan_id, "Scan started")
        out_dir = report_dir(cfg, scan_id)
        out_dir.mkdir(parents=True, exist_ok=True)

        if scan["kind"] == "website":
            findings, notes, complete = _scan_website(cfg, conn, scan, out_dir)
        else:
            workspace, created = _prepare_workspace(cfg, conn, scan)
            findings, notes, complete = _scan_source(cfg, conn, scan, workspace, out_dir)

        _step(conn, scan_id, 90, "Saving the results")
        merged = normalizer.merge(findings)
        if workspace:
            for f in merged:
                f["code_snippet"] = read_snippet(workspace, f["location"]) if wants_snippet(f) else ""
        findings_model.insert_many(conn, scan_id, merged)

        if scan["parent_scan_id"]:
            if complete:
                retest_engine.update_retests(conn, scan_id, scan["parent_scan_id"])
                scans.add_event(conn, scan_id, f"Re-test finished against scan #{scan['parent_scan_id']}")
            else:
                notes.append("Re-test skipped: a scanner did not run, so the before/after comparison would not be reliable.")

        scans.update(conn, scan_id, status="done", stage="Finished", progress=100, total=len(merged),
                     note="\n".join(notes), finished_at=now())
        scans.add_event(conn, scan_id, f"Finished with {len(merged)} finding(s)")
        notifications.add(conn, scan["user_id"], scan_id, f"Scan #{scan_id} finished with {len(merged)} finding(s).")
    except ScanProblem as problem:
        _fail(conn, scan_id, str(problem))
    except Exception:
        log.exception("Scan %s crashed", scan_id)
        _fail(conn, scan_id, "The scan stopped because of an unexpected error. The details are in the server log.")
    finally:
        if created and workspace:
            github.remove_tree(workspace)
        upload_path(cfg, scan_id).unlink(missing_ok=True)
        conn.close()


def _fail(conn, scan_id, message):
    scan = scans.get(conn, scan_id)
    scans.update(conn, scan_id, status="failed", stage="Failed", note=message, finished_at=now())
    scans.add_event(conn, scan_id, f"Failed: {message}")
    notifications.add(conn, scan["user_id"], scan_id, f"Scan #{scan_id} failed: {message}", "error")
