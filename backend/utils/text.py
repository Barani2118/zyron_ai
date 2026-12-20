def short(text, limit=200):
    """Last part of a message, on one line (error messages usually end with the useful part)."""
    return (text or "").strip().replace("\n", " ")[-limit:]
