# Zyron-AI backend + front end in one image. (Prepared; build it with: docker build -f docker/backend.Dockerfile -t zyron-ai .)
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 1001 zyron

WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt gunicorn

COPY backend backend
COPY frontend frontend
COPY database database
COPY scanner-config scanner-config
RUN mkdir -p storage/temp storage/scan-workspaces storage/patches storage/reports && chown -R zyron:zyron /app

USER zyron
ENV PORT=5001 ALLOW_LOCAL_FOLDERS=false COOKIES_SECURE=true
EXPOSE 5001
# One worker: scans run in background threads and the database is a single SQLite file.
CMD ["sh", "-c", "gunicorn backend.wsgi:app --bind 0.0.0.0:${PORT} --workers 1 --threads 8 --timeout 120"]
