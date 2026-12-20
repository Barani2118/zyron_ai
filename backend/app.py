"""Zyron-AI backend: a JSON API under /api plus the website files from the frontend folder."""
import logging
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import job_runner
from .models import database
from .routes import (ai_routes, auth_routes, dashboard_routes, findings_routes, history_routes,
                     notification_routes, report_routes, review_routes, scan_routes, settings_routes, test_routes)
from .security.auth import UNSAFE_METHODS, csrf_ok
from .utils.logging_setup import setup_logging
from .utils.responses import fail

CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")


def create_app(test_config=None):
    setup_logging()
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    storage = Path(app.config["STORAGE_DIR"])
    for sub in ("temp", "scan-workspaces", "patches", "reports"):
        (storage / sub).mkdir(parents=True, exist_ok=True)
    database.init_db(app.config["DATABASE"])
    job_runner.init(app.config["SCAN_WORKERS"], sync=app.config["SYNC_JOBS"])
    app.teardown_appcontext(database.close_db)

    for module in (auth_routes, scan_routes, history_routes, findings_routes, ai_routes, review_routes,
                   test_routes, report_routes, notification_routes, settings_routes, dashboard_routes):
        app.register_blueprint(module.bp)

    @app.before_request
    def protect_api():
        if request.path.startswith("/api/") and request.method in UNSAFE_METHODS and not csrf_ok():
            return fail("Missing or invalid security token. Refresh the page and try again.", 400)

    @app.after_request
    def add_headers(response):
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers["Cache-Control"] = "no-store" if request.path.startswith("/api/") else "no-cache"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            message = "File too large." if error.code == 413 else (error.description or error.name)
            return jsonify({"ok": False, "error": message}), error.code
        return error

    @app.errorhandler(Exception)
    def crash(error):
        logging.getLogger("zyron").exception("Unhandled error")
        return fail("Something went wrong on the server.", 500)

    @app.get("/api/health")
    def health():
        return jsonify({"ok": True, "name": "zyron-ai"})

    @app.get("/")
    def index():
        return send_from_directory(app.config["FRONTEND_DIR"], "index.html")

    @app.get("/<path:filename>")
    def frontend_files(filename):
        if filename.startswith("api/"):
            return fail("Not found.", 404)
        return send_from_directory(app.config["FRONTEND_DIR"], filename)

    return app
