from ..utils.time_utils import now


def add(conn, user_id, scan_id, message, level="info"):
    conn.execute("INSERT INTO notifications (user_id, scan_id, level, message, created_at) VALUES (?, ?, ?, ?, ?)",
                 (user_id, scan_id, level, message, now()))
    conn.commit()


def list_for_user(conn, user_id, limit=40):
    return [dict(r) for r in conn.execute(
        "SELECT id, scan_id, level, message, created_at, is_read FROM notifications "
        "WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit))]


def unread_count(conn, user_id):
    return conn.execute("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", (user_id,)).fetchone()[0]


def mark_all_read(conn, user_id):
    conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
