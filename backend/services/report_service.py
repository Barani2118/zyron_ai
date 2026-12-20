from datetime import datetime

from ..engines import retest_engine
from ..engines.severity_engine import count_by_severity
from ..models import findings

LIMITATIONS = ("No scanner finds every vulnerability. The AI suggestions can be wrong and must be reviewed and "
               "tested by a developer. Zyron-AI never changes code or live websites by itself.")


def build_report(conn, scan):
    items = findings.list_for_scan(conn, scan["id"])
    return {
        "scan": dict(scan),
        "summary": count_by_severity(items),
        "findings": items,
        "approved": [f for f in items if f["decision"] == "approved"],
        "comparison": retest_engine.compare(conn, scan),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "limitations": LIMITATIONS,
    }


def to_markdown(report):
    scan, summary = report["scan"], report["summary"]
    lines = [f"# Zyron-AI security report - scan #{scan['id']}", "",
             f"- Target: {scan['label']} ({scan['kind']})", f"- Scan time: {scan['created_at']}",
             f"- Status: {scan['status']}", f"- Total findings: {sum(summary.values())}", ""]
    lines += [f"  - {name}: {count}" for name, count in summary.items() if count]
    if report["comparison"]:
        c = report["comparison"]
        lines += ["", f"## Before and after (re-scan of scan #{c['parent_id']})",
                  f"- Findings before: {c['before']}", f"- Findings now: {c['after']}",
                  f"- Approved fixes: {c['approved']} (passed {c['passed']}, failed {c['failed']})",
                  f"- New issues: {c['new_issues']}"]
    lines += ["", "## Findings", "", "| Severity | Issue | Location | Tool | Decision | Re-test |", "|---|---|---|---|---|---|"]
    for f in report["findings"]:
        lines.append(f"| {f['severity']} | {f['title']} | {f['location']} | {f['source']} | {f['decision']} | {f['retest_result']} |")
    lines += ["", "## Approved fixes", ""]
    if not report["approved"]:
        lines.append("None yet.")
    for f in report["approved"]:
        lines += [f"### {f['title']}", f"{f['location']}", "", f["ai_explanation"], "", "```", f["ai_fix"], "```", ""]
    lines += ["## Limitations", report["limitations"]]
    return "\n".join(lines)
