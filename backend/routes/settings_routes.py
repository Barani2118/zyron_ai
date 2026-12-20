from flask import Blueprint, current_app

from ..security.auth import login_required
from ..services import settings_service
from ..utils.responses import ok

bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@bp.get("")
@login_required
def settings():
    return ok(settings=settings_service.build(current_app.config))
