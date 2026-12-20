"""Supabase connection (PREPARED, NOT USED BY DEFAULT).

Zyron-AI runs on SQLite so it works offline. The Postgres tables and Row Level Security policies for Supabase
are in database/migrations and database/policies. To move to Supabase you would replace the functions in
backend/models with calls through this client. That step is not done and not tested."""
import requests


class SupabaseClient:
    def __init__(self, url, anon_key):
        self.url = (url or "").rstrip("/")
        self.key = anon_key or ""

    @property
    def configured(self):
        return bool(self.url and self.key)

    def select(self, table, params=None, user_token=None):
        if not self.configured:
            raise RuntimeError("Supabase is not configured (SUPABASE_URL and SUPABASE_ANON_KEY are empty).")
        headers = {"apikey": self.key, "Authorization": f"Bearer {user_token or self.key}"}
        response = requests.get(f"{self.url}/rest/v1/{table}", headers=headers, params=params or {}, timeout=15)
        response.raise_for_status()
        return response.json()
