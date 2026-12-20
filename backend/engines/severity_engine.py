from collections import Counter

SEVERITIES = ("critical", "high", "medium", "low", "info")


def count_by_severity(findings):
    counts = Counter(f["severity"] for f in findings)
    return {name: counts.get(name, 0) for name in SEVERITIES}
