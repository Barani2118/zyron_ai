"""What is installed and switched on. Shown on the Settings page."""
import importlib.util
import shutil


def tool_status():
    def tool(name, available, note):
        return {"name": name, "available": bool(available), "note": note}
    return [
        tool("Website checker", True, "Built in. Always available."),
        tool("Bandit", importlib.util.find_spec("bandit") is not None, "Python code scanner. pip install bandit"),
        tool("Semgrep", shutil.which("semgrep"), "Optional. Pattern rules for code."),
        tool("Gitleaks", shutil.which("gitleaks"), "Optional. Finds passwords and keys inside files."),
        tool("Trivy", shutil.which("trivy"), "Optional. Library vulnerabilities and configuration mistakes."),
        tool("Git", shutil.which("git"), "Needed to scan GitHub repositories."),
        tool("Docker", shutil.which("docker"), "Optional. Needed only for the OWASP ZAP scan."),
    ]


def build(cfg):
    return {
        "tools": tool_status(),
        "gemini": {"configured": bool(cfg["GEMINI_API_KEY"]), "model": cfg["GEMINI_MODEL"]},
        "allowed_hosts": cfg["ALLOWED_HOSTS"],
        "flags": {"allow_local_folders": cfg["ALLOW_LOCAL_FOLDERS"], "allow_test_run": cfg["ALLOW_TEST_RUN"],
                  "enable_zap": cfg["ENABLE_ZAP"], "registration_open": cfg["REGISTRATION_OPEN"]},
        "limits": {"max_upload_mb": cfg["MAX_UPLOAD_MB"], "max_repo_mb": cfg["MAX_REPO_MB"],
                   "explain_batch": cfg["MAX_EXPLAIN_ALL"]},
    }
