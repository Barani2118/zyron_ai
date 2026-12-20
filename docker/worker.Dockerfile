# Same app, plus the optional scanners (Semgrep). Gitleaks and Trivy are Go programs: add them from their
# release pages (see the commented lines). Prepared, not tested here.
FROM zyron-ai:latest
USER root
RUN pip install --no-cache-dir semgrep
# RUN curl -sSL <gitleaks release url> | tar -xz -C /usr/local/bin gitleaks
# RUN curl -sSL <trivy release url> | tar -xz -C /usr/local/bin trivy
USER zyron
