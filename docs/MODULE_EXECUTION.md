# Module execution guide

The 13 modules in the order a user meets them. Each row says what it does, where the code is, and how to check it.

| # | Module | What it does | Front end | Back end | Check |
|---|---|---|---|---|---|
| 1 | Auth | register, sign in, lockout after 5 wrong passwords, CSRF | `modules/auth` | `routes/auth_routes.py`, `services/auth_service.py` | `backend/tests/security` |
| 2 | Dashboard | totals, severity donut, trend, recent scans | `modules/dashboard` | `services/dashboard_service.py` | `test_api_flow` |
| 3 | Scan center | choose website / GitHub / ZIP / folder and start | `modules/scan-center` | `routes/scan_routes.py`, `schemas/scan_schema.py` | `test_security` (gates) |
| 4 | Scan progress | live ring, stage and timeline (polls every 1.5 s) | `modules/scan-progress` | `services/job_service.py` | `test_api_flow` |
| 5 | Findings | filter, search, expand, snippet | `modules/findings` | `routes/findings_routes.py` | `test_api_flow` |
| 6 | AI analysis | explanation + suggested fix (Gemini or offline) | `modules/ai-analysis` | `engines/fix_engine.py` | `test_engines` |
| 7 | Fix review | approve / reject, download approved fixes | `modules/fix-review` | `services/fix_service.py` | `test_api_flow` |
| 8 | Testing | run a local project's own tests (OFF by default) | `modules/testing` | `engines/test_engine.py` | `test_engines`, `test_api_flow` |
| 9 | Re-scanning | scan again, mark approved fixes passed / failed | `modules/rescanning` | `engines/retest_engine.py` | `test_engines`, `test_api_flow` |
| 10 | History | every scan, with filters | `modules/history` | `routes/history_routes.py` | `test_api_flow` |
| 11 | Reports | printable report, Markdown download | `modules/reports` | `services/report_service.py` | `test_api_flow` |
| 12 | Notifications | scan finished / failed | `modules/notifications` | `services/notification_service.py` | `test_api_flow` |
| 13 | Settings | what is installed and switched on | `modules/settings` | `services/settings_service.py` | `test_api_flow` |

## Results to record for your report (answer key for `vulnerable_demo_app`)
Run each scan, then fill the last column. "Expected" is what each tool can realistically see.

| Planted bug | Where | Expected from | Found? |
|---|---|---|---|
| Hardcoded secret | `app.py` top | Bandit B105 (code scan) | |
| SQL injection | `/search` | Bandit B608, Semgrep (code scan); website checker (SQL error) | |
| Reflected XSS | `/search` | Website checker; NOT Bandit (it has no rule) | |
| Command injection | `/ping` | Bandit B605, Semgrep (code scan); not visible from outside | |
| Debug mode | `app.run(debug=True)` | Bandit B201, Semgrep; website checker (debug page) | |
| Cookie without flags | `/` | Website checker | |
| No security headers | whole site | Website checker | |
| Old libraries | `requirements.txt` | Trivy (code scan, optional) | |

A bug that one method misses and another finds is a real result: it shows why both code and website scanning are used.
