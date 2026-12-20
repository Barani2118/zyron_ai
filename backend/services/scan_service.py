"""Creating scans, re-scanning, and reading scan details."""
from ..engines import retest_engine
from ..extensions import job_runner
from ..models import scans
from . import job_service


def start_scan(cfg, conn, user_id, kind, target, label, parent_id=None, upload=None):
    scan_id = scans.create(conn, user_id, kind, target, label, parent_id)
    if kind == "upload":
        path = job_service.upload_path(cfg, scan_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(upload)
    scans.add_event(conn, scan_id, "Scan queued")
    job_runner.submit(job_service.run_scan_job, dict(cfg), scan_id)
    return scan_id


def rescan(cfg, conn, user_id, scan, upload=None):
    """Return (new_scan_id, error). Upload scans need the fixed project as a new ZIP."""
    if scan["status"] != "done":
        return None, "Wait until this scan has finished."
    if scan["kind"] == "upload" and not upload:
        return None, "Upload the fixed project as a new ZIP file to re-scan it."
    new_id = start_scan(cfg, conn, user_id, scan["kind"], scan["target"], scan["label"], scan["id"], upload)
    return new_id, None


def details(conn, scan):
    data = scans.as_dicts(conn, [scan])[0]
    data["events"] = scans.events(conn, scan["id"])
    data["comparison"] = retest_engine.compare(conn, scan)
    return data
