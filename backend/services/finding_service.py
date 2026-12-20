from ..engines.severity_engine import count_by_severity
from ..models import findings


def list_findings(conn, scan_id, filters):
    items = findings.list_for_scan(conn, scan_id, severity=filters.get("severity"), source=filters.get("source"),
                                   decision=filters.get("decision"), query=filters.get("q"))
    return items


def sources_in_scan(conn, scan_id):
    return sorted({f["source"] for f in findings.list_for_scan(conn, scan_id)})


def summary(conn, scan_id):
    return count_by_severity(findings.list_for_scan(conn, scan_id))
