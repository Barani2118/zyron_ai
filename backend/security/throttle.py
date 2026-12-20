"""Simple brute-force protection: 5 wrong passwords in 5 minutes locks that username for a while."""
import time

MAX_TRIES, WINDOW = 5, 300
_failed = {}


def is_locked(username):
    recent = [t for t in _failed.get(username, []) if time.time() - t < WINDOW]
    _failed[username] = recent
    return len(recent) >= MAX_TRIES


def record_failure(username):
    _failed.setdefault(username, []).append(time.time())


def clear(username):
    _failed.pop(username, None)


def reset_all():
    _failed.clear()
