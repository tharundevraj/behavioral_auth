-- =====================================================================
-- Behavioral Biometric Authentication System
-- PostgreSQL Schema
-- =====================================================================
-- Drop in correct order to handle FK dependencies
DROP TABLE IF EXISTS risk_events CASCADE;
DROP TABLE IF EXISTS authentication_logs CASCADE;
DROP TABLE IF EXISTS behavioral_logs CASCADE;
DROP TABLE IF EXISTS active_sessions CASCADE;
DROP TABLE IF EXISTS behavioral_profiles CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- ---------------------------------------------------------------------
-- users : account records
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    username        TEXT UNIQUE NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    password_hash   TEXT NOT NULL,                       -- bcrypt hash
    is_admin        BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_username ON users(username);

-- ---------------------------------------------------------------------
-- behavioral_profiles : per-user feature baseline (averaged)
-- ---------------------------------------------------------------------
CREATE TABLE behavioral_profiles (
    id                  SERIAL PRIMARY KEY,
    user_id             INTEGER NOT NULL UNIQUE
                        REFERENCES users(id) ON DELETE CASCADE,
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

-- ---------------------------------------------------------------------
-- behavioral_logs : raw feature vectors per session / event
-- ---------------------------------------------------------------------
CREATE TABLE behavioral_logs (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL
                    REFERENCES users(id) ON DELETE CASCADE,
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

CREATE INDEX idx_behavioral_logs_user      ON behavioral_logs(user_id);
CREATE INDEX idx_behavioral_logs_session  ON behavioral_logs(session_id);
CREATE INDEX idx_behavioral_logs_time     ON behavioral_logs(timestamp DESC);

-- ---------------------------------------------------------------------
-- authentication_logs : every auth event (login / continuous / logout)
-- ---------------------------------------------------------------------
CREATE TABLE authentication_logs (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL
                    REFERENCES users(id) ON DELETE CASCADE,
    session_id      TEXT,
    event_type      TEXT NOT NULL,         -- login / continuous / logout / behavioral_auth
    confidence      REAL,                  -- 0-1 ML confidence
    trust_score     REAL,                  -- 0-100
    risk_score      INTEGER,               -- 0-100
    status          TEXT,                  -- success / failure / warning
    ip_address      TEXT,
    details         JSONB,
    timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_authlogs_user   ON authentication_logs(user_id);
CREATE INDEX idx_authlogs_time   ON authentication_logs(timestamp DESC);
CREATE INDEX idx_authlogs_status ON authentication_logs(status);

-- ---------------------------------------------------------------------
-- risk_events : audit trail for elevated risk
-- ---------------------------------------------------------------------
CREATE TABLE risk_events (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL
                    REFERENCES users(id) ON DELETE CASCADE,
    session_id      TEXT,
    risk_score      INTEGER,
    risk_level      TEXT,                  -- Low / Medium / High
    reason          TEXT,
    action_taken    TEXT,                  -- login_denied / force_logout / monitored
    timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_risk_events_level ON risk_events(risk_level);
CREATE INDEX idx_risk_events_time  ON risk_events(timestamp DESC);

-- ---------------------------------------------------------------------
-- active_sessions : currently authenticated sessions
-- ---------------------------------------------------------------------
CREATE TABLE active_sessions (
    session_id      TEXT PRIMARY KEY,
    user_id         INTEGER NOT NULL
                    REFERENCES users(id) ON DELETE CASCADE,
    started_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    trust_score     REAL DEFAULT 100.0,
    status          TEXT DEFAULT 'active'  -- active / closed / expired
);

CREATE INDEX idx_active_sessions_user   ON active_sessions(user_id);
CREATE INDEX idx_active_sessions_status ON active_sessions(status);

-- =====================================================================
-- Bootstrap admin user
-- =====================================================================
-- Password 'admin123' hashed with bcrypt (cost 12). Change after first login.
-- INSERT INTO users (username, email, password_hash, is_admin)
-- VALUES ('admin', 'admin@example.com',
--         '$2b$12$abcdefghijklmnopqrstuuO0nUa5bPYh6G4kN8gF1k9WcJjqLk1M6', TRUE);
-- =====================================================================