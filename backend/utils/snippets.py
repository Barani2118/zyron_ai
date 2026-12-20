"""A few lines of code around a finding. Only this small snippet is ever shown to the AI."""
from pathlib import Path

NO_SNIPPET_PREFIXES = ("B105", "B106", "B107")   # Bandit "hardcoded password" tests: the line holds the secret


def wants_snippet(finding):
    if finding["source"] == "gitleaks":
        return False
    return not finding["title"].startswith(NO_SNIPPET_PREFIXES)


def read_snippet(base, location, context=6, max_chars=1500):
    file_part, _, line_part = location.rpartition(":")
    if not file_part or not line_part.isdigit():
        return ""
    try:
        base_path = Path(base).resolve()
        target = (base_path / file_part).resolve()
        if not target.is_relative_to(base_path) or not target.is_file():
            return ""
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    line = int(line_part)
    first, last = max(1, line - context), min(len(lines), line + context)
    return "\n".join(f"{n}: {lines[n - 1]}" for n in range(first, last + 1))[:max_chars]
