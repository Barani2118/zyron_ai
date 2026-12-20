"""Start Zyron-AI:   python backend/wsgi.py    then open http://127.0.0.1:5001
For a server: gunicorn backend.wsgi:app"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    # debug stays OFF: Flask's debugger can run code, and this is a security tool.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5001)), debug=False, threaded=True)
