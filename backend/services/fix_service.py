"""Fix review: the developer approves or rejects every suggestion. Nothing is ever applied automatically."""
from pathlib import Path

from ..models import findings


def decide(conn, finding, decision):
    """Return (ok, error)."""
    if decision not in ("approved", "rejected", "pending"):
        return False, "Decision must be approved, rejected or pending."
    if decision == "approved" and not finding["ai_fix"]:
        return False, "Generate the explanation and suggested fix first, then approve it."
    findings.set_decision(conn, finding["id"], decision)
    return True, None


def build_export(scan, approved):
    lines = [f"# Zyron-AI approved fixes - scan #{scan['id']}", f"Target: {scan['label']}",
             f"Scan time: {scan['created_at']}", ""]
    if not approved:
        lines.append("No fixes have been approved yet.")
    for f in approved:
        lines += [f"## [{f['severity'].upper()}] {f['title']}", f"Location: {f['location']}", "",
                  f["ai_explanation"], "", "Suggested fix:", "```", f["ai_fix"], "```",
                  f"Re-test result: {f['retest_result']}", ""]
    return "\n".join(lines)


def save_patch_file(cfg, scan_id, text):
    folder = Path(cfg["STORAGE_DIR"]) / "patches"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"scan_{scan_id}_approved_fixes.md"
    path.write_text(text, encoding="utf-8")
    return path
