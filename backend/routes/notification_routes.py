from flask import Blueprint, g

from ..models import database, notifications
from ..security.auth import login_required
from ..services import notification_service
from ..utils.responses import ok

bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@bp.get("")
@login_required
def list_notifications():
    return ok(**notification_service.overview(database.get_db(), g.user_id))


@bp.post("/read")
@login_required
def read_all():
    notifications.mark_all_read(database.get_db(), g.user_id)
    return ok()
