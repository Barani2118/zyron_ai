"""The only place that talks to Google Gemini."""
import time


def generate(prompt, api_key, model):
    from google import genai   # imported here so the app still starts when the package is missing
    try:
        from google.genai import types
        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=30_000))
    except Exception:
        client = genai.Client(api_key=api_key)
    last_error = None
    for attempt in range(2):
        try:
            return client.models.generate_content(model=model, contents=prompt).text
        except Exception as exc:        # no internet, quota (429), wrong model name...
            last_error = exc
            time.sleep(2 * (attempt + 1))
    raise last_error
