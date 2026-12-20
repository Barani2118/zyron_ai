"""Login check and CSRF protection for the JSON API."""
import functools
import hmac
import secrets

from flask import g, request, session

from ..utils.responses import fail

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def issue_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)
    return session["csrf"]


def csrf_ok():
    sent = request.headers.get("X-CSRF-Token", "").encode()
    expected = session.get("csrf", "").encode()
    return bool(expected) and hmac.compare_digest(sent, expected)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return fail("Please log in.", 401)
        g.user_id = session["user_id"]
        return view(*args, **kwargs)
    return wrapped
