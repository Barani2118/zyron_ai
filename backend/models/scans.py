from ..utils.time_utils import now

UPDATABLE = {"status", "stage", "progress", "total", "note", "finished_at"}
SEVERITIES = ("critical", "high", "medium", "low", "info")


def create(conn, user_id, kind, target, label, parent_id=None):
    cursor = conn.execute(
        "INSERT INTO scans (user_id, kind, target, label, parent_scan_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, kind, target, label, parent_id, now()))
    conn.commit()
    return cursor.lastrowid


def get(conn, scan_id):
    return conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()


def get_for_user(conn, scan_id, user_id):
    return conn.execute("SELECT * FROM scans WHERE id = ? AND user_id = ?", (scan_id, user_id)).fetchone()


def update(conn, scan_id, **fields):
    fields = {k: v for k, v in fields.items() if k in UPDATABLE}
    if not fields:
        return
    names = ", ".join(f"{name} = ?" for name in fields)
    conn.execute(f"UPDATE scans SET {names} WHERE id = ?", (*fields.values(), scan_id))
    conn.commit()


def list_for_user(conn, user_id, status=None, kind=None, query=None, limit=100):
    sql, args = "SELECT * FROM scans WHERE user_id = ?", [user_id]
    if status:
        sql += " AND status = ?"
        args.append(status)
    if kind:
        sql += " AND kind = ?"
        args.append(kind)
    if query:
        sql += " AND (label LIKE ? OR target LIKE ?)"
        args += [f"%{query}%", f"%{query}%"]
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    return conn.execute(sql, args).fetchall()


def severity_counts(conn, scan_ids):
    """{scan_id: {severity: count}} for many scans in one query."""
    counts = {sid: dict.fromkeys(SEVERITIES, 0) for sid in scan_ids}
    if scan_ids:
        marks = ",".join("?" * len(scan_ids))
        for row in conn.execute(
                f"SELECT scan_id, severity, COUNT(*) AS n FROM findings WHERE scan_id IN ({marks}) "
                "GROUP BY scan_id, severity", list(scan_ids)):
            counts[row["scan_id"]][row["severity"]] = row["n"]
    return counts


def as_dicts(conn, rows):
    counts = severity_counts(conn, [r["id"] for r in rows])
    return [{**dict(r), "severity": counts[r["id"]]} for r in rows]


def add_event(conn, scan_id, message):
    conn.execute("INSERT INTO scan_events (scan_id, at, message) VALUES (?, ?, ?)", (scan_id, now(), message))
    conn.commit()


def events(conn, scan_id):
    return [dict(r) for r in conn.execute(
        "SELECT at, message FROM scan_events WHERE scan_id = ? ORDER BY id", (scan_id,))]
