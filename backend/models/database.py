"""SQLite connection helpers. The tables are defined in database/schema.sql."""
import sqlite3
from pathlib import Path

from flask import current_app, g

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.execute("PRAGMA journal_mode = WAL")      # lets the web page read while a scan writes
    except sqlite3.DatabaseError:
        pass
    return conn


def init_db(path):
    conn = connect(path)
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    # A scan that was queued or running when the server stopped can never finish.
    conn.execute("UPDATE scans SET status = 'failed', stage = 'Interrupted', "
                 "note = 'Interrupted by a server restart.' WHERE status IN ('queued', 'running')")
    conn.commit()
    conn.close()


def get_db():
    """One connection per web request."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()
