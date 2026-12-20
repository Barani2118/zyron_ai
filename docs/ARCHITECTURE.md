# Architecture

```
Browser (frontend/: HTML + CSS + JS modules + 3D canvas)
   |  JSON over HTTP, session cookie + CSRF header
   v
Flask API (backend/app.py)  --  routes/  -->  services/  -->  models/ (SQLite)
                                               |
                                               +--> job_runner (thread pool) --> job_service.run_scan_job
                                                       |
                       website:  scanners/website/web_checker.py  (+ optional ZAP in Docker)
                       source :  integrations/github (clone) or security/safe_zip (unpack)
                                 scanners/source_code/ bandit | semgrep | gitleaks | trivy
                                       |
                                       v
                       engines/normalizer  -->  one common finding format, dedupe, sort, fingerprint
                                       |
                       models/findings  <--  engines/fix_engine (Gemini or offline library)
                                       |
              review (approve / reject) --> re-scan --> engines/retest_engine (passed / failed)
                                       |
                                   reports, exports, notifications
```

## Layers
- **routes/**: thin HTTP handlers. Check login, read input, call a service, return JSON.
- **schemas/**: validate what the user sends (usernames, scan targets).
- **security/**: the gates: CSRF + login, allowed-host check, GitHub address check, safe ZIP extraction, login lockout.
- **services/**: the use cases (start a scan, explain, decide, build a report).
- **scanners/**: one adapter per tool. Each returns findings in the common format and never crashes the scan.
- **engines/**: pure logic: normalising, severity counts, re-test comparison, fix suggestions, test runs.
- **integrations/**: the outside world: GitHub (git clone), Gemini, Supabase (prepared).
- **models/**: all SQL. Every query that returns user data is scoped to the logged-in user.
- **workers/**: the background job runner.

## Key design decisions
1. **Offline first.** SQLite, a canvas 3D scene, no CDN. Gemini and GitHub need internet; everything else does not.
2. **Never fake a result.** If a scanner did not run, the re-test is skipped instead of claiming a fix passed.
3. **The AI sees as little as possible.** Only ~13 lines around a finding. Secret-looking lines (Gitleaks, Bandit B105-B107) are never sent or stored.
4. **Untrusted content is data.** Findings can contain attacker text; the front end builds the DOM with `textContent` only, enforced by a test.
5. **Nothing is applied automatically.** Approved fixes become a Markdown file for the developer.
