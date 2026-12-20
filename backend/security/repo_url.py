"""Accepts only plain public GitHub repository addresses, nothing else (no options, no other hosts)."""
import re

PATTERN = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]{1,100})/([A-Za-z0-9_.-]{1,100}?)(?:\.git)?/?$")


def parse_github_url(value):
    """Return (clean_url, "owner/name", error)."""
    value = (value or "").strip()
    if value.lower().startswith("github.com/"):
        value = "https://" + value
    match = PATTERN.match(value)
    if not match:
        return None, None, "Enter a public GitHub address like https://github.com/owner/repository"
    owner, name = match.groups()
    for part in (owner, name):
        if part.startswith(("-", ".")) or part in (".", ".."):
            return None, None, "That repository name is not valid."
    return f"https://github.com/{owner}/{name}", f"{owner}/{name}", None
