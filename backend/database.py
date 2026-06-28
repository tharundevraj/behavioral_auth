"""
database.py
-----------
Database abstraction layer.

The system uses PostgreSQL when DATABASE_URL is provided (production /
configurable deployment) and falls back to a lightweight SQLite database
for fully offline / local development. All public functions return
JSON-friendly dicts so the Flask routes can serialize them directly.
"""

import os
import json
import datetime as dt
from contextlib import contextmanager

# ---------------------------------------------------------------------------
# Engine selection
# ---------------------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///behavioral_auth.db")

USE_POSTGRES = DATABASE_URL.startswith("postgres")

if USE_POSTGRES:
    import psycopg2
    import psycopg2.extras
else:
    import sqlite3


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    username        TEXT UNIQUE NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    password_hash   TEXT NOT NULL,
    is_admin        BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS behavioral_profiles (
    id                  SERIAL PRIMARY KEY,
    user_id             INTEGER REFERENCES users(id) ON DELETE CASCADE,
    avg_dwell_time      REAL,
    avg_flight_time     REAL,
    avg_typing_speed    REAL,
    avg_key_hold_time   REAL,
    avg_typing_rhythm   REAL,
    avg_mouse_speed     REAL,
    avg_mouse_accel     REAL,
    avg_click_freq      REAL,
    avg_scroll_freq     REAL,
    avg_movement_pat    REAL,
    samples             INTEGER DEFAULT 0,
    updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS behavioral_logs (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id) ON DELETE CASCADE,
    session_id      TEXT,
    dwell_time      REAL,
    flight_time     REAL,
    typing_speed    REAL,
    key_hold_time   REAL,
    typing_rhythm   REAL,
    mouse_speed     REAL,
    mouse_accel     REAL,
    click_freq      REAL,
    scroll_freq     REAL,
    movement_pat    REAL,
    timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS authentication_logs (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id) ON DELETE CASCADE,
    session_id      TEXT,
    event_type      TEXT,    -- login / continuous / logout
    confidence      REAL,
    trust_score     REAL,
    risk_score      INTEGER,
    status          TEXT,    -- success / failure / warning
    ip_address      TEXT,
    details         TEXT,
    timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS risk_events (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id) ON DELETE CASCADE,
    session_id      TEXT,
    risk_score      INTEGER,
    risk_level      TEXT,
    reason          TEXT,
    action_taken    TEXT,
    timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS active_sessions (
    session_id      TEXT PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id) ON DELETE CASCADE,
    started_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    trust_score     REAL DEFAULT 100.0,
    status          TEXT DEFAULT 'active'
);
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _adapt(sql: str) -> str:
    """Translate generic SQL into SQLite syntax if needed."""
    if USE_POSTGRES:
        return sql
    return sql.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT") \
              .replace("TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
                       "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")


def get_connection():
    if USE_POSTGRES:
        conn = psycopg2.connect(DATABASE_URL)
    else:
        conn = sqlite3.connect("behavioral_auth.db")
        conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def cursor(commit: bool = False):
    conn = get_connection()
    try:
        if USE_POSTGRES:
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        else:
            cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def init_db():
    """Initialise database schema. Safe to call repeatedly."""
    with cursor(commit=True) as cur:
        for stmt in SCHEMA_SQL.strip().split(";"):
            stmt = stmt.strip()
            if stmt:
                cur.execute(_adapt(stmt))
    print("[DB] Schema initialised")


# ---------------------------------------------------------------------------
# User / Profile / Log helpers
# ---------------------------------------------------------------------------
def create_user(username: str, email: str, password_hash: str, is_admin: bool = False) -> int:
    with cursor(commit=True) as cur:
        if USE_POSTGRES:
            cur.execute(
                "INSERT INTO users (username, email, password_hash, is_admin) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (username, email, password_hash, is_admin),
            )
            return cur.fetchone()["id"]
        else:
            cur.execute(
                "INSERT INTO users (username, email, password_hash, is_admin) "
                "VALUES (?, ?, ?, ?)",
                (username, email, password_hash, int(is_admin)),
            )
            return cur.lastrowid


def get_user_by_username(username: str):
    with cursor() as cur:
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        return cur.fetchone()


def get_user_by_id(user_id: int):
    with cursor() as cur:
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return cur.fetchone()


def save_behavioral_profile(user_id: int, features: dict):
    with cursor(commit=True) as cur:
        cur.execute("DELETE FROM behavioral_profiles WHERE user_id = ?", (user_id,))
        cur.execute(
            """INSERT INTO behavioral_profiles
               (user_id, avg_dwell_time, avg_flight_time, avg_typing_speed,
                avg_key_hold_time, avg_typing_rhythm, avg_mouse_speed,
                avg_mouse_accel, avg_click_freq, avg_scroll_freq,
                avg_movement_pat, samples)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                user_id,
                features.get("dwell_time"),
                features.get("flight_time"),
                features.get("typing_speed"),
                features.get("key_hold_time"),
                features.get("typing_rhythm"),
                features.get("mouse_speed"),
                features.get("mouse_acceleration"),
                features.get("click_frequency"),
                features.get("scroll_frequency"),
                features.get("movement_pattern"),
                features.get("samples", 1),
            ),
        )


def get_behavioral_profile(user_id: int):
    with cursor() as cur:
        cur.execute("SELECT * FROM behavioral_profiles WHERE user_id = ?", (user_id,))
        return cur.fetchone()


def log_behavior(user_id: int, session_id: str, features: dict):
    with cursor(commit=True) as cur:
        cur.execute(
            """INSERT INTO behavioral_logs
               (user_id, session_id, dwell_time, flight_time, typing_speed,
                key_hold_time, typing_rhythm, mouse_speed, mouse_accel,
                click_freq, scroll_freq, movement_pat)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                user_id, session_id,
                features.get("dwell_time"),
                features.get("flight_time"),
                features.get("typing_speed"),
                features.get("key_hold_time"),
                features.get("typing_rhythm"),
                features.get("mouse_speed"),
                features.get("mouse_acceleration"),
                features.get("click_frequency"),
                features.get("scroll_frequency"),
                features.get("movement_pattern"),
            ),
        )


