# Setup guide (Windows, small steps)

1. Install **Python 3.12** and **Git**. Check: `py -3.12 --version` and `git --version`.
2. Open the project folder in VS Code and open a terminal (Terminal > New Terminal).
3. Create the environment: `py -3.12 -m venv venv`
4. Turn it on: `venv\Scripts\activate` (you should see `(venv)`). If PowerShell blocks it: `Set-ExecutionPolicy -Scope Process Bypass`.
5. Install packages (needs internet, 5 to 10 minutes): `pip install -r backend\requirements.txt`
6. Create your settings file: `copy .env.example .env`
7. Make a secret: `python -c "import secrets; print(secrets.token_hex(32))"` and paste it after `SECRET_KEY=` in `.env`.
8. (Optional) Get a free Gemini key at https://aistudio.google.com (Get API key), paste it after `GEMINI_API_KEY=`. Never share it. Without it the offline library is used.
9. Check everything: `python scripts\check_tools.py`
10. Run the tests: `python -m pytest -q backend\tests`
11. Start: `python backend\wsgi.py` and open http://127.0.0.1:5001

## Optional scanners
- **Semgrep:** `pip install semgrep` (on Windows it may need WSL or Docker).
- **Gitleaks** and **Trivy:** download the programs from their GitHub release pages and put them on your PATH.
- **OWASP ZAP:** install Docker Desktop and set `ENABLE_ZAP=true`.

## Weak internet
Only three things need internet: installing packages, the Gemini key check, and cloning GitHub repositories. Website scans of localhost, uploads and local folders work offline, and explanations fall back to the offline library.

## Problems
- *Scan failed, "Could not reach the website"*: start the app you want to scan first.
- *"No scanner could run"*: `pip install bandit`.
- *"not on the allowed host list"*: add the host to `ALLOWED_HOSTS` in `.env` only if you own it, then restart.
- Anything else: the server terminal prints the details; the scan page shows a short message.
