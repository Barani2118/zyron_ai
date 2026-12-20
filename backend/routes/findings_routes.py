from flask import Blueprint, request

from ..models import database
from ..security.auth import login_required
from ..services import finding_service
from ..utils.responses import ok
from .helpers import require_scan

bp = Blueprint("findings", __name__, url_prefix="/api/scans")


@bp.get("/<int:scan_id>/findings")
@login_required
def list_findings(scan_id):
    require_scan(scan_id)
    conn = database.get_db()
    filters = {k: request.args.get(k) or None for k in ("severity", "source", "decision", "q")}
    return ok(findings=finding_service.list_findings(conn, scan_id, filters),
              sources=finding_service.sources_in_scan(conn, scan_id))
