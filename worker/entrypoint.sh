#!/bin/sh
# Starts Zyron-AI inside the scanner-tools image. Scans run in background threads of this process.
set -e
echo "Zyron-AI scanner image: checking tools..."
python scripts/check_tools.py || true
exec gunicorn backend.wsgi:app --bind 0.0.0.0:"${PORT:-5001}" --workers 1 --threads 8 --timeout 120