def log_authentication(user_id, session_id, event_type, confidence, trust_score,
                       risk_score, status, ip_address=None, details=None):
    with cursor(commit=True) as cur:
        cur.execute(
            """INSERT INTO authentication_logs
               (user_id, session_id, event_type, confidence, trust_score,
                risk_score, status, ip_address, details)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                user_id, session_id, event_type, confidence, trust_score,
                risk_score, status, ip_address,
                json.dumps(details) if details else None,
            ),
        )


def log_risk_event(user_id, session_id, risk_score, risk_level, reason, action_taken):
    with cursor(commit=True) as cur:
        cur.execute(
            """INSERT INTO risk_events
               (user_id, session_id, risk_score, risk_level, reason, action_taken)
               VALUES (?,?,?,?,?,?)""",
            (user_id, session_id, risk_score, risk_level, reason, action_taken),
        )


def start_session(session_id: str, user_id: int):
    with cursor(commit=True) as cur:
        cur.execute(
            """INSERT INTO active_sessions (session_id, user_id)
               VALUES (?, ?)
               ON CONFLICT (session_id) DO UPDATE
               SET last_seen = CURRENT_TIMESTAMP""",
            (session_id, user_id),
        )


def update_session_trust(session_id: str, trust_score: float, status: str = "active"):
    with cursor(commit=True) as cur:
        cur.execute(
            """UPDATE active_sessions
               SET trust_score = ?, status = ?, last_seen = CURRENT_TIMESTAMP
               WHERE session_id = ?""",
            (trust_score, status, session_id),
        )


def end_session(session_id: str):
    with cursor(commit=True) as cur:
        cur.execute(
            "UPDATE active_sessions SET status = 'closed' WHERE session_id = ?",
            (session_id,),
        )


def get_active_sessions():
    with cursor() as cur:
        cur.execute(
            """SELECT s.session_id, s.user_id, s.started_at, s.last_seen,
                      s.trust_score, s.status, u.username
               FROM active_sessions s
               JOIN users u ON u.id = s.user_id
               WHERE s.status = 'active'
               ORDER BY s.last_seen DESC"""
        )
        return cur.fetchall()


def get_recent_auth_logs(limit: int = 50):
    with cursor() as cur:
        cur.execute(
            """SELECT a.*, u.username
               FROM authentication_logs a
               LEFT JOIN users u ON u.id = a.user_id
               ORDER BY a.timestamp DESC
               LIMIT ?""",
            (limit,),
        )
        return cur.fetchall()


def get_recent_risk_events(limit: int = 20):
    with cursor() as cur:
        cur.execute(
            """SELECT r.*, u.username
               FROM risk_events r
               LEFT JOIN users u ON u.id = r.user_id
               ORDER BY r.timestamp DESC
               LIMIT ?""",
            (limit,),
        )
        return cur.fetchall()


def get_login_stats():
    """Return aggregate metrics used by the admin dashboard."""
    with cursor() as cur:
        cur.execute("SELECT COUNT(*) AS c FROM users")
        total_users = cur.fetchone()["c"]

        cur.execute("SELECT COUNT(*) AS c FROM active_sessions WHERE status='active'")
        active_sessions = cur.fetchone()["c"]

        cur.execute(
            """SELECT COUNT(*) AS c FROM authentication_logs
               WHERE status = 'success' AND event_type = 'login'"""
        )
        successful_logins = cur.fetchone()["c"]

        cur.execute(
            """SELECT COUNT(*) AS c FROM authentication_logs
               WHERE event_type = 'login'"""
        )
        total_logins = cur.fetchone()["c"]

        cur.execute("SELECT COUNT(*) AS c FROM risk_events WHERE risk_level = 'High'")
        high_risk_alerts = cur.fetchone()["c"]

        success_rate = (successful_logins / total_logins * 100) if total_logins else 0.0

        cur.execute(
            "SELECT AVG(confidence) AS avg_conf FROM authentication_logs "
            "WHERE event_type = 'login'"
        )
        avg_confidence = cur.fetchone()["avg_conf"] or 0.0

        return {
            "total_users":        total_users,
            "active_sessions":    active_sessions,
            "successful_logins":  successful_logins,
            "total_logins":       total_logins,
            "login_success_rate": round(success_rate, 2),
            "high_risk_alerts":   high_risk_alerts,
            "avg_confidence":     round(float(avg_confidence), 4),
        }


def get_user_history(user_id: int, limit: int = 20):
    with cursor() as cur:
        cur.execute(
            """SELECT event_type, confidence, trust_score, risk_score, status, timestamp
               FROM authentication_logs
               WHERE user_id = ?
               ORDER BY timestamp DESC
               LIMIT ?""",
            (user_id, limit),
        )
        return cur.fetchall()


if __name__ == "__main__":
    init_db()
    print("[DB] Initialised via direct invocation")