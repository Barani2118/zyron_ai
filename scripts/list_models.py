"""Checks that your Gemini key works and shows model names you can use.   python scripts/list_models.py"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.config import Config  # noqa: E402

if not Config.GEMINI_API_KEY:
    raise SystemExit("GEMINI_API_KEY is empty. Put your key in the .env file first.")
try:
    from google import genai
except ImportError:
    raise SystemExit("The google-genai package is missing. Run: pip install google-genai")

client = genai.Client(api_key=Config.GEMINI_API_KEY)
names = [m.name for m in client.models.list()]
print(f"Your key works. {len(names)} models available. First 15:")
for name in names[:15]:
    print(" ", name)
print("If the default fails, put one name (without 'models/') in GEMINI_MODEL in .env.")
