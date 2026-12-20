import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from ..models import users
from ..schemas.auth_schema import validate_credentials
from ..security import throttle


def register(conn, cfg, username, password):
    """Return (user_id, error)."""
    if not cfg["REGISTRATION_OPEN"]:
        return None, "Registration is closed on this server."
    username = (username or "").strip()
    error = validate_credentials(username, password)
    if error:
        return None, error
    try:
        return users.create(conn, username, generate_password_hash(password)), None
    except sqlite3.IntegrityError:
        return None, "That username is already taken."


def login(conn, username, password):
    """Return (user_row, error)."""
    username = (username or "").strip()
    if throttle.is_locked(username):
        return None, "Too many wrong attempts. Wait a few minutes and try again."
    user = users.get_by_username(conn, username)
    if user is None or not check_password_hash(user["password_hash"], password or ""):
        throttle.record_failure(username)
        return None, "Wrong username or password."
    throttle.clear(username)
    return user, None
