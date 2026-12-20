"""Thin service layer over the GitHub integration."""
from ..security.repo_url import parse_github_url


def check_address(value):
    """Return (clean_url, label, error) for a GitHub repository address typed by a user."""
    return parse_github_url(value)
