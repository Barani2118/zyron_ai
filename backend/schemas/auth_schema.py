import re


def validate_credentials(username, password):
    """Return an error message, or None when the values are fine."""
    if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username or ""):
        return "Username must be 3 to 30 letters, numbers or underscores."
    if len(password or "") < 8:
        return "Password must be at least 8 characters."
    if len(password) > 200:
        return "Password is too long."
    return None
