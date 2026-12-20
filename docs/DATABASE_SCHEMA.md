# Database (SQLite, `database/schema.sql`)

```
users 1---* scans 1---* findings
              |  \---* scan_events
              |  \---* test_runs
              \--- parent_scan_id (a re-scan points to the scan it checks)
users 1---* notifications
```

| Table | Important columns |
|---|---|
| users | `username` (unique), `password_hash` (salted hash, never the password) |
| scans | `user_id`, `kind` (website / repo / folder / upload), `target`, `label`, `parent_scan_id`, `status` (queued / running / done / failed), `stage`, `progress`, `total`, `note` |
| findings | `scan_id`, `source` (tool), `title`, `severity`, `location`, `description`, `fingerprint`, `code_snippet`, `ai_explanation`, `ai_fix`, `ai_provider`, `decision`, `retest_result` |
| scan_events | the timeline shown on the progress page |
| notifications | `user_id`, `level`, `message`, `is_read` |
| test_runs | `status`, `output` of an optional test run |

**Fingerprint:** `tool|title|location` without the line number (line numbers move when code changes). A re-scan marks an approved finding *passed* when its fingerprint occurs fewer times than before.

`database/migrations/001_supabase_postgres.sql` and `database/policies/rls_policies.sql` hold the Postgres version with Row Level Security. They are prepared, not connected.
