# Security policy

## Rules for using the tool
Scan only websites, repositories and files you own or have written permission to test. The tool enforces this where it can:
- Websites must be in `ALLOWED_HOSTS` (default: localhost). Redirects to other hosts are not followed.
- Website checks are ordinary GET requests (plus one TRACE) with harmless marker text, at most 60 extra requests, with a short pause between them. No attacks, no brute force, no exploitation.
- GitHub: only public `https://github.com/owner/name` addresses (nothing else can reach `git clone`). No tokens are ever requested.
- Uploads: ZIP only, size limited, unpacked with protection against path tricks, links and zip bombs, deleted after the scan.
- Test runs execute a project's own code, so they are OFF by default and only possible for local folders.

## Controls in the application
| Risk | Control |
|---|---|
| Stolen or guessed passwords | salted password hashes, 8+ characters, lockout after 5 failures |
| CSRF | token in a header on every POST |
| Session theft | HttpOnly + SameSite cookies, new session at login, `COOKIES_SECURE` for HTTPS |
| One user reading another's data | every query is scoped to the user; other users get 404 (tested) |
| XSS from scanned content | DOM built with `textContent`, strict Content-Security-Policy, a test that forbids `innerHTML` |
| Secrets leaking to the AI | Gitleaks values redacted and never stored; secret lines never sent; only ~13 lines of code are sent |
| Prompt injection | scanner and code text is wrapped as data, and AI output is only displayed, never executed |
| Path traversal | file serving and snippet reading are restricted to their base folders (tested) |
| Error details leaking | users see short messages; details go to the server log |
| API key exposure | keys only in `.env` (ignored by Git); the settings page shows on/off, never the key |

## Known limits
- Login lockout is in memory (resets on restart) and per username.
- SQLite and in-process background jobs suit one server process, not a cluster.
- AI suggestions can be wrong. Always review and test before approving.
- No scanner finds every vulnerability.

## Deploying
Set `SECRET_KEY`, `COOKIES_SECURE=true`, `ALLOW_LOCAL_FOLDERS=false`, remove `localhost` from `ALLOWED_HOSTS` (on a server it means the server itself), consider `REGISTRATION_OPEN=false`, and keep `ALLOW_TEST_RUN=false`. Use `gunicorn backend.wsgi:app` with ONE worker. Never deploy the demo app.
