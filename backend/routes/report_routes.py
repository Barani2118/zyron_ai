from flask import Blueprint, Response

from ..models import database
from ..security.auth import login_required
from ..services import report_service
from ..utils.responses import ok
from .helpers import require_scan

bp = Blueprint("reports", __name__, url_prefix="/api/scans")


@bp.get("/<int:scan_id>/report")
@login_required
def report(scan_id):
    scan = require_scan(scan_id)
    return ok(report=report_service.build_report(database.get_db(), scan))


@bp.get("/<int:scan_id>/report.md")
@login_required
def report_markdown(scan_id):
    scan = require_scan(scan_id)
    text = report_service.to_markdown(report_service.build_report(database.get_db(), scan))
    return Response(text, mimetype="text/markdown",
                    headers={"Content-Disposition": f"attachment; filename=zyron_scan_{scan_id}_report.md"})
