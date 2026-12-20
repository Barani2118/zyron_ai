from ..models import scans
from ..models.scans import SEVERITIES


def build(conn, user_id):
    """Current picture: the latest finished scan of every target, so re-scans are not counted twice."""
    latest = [r["id"] for r in conn.execute(
        "SELECT s.id FROM scans s WHERE s.user_id = ? AND s.status = 'done' AND s.id = "
        "(SELECT MAX(id) FROM scans WHERE user_id = s.user_id AND kind = s.kind AND target = s.target "
        "AND status = 'done')", (user_id,))]
    counts = scans.severity_counts(conn, latest)
    severity = {name: sum(c[name] for c in counts.values()) for name in SEVERITIES}

    decisions = {"pending": 0, "approved": 0, "rejected": 0}
    if latest:
        marks = ",".join("?" * len(latest))
        for row in conn.execute(f"SELECT decision, COUNT(*) AS n FROM findings WHERE scan_id IN ({marks}) GROUP BY decision", latest):
            decisions[row["decision"]] = row["n"]

    recent_rows = scans.list_for_user(conn, user_id, limit=5)
    trend_rows = conn.execute("SELECT id, total FROM scans WHERE user_id = ? AND status = 'done' ORDER BY id DESC LIMIT 10",
                              (user_id,)).fetchall()
    total_scans = conn.execute("SELECT COUNT(*) FROM scans WHERE user_id = ?", (user_id,)).fetchone()[0]
    return {
        "scans_total": total_scans,
        "findings_open": sum(severity.values()),
        "severity": severity,
        "decisions": decisions,
        "recent": scans.as_dicts(conn, recent_rows),
        "trend": [{"id": r["id"], "total": r["total"]} for r in reversed(trend_rows)],
    }
