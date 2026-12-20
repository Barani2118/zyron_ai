from flask import Blueprint, g, request

from ..models import database, scans
from ..security.auth import login_required
from ..utils.responses import ok

bp = Blueprint("history", __name__, url_prefix="/api/history")


@bp.get("")
@login_required
def history():
    conn = database.get_db()
    rows = scans.list_for_user(conn, g.user_id, status=request.args.get("status") or None,
                               kind=request.args.get("kind") or None, query=request.args.get("q") or None)
    return ok(scans=scans.as_dicts(conn, rows))
