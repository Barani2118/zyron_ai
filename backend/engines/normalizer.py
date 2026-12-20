"""One common format for every finding, whatever tool produced it."""
import os

SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


def make_finding(source, title, severity, location, description=""):
    severity = str(severity).lower()
    if severity not in SEVERITY_ORDER:
        severity = "info"
    return {"source": source, "title": title, "severity": severity,
            "location": location, "description": (description or "").strip()}


def relative_path(filename, base):
    if base:
        try:
            filename = os.path.relpath(filename, base)
        except ValueError:      # another drive on Windows
            pass
    return filename.replace("\\", "/")


def fingerprint(finding):
    """Same issue = same fingerprint. Line numbers are ignored because they move when code changes."""
    location = finding["location"]
    if not location.lower().startswith("http"):
        head, _, tail = location.rpartition(":")
        if head and tail.isdigit():
            location = head
    return f'{finding["source"]}|{finding["title"]}|{location}'


def merge(findings):
    """Remove exact duplicates, add fingerprints, sort most severe first."""
    seen, unique = set(), []
    for f in findings:
        key = (f["source"], f["title"], f["location"])
        if key not in seen:
            seen.add(key)
            unique.append({**f, "fingerprint": fingerprint(f)})
    return sorted(unique, key=lambda f: (-SEVERITY_ORDER.get(f["severity"], 0), f["title"], f["location"]))
