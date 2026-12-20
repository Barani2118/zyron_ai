# Zyron-AI: project documentation

## Problem
Developers miss security weaknesses as code changes, and some weaknesses only show when a site is running. Manual review is slow and error-prone.

## Objective
A prototype that scans **running websites and source code**, explains each finding with AI, lets the developer **review** the suggested fix, then **re-tests** to prove the fix worked, without ever changing code by itself.

## Workflow
1. Sign in. 2. Choose a target (website / GitHub repo / ZIP / local folder). 3. Scan runs in the background with a live timeline.
4. Findings from every tool are merged into one list. 5. AI explains each and suggests a fix.
6. The developer approves or rejects. 7. (Optional) run the project's own tests. 8. Fix the code, then **re-scan**: approved fixes show *passed* or *failed*.
9. Download the report and the approved fixes.

## Technologies
Python 3.12, Flask, SQLite, Bandit, Semgrep, Gitleaks, Trivy (optional), OWASP ZAP (optional), Google Gemini, vanilla JavaScript modules, canvas 3D, Pytest, Node test runner, Docker (prepared), Supabase files (prepared).

## What is different from the original proposal
| Proposal | Built |
|---|---|
| Snyk | free tools instead: Bandit, Semgrep, Gitleaks, Trivy |
| Continuous monitoring | scans on demand and re-scans; scheduled scans are future work |
| Isolated tests and re-scan | re-scan done; tests only for trusted local folders (OFF by default) because tests run the project's code |
| Patch saved as a separate change | approved fixes saved as a Markdown file (not an applied diff) |
| OpenAI | Google Gemini with offline fallback |

## Limitations
See `docs/SECURITY_POLICY.md` and the README: no scanner is complete, AI can be wrong, SQLite and threads suit a single server, and the Docker, Supabase, ZAP, Semgrep, Gitleaks and Trivy parts are prepared but were not executed in the build environment.

## Future work
Scheduled scans, a separate queue worker, auto-applying patches inside a sandbox, PostgreSQL/Supabase data layer, more website checks (login-protected pages, POST forms), SARIF export.
