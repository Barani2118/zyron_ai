SEVERITY_SQL = ("CASE severity WHEN 'critical' THEN 4 WHEN 'high' THEN 3 WHEN 'medium' THEN 2 "
                "WHEN 'low' THEN 1 ELSE 0 END")
PUBLIC_COLUMNS = ("id, scan_id, source, title, severity, location, description, code_snippet, "
                  "ai_explanation, ai_fix, ai_provider, decision, retest_result")


def insert_many(conn, scan_id, findings):
    conn.executemany(
        "INSERT INTO findings (scan_id, source, title, severity, location, description, fingerprint, code_snippet) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(scan_id, f["source"], f["title"], f["severity"], f["location"], f["description"],
          f["fingerprint"], f.get("code_snippet", "")) for f in findings])
    conn.commit()


def list_for_scan(conn, scan_id, severity=None, source=None, decision=None, query=None):
    sql, args = f"SELECT {PUBLIC_COLUMNS} FROM findings WHERE scan_id = ?", [scan_id]
    for column, value in (("severity", severity), ("source", source), ("decision", decision)):
        if value:
            sql += f" AND {column} = ?"
            args.append(value)
    if query:
        sql += " AND (title LIKE ? OR location LIKE ? OR description LIKE ?)"
        args += [f"%{query}%"] * 3
    sql += f" ORDER BY {SEVERITY_SQL} DESC, id"
    return [dict(r) for r in conn.execute(sql, args)]


def get_for_user(conn, finding_id, user_id):
    row = conn.execute(
        "SELECT f.* FROM findings f JOIN scans s ON s.id = f.scan_id WHERE f.id = ? AND s.user_id = ?",
        (finding_id, user_id)).fetchone()
    return dict(row) if row else None


def set_ai(conn, finding_id, explanation, fix, provider):
    conn.execute("UPDATE findings SET ai_explanation = ?, ai_fix = ?, ai_provider = ? WHERE id = ?",
                 (explanation, fix, provider, finding_id))
    conn.commit()


def set_decision(conn, finding_id, decision):
    conn.execute("UPDATE findings SET decision = ? WHERE id = ?", (decision, finding_id))
    conn.commit()


def unexplained(conn, scan_id, limit):
    return [dict(r) for r in conn.execute(
        f"SELECT * FROM findings WHERE scan_id = ? AND ai_explanation = '' "
        f"ORDER BY {SEVERITY_SQL} DESC, id LIMIT ?", (scan_id, limit))]


def get_by_id(conn, finding_id):
    row = conn.execute(f"SELECT {PUBLIC_COLUMNS} FROM findings WHERE id = ?", (finding_id,)).fetchone()
    return dict(row) if row else None
