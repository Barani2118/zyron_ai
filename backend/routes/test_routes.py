from flask import Blueprint, current_app

from ..models import database, test_runs
from ..security.auth import login_required
from ..services import test_service
from ..utils.responses import fail, ok
from .helpers import require_scan

bp = Blueprint("testing", __name__, url_prefix="/api/scans")


@bp.get("/<int:scan_id>/tests")
@login_required
def status(scan_id):
    scan = require_scan(scan_id)
    allowed, reason = test_service.availability(current_app.config, scan)
    return ok(allowed=allowed, reason=reason, latest=test_runs.latest(database.get_db(), scan_id))


@bp.post("/<int:scan_id>/tests")
@login_required
def run(scan_id):
    scan = require_scan(scan_id)
    result, error = test_service.run(database.get_db(), current_app.config, scan)
    if error:
        return fail(error, 403)
    return ok(latest=result)
