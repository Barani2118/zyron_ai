# API

All responses are JSON: `{"ok": true, ...}` or `{"ok": false, "error": "message"}`.
Every POST needs the header `X-CSRF-Token` (get the value from `GET /api/auth/csrf`; each login or logout returns a fresh one). All routes except `health`, `auth/csrf`, `auth/register`, `auth/login`, `auth/logout` and `auth/me` need a logged-in session (else 401). Other users' data always returns 404.

| Method | Path | Body / query | Returns |
|---|---|---|---|
| GET | `/api/health` | | `{ok, name}` |
| GET | `/api/auth/csrf` | | `csrf` |
| POST | `/api/auth/register` | `{username, password}` | message (400 invalid, 409 taken) |
| POST | `/api/auth/login` | `{username, password}` | `user`, `csrf` (401 wrong, 429 locked) |
| POST | `/api/auth/logout` | | `csrf` |
| GET | `/api/auth/me` | | `user` (or null), `unread` |
| POST | `/api/scans` | `{kind: website\|repo\|folder, target}` | `scan_id` (201) |
| POST | `/api/scans/upload` | multipart `file` (ZIP) | `scan_id` (201) |
| GET | `/api/scans/<id>` | | `scan` with `severity`, `events`, `comparison` |
| POST | `/api/scans/<id>/rescan` | multipart `file` for upload scans | new `scan_id` |
| GET | `/api/history` | `status`, `kind`, `q` | `scans` |
| GET | `/api/scans/<id>/findings` | `severity`, `source`, `decision`, `q` | `findings`, `sources` |
| POST | `/api/findings/<id>/explain` | | updated `finding` |
| POST | `/api/scans/<id>/explain-all` | | `explained`, `limit` |
| POST | `/api/findings/<id>/decision` | `{decision: approved\|rejected\|pending}` | `finding` (approve needs a fix first) |
| GET | `/api/scans/<id>/export` | | Markdown download of approved fixes |
| GET / POST | `/api/scans/<id>/tests` | | `allowed`, `reason`, `latest` (POST runs tests, 403 when off) |
| GET | `/api/scans/<id>/report` | | `report` |
| GET | `/api/scans/<id>/report.md` | | Markdown download |
| GET | `/api/notifications` | | `items`, `unread` |
| POST | `/api/notifications/read` | | |
| GET | `/api/settings` | | tools, Gemini status (never the key), flags, limits |
| GET | `/api/dashboard` | | totals, severity, decisions, recent, trend |
