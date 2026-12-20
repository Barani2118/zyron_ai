from flask import Blueprint, current_app, request, session

from ..models import database, notifications, users
from ..security.auth import issue_csrf
from ..services import auth_service
from ..utils.responses import fail, ok

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.get("/csrf")
def csrf():
    return ok(csrf=issue_csrf())


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    user_id, error = auth_service.register(database.get_db(), current_app.config,
                                           data.get("username"), data.get("password"))
    if error:
        return fail(error, 409 if "taken" in error else 400)
    return ok(message="Account created. You can log in now.", csrf=issue_csrf())


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user, error = auth_service.login(database.get_db(), data.get("username"), data.get("password"))
    if error:
        return fail(error, 429 if "Too many" in error else 401)
    session.clear()                       # a fresh session after login prevents session fixation
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return ok(user={"id": user["id"], "username": user["username"]}, csrf=issue_csrf())


@bp.post("/logout")
def logout():
    session.clear()
    return ok(csrf=issue_csrf())


@bp.get("/me")
def me():
    user_id = session.get("user_id")
    if user_id is None:
        return ok(user=None, csrf=issue_csrf())
    conn = database.get_db()
    user = users.get_by_id(conn, user_id)
    if user is None:
        session.clear()
        return ok(user=None, csrf=issue_csrf())
    return ok(user={"id": user["id"], "username": user["username"]}, unread=notifications.unread_count(conn, user_id),
              csrf=issue_csrf())
