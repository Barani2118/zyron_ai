from flask import Blueprint, current_app

from ..models import database
from ..security.auth import login_required
from ..services import ai_service
from ..utils.responses import ok
from .helpers import require_finding, require_scan

bp = Blueprint("ai", __name__, url_prefix="/api")


@bp.post("/findings/<int:finding_id>/explain")
@login_required
def explain(finding_id):
    finding = require_finding(finding_id)
    updated = ai_service.explain_finding(database.get_db(), current_app.config, finding)
    return ok(finding=updated)


@bp.post("/scans/<int:scan_id>/explain-all")
@login_required
def explain_all(scan_id):
    require_scan(scan_id)
    count = ai_service.explain_many(database.get_db(), current_app.config, scan_id)
    return ok(explained=count, limit=current_app.config["MAX_EXPLAIN_ALL"])
