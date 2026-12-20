from flask import abort, g

from ..models import database, findings, scans


def require_scan(scan_id):
    scan = scans.get_for_user(database.get_db(), scan_id, g.user_id)
    if scan is None:
        abort(404)
    return scan


def require_finding(finding_id):
    finding = findings.get_for_user(database.get_db(), finding_id, g.user_id)
    if finding is None:
        abort(404)
    return finding
