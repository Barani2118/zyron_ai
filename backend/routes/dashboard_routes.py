from flask import Blueprint, g

from ..models import database
from ..security.auth import login_required
from ..services import dashboard_service
from ..utils.responses import ok

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("")
@login_required
def dashboard():
    return ok(dashboard=dashboard_service.build(database.get_db(), g.user_id))
