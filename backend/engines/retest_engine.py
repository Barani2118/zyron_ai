"""Re-scan logic: compares a new scan with the scan it re-checks."""
from collections import Counter


def update_retests(conn, new_scan_id, parent_id):
    """Every APPROVED finding of the earlier scan: 'passed' if that issue is gone, otherwise 'failed'."""
    old = Counter(r["fingerprint"] for r in conn.execute("SELECT fingerprint FROM findings WHERE scan_id = ?", (parent_id,)))
    new = Counter(r["fingerprint"] for r in conn.execute("SELECT fingerprint FROM findings WHERE scan_id = ?", (new_scan_id,)))
    approved = conn.execute("SELECT id, fingerprint FROM findings WHERE scan_id = ? AND decision = 'approved'",
                            (parent_id,)).fetchall()
    for row in approved:
        result = "passed" if new[row["fingerprint"]] < old[row["fingerprint"]] else "failed"
        conn.execute("UPDATE findings SET retest_result = ? WHERE id = ?", (result, row["id"]))
    conn.commit()


def compare(conn, scan):
    """Before and after numbers for a re-scan, or None when the scan is not a re-scan."""
    parent_id = scan["parent_scan_id"]
    if not parent_id:
        return None
    parent = conn.execute("SELECT fingerprint, decision, retest_result FROM findings WHERE scan_id = ?", (parent_id,)).fetchall()
    new = conn.execute("SELECT fingerprint FROM findings WHERE scan_id = ?", (scan["id"],)).fetchall()
    old_counts = Counter(r["fingerprint"] for r in parent)
    new_counts = Counter(r["fingerprint"] for r in new)
    return {
        "parent_id": parent_id,
        "before": len(parent),
        "after": len(new),
        "approved": sum(1 for r in parent if r["decision"] == "approved"),
        "passed": sum(1 for r in parent if r["retest_result"] == "passed"),
        "failed": sum(1 for r in parent if r["retest_result"] == "failed"),
        "new_issues": sum(max(0, n - old_counts.get(key, 0)) for key, n in new_counts.items()),
    }
