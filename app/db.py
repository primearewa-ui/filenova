import sqlite3
from datetime import datetime, timezone, date
from app.config import config

def connect():
    db = sqlite3.connect(config.database_path)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            premium_until TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            day TEXT NOT NULL,
            operation TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)

def touch_user(user):
    with connect() as db:
        db.execute("""
        INSERT INTO users(user_id, username, first_name, created_at)
        VALUES(?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,
        first_name=excluded.first_name
        """, (user.id, user.username, user.first_name, datetime.now(timezone.utc).isoformat()))

def is_premium(user_id):
    with connect() as db:
        row = db.execute("SELECT premium_until FROM users WHERE user_id=?", (user_id,)).fetchone()
    if not row or not row["premium_until"]:
        return False
    try:
        return datetime.fromisoformat(row["premium_until"]) > datetime.now(timezone.utc)
    except ValueError:
        return False

def grant_premium(user_id, days):
    until = datetime.now(timezone.utc).timestamp() + days * 86400
    expiry = datetime.fromtimestamp(until, timezone.utc).isoformat()
    with connect() as db:
        db.execute("UPDATE users SET premium_until=? WHERE user_id=?", (expiry, user_id))

def daily_jobs(user_id):
    with connect() as db:
        return db.execute(
            "SELECT COUNT(*) AS n FROM jobs WHERE user_id=? AND day=?",
            (user_id, date.today().isoformat())
        ).fetchone()["n"]

def record_job(user_id, operation):
    with connect() as db:
        db.execute("INSERT INTO jobs(user_id,day,operation,created_at) VALUES(?,?,?,?)",
                   (user_id, date.today().isoformat(), operation,
                    datetime.now(timezone.utc).isoformat()))

def stats():
    with connect() as db:
        users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        premium = db.execute("SELECT COUNT(*) FROM users WHERE premium_until IS NOT NULL").fetchone()[0]
        jobs = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    return users, premium, jobs
