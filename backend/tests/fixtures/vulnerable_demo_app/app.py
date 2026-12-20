"""Deliberately vulnerable demo app. NEVER put this on the internet.
It is only a practice target for Zyron-AI. Run it on your own laptop:
    python backend/tests/fixtures/vulnerable_demo_app/app.py
Then scan  http://localhost:5000  (website scan) or this folder (code scan)."""
import os
import sqlite3

from flask import Flask, make_response, request

app = Flask(__name__)

# BUG 1: a secret written inside the code
SECRET_KEY = "super-secret-123"
app.config["SECRET_KEY"] = SECRET_KEY

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.db")


def get_db():
    return sqlite3.connect(DB_FILE)


def init_db():
    db = get_db()
    db.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, role TEXT)")
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        db.executemany("INSERT INTO users (name, role) VALUES (?, ?)", [("alice", "admin"), ("bob", "user")])
    db.commit()
    db.close()


@app.route("/")
def home():
    response = make_response("<h1>Demo app</h1><a href='/search?q=alice'>Search</a>")
    # BUG 6: a cookie without the HttpOnly and SameSite flags
    response.set_cookie("visitor", "guest-123")
    return response


@app.route("/search")
def search():
    q = request.args.get("q", "")
    db = get_db()
    # BUG 2: SQL injection (user input is joined into the query)
    rows = db.execute("SELECT name FROM users WHERE name = '" + q + "'").fetchall()
    db.close()
    # BUG 3: reflected XSS (user input is sent back as raw HTML)
    return "<p>Results for " + q + ": " + str(rows) + "</p>"


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    # BUG 4: command injection (user input is passed to a shell)
    return os.popen("ping -n 1 " + host).read()


# BUG 7: no security headers are set anywhere (found by the website scan)

if __name__ == "__main__":
    init_db()
    # BUG 5: debug mode is on
    app.run(port=5000, debug=True)
