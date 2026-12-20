from ..engines import fix_engine
from ..models import findings


def explain_finding(conn, cfg, finding):
    """Explain one finding (skipped when it already has an explanation). Returns the updated finding."""
    if not finding["ai_explanation"]:
        result = fix_engine.get_ai_help(finding, cfg["GEMINI_API_KEY"], cfg["GEMINI_MODEL"],
                                        snippet=finding.get("code_snippet", ""))
        findings.set_ai(conn, finding["id"], result["explanation"], result["fix"], result["provider"])
    return findings.get_by_id(conn, finding["id"])


def explain_many(conn, cfg, scan_id):
    """Explain the most severe unexplained findings, a few at a time (protects the free Gemini limit)."""
    batch = findings.unexplained(conn, scan_id, cfg["MAX_EXPLAIN_ALL"])
    for finding in batch:
        explain_finding(conn, cfg, finding)
    return len(batch)
