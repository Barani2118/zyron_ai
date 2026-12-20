from flask import Blueprint, Response, current_app, request

from ..models import database, findings
from ..security.auth import login_required
from ..services import fix_service
from ..utils.responses import fail, ok
from .helpers import require_finding, require_scan

bp = Blueprint("review", __name__, url_prefix="/api")


@bp.post("/findings/<int:finding_id>/decision")
@login_required
def decide(finding_id):
    finding = require_finding(finding_id)
    conn = database.get_db()
    done, error = fix_service.decide(conn, finding, (request.get_json(silent=True) or {}).get("decision", ""))
    if not done:
        return fail(error)
    return ok(finding=findings.get_by_id(conn, finding_id))


@bp.get("/scans/<int:scan_id>/export")
@login_required
def export(scan_id):
    scan = require_scan(scan_id)
    approved = [f for f in findings.list_for_scan(database.get_db(), scan_id) if f["decision"] == "approved"]
    text = fix_service.build_export(scan, approved)
    fix_service.save_patch_file(current_app.config, scan_id, text)
    return Response(text, mimetype="text/markdown",
                    headers={"Content-Disposition": f"attachment; filename=zyron_scan_{scan_id}_approved_fixes.md"})
