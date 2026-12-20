from ..utils.time_utils import now


def add(conn, scan_id, status, output):
    conn.execute("INSERT INTO test_runs (scan_id, status, output, created_at) VALUES (?, ?, ?, ?)",
                 (scan_id, status, output, now()))
    conn.commit()


def latest(conn, scan_id):
    row = conn.execute("SELECT status, output, created_at FROM test_runs WHERE scan_id = ? ORDER BY id DESC LIMIT 1",
                       (scan_id,)).fetchone()
    return dict(row) if row else None
