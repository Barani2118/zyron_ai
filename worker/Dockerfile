# The scanner-tools image. Identical to docker/worker.Dockerfile; kept here because the structure has a worker/ folder.
# Build the app image first:  docker build -f docker/backend.Dockerfile -t zyron-ai .
FROM zyron-ai:latest
USER root
RUN pip install --no-cache-dir semgrep
USER zyron
ENTRYPOINT ["/app/worker/entrypoint.sh"]
