"""
app.py
------
Main Flask application for the Behavioral Biometric Authentication System.

Endpoints
---------
POST /register                 Register user + store behavioral profile
POST /login                    Password + login-time behavioral auth
POST /behavioral-auth          Verify behavioral data only
POST /continuous-auth          Continuous (every 20s) behavioral check
GET  /risk-score               Compute risk score from stored session
GET  /dashboard                Admin/user dashboard aggregates
GET  /logs                     Authentication & risk logs

Authentication is performed using JWT bearer tokens issued by /login.
"""

import os
import uuid
import datetime as dt

from flask import Flask, request, jsonify
from flask_cors import CORS

import database as db
import auth
import behavioral_auth
import risk_engine


# ---------------------------------------------------------------------------
# App configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)

app.config["JWT_SECRET"]    = os.environ.get("JWT_SECRET", "behavioral-biometric-secret")
app.config["CONF_THRESHOLD"] = float(os.environ.get("CONF_THRESHOLD", "0.65"))

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
db.init_db()
behavioral_auth.load_model()


def _ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")


# ===========================================================================
# POST /register
# ===========================================================================
@app.route("/register", methods=["POST"])
def register():
    payload = request.get_json() or {}
    username = (payload.get("username") or "").strip()
    email    = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    features = payload.get("features") or {}

    if not username or not email or not password:
        return jsonify({"error": "username, email and password are required"}), 400

    if db.get_user_by_username(username):
        return jsonify({"error": "Username already exists"}), 409

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    if not features:
        return jsonify({"error": "Behavioral features required to build baseline"}), 400

    user_id = db.create_user(
        username=username,
        email=email,
        password_hash=auth.hash_password(password),
    )

    features_with_meta = dict(features)
    features_with_meta["samples"] = 1
    db.save_behavioral_profile(user_id, features_with_meta)

    db.log_authentication(
        user_id=user_id,
        session_id="-",
        event_type="register",
        confidence=1.0,
        trust_score=100.0,
        risk_score=0,
        status="success",
        ip_address=_ip(),
        details={"message": "User registered and baseline established"},
    )

    token = auth.create_token(user_id, username)

    return jsonify({
        "message":     "Registration successful",
        "user_id":     user_id,
        "token":       token,
        "username":    username,
    }), 201


# ===========================================================================
# POST /login
# ===========================================================================
@app.route("/login", methods=["POST"])
def login():
    payload = request.get_json() or {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    features = payload.get("features") or {}

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    user = db.get_user_by_username(username)
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    user_id = user["id"]

    # --- Password verification -------------------------------------------
    if not auth.verify_password(password, user["password_hash"]):
        db.log_authentication(
            user_id=user_id, session_id="-",
            event_type="login", confidence=0.0, trust_score=0.0,
            risk_score=100, status="failure", ip_address=_ip(),
            details={"reason": "Invalid password"},
        )
        return jsonify({"error": "Invalid credentials"}), 401

    # --- Behavioral verification ----------------------------------------
    confidence = 0.0
    profile = db.get_behavioral_profile(user_id)
    if features and behavioral_auth.get_model() is not None:
        prediction = behavioral_auth.predict(features)
        confidence = prediction["confidence"]
        similarity = behavioral_auth.similarity_with_profile(features, profile or {})
    else:
        # If no behavioral data was sent, default to low confidence
        similarity = 0.5

    risk = risk_engine.compute_risk(confidence, similarity, features)
    trust = risk_engine.trust_from_confidence(confidence)

    # Allow login if confidence > threshold AND risk is not High
    print("================================")
    print("CONFIDENCE =", confidence)
    print("SIMILARITY =", similarity)
    print("RISK =", risk["score"])
    print("LEVEL =", risk["level"])
    print("ALLOWED =", risk["score"] <= 70)
    print("================================")
    allowed = risk["score"] <= 70

    session_id = str(uuid.uuid4())
    db.log_behavior(user_id, session_id, features) if features else None

    if not allowed:
        db.log_authentication(
            user_id=user_id, session_id=session_id,
            event_type="login", confidence=confidence,
            trust_score=trust, risk_score=risk["score"],
            status="failure", ip_address=_ip(),
            details={"reason": "Behavioral mismatch", "risk_level": risk["level"]},
        )
        if risk["level"] == "High":
            db.log_risk_event(user_id, session_id, risk["score"], risk["level"],
                              "Suspicious login behavior", "login_denied")
        return jsonify({
            "error":       "Behavioral authentication failed",
            "confidence":  confidence,
            "risk_score":  risk["score"],
            "risk_level":  risk["level"],
            "reasons":     risk["reasons"],
        }), 403

    # --- Success path -----------------------------------------------------
    db.start_session(session_id, user_id)
    db.update_session_trust(session_id, trust)
    db.log_authentication(
        user_id=user_id, session_id=session_id,
        event_type="login", confidence=confidence,
        trust_score=trust, risk_score=risk["score"],
        status="success", ip_address=_ip(),
        details={"risk_level": risk["level"]},
    )

    token = auth.create_token(user_id, username, is_admin=bool(user["is_admin"]))

    return jsonify({
        "message":     "Login successful",
        "token":       token,
        "session_id":  session_id,
        "username":    username,
        "is_admin":    bool(user["is_admin"]),
        "confidence":  confidence,
        "trust_score": trust,
        "risk_score":  risk["score"],
        "risk_level":  risk["level"],
    })


# ===========================================================================
# POST /behavioral-auth  (login-time behavioral verification)
# ===========================================================================
@app.route("/behavioral-auth", methods=["POST"])
@auth.token_required
def behavioral_auth_endpoint():
    user_id = request.user["user_id"]
    payload = request.get_json() or {}
    features = payload.get("features") or {}

    if not features:
        return jsonify({"error": "features required"}), 400

    profile = db.get_behavioral_profile(user_id)
    prediction = behavioral_auth.predict(features)
    similarity = behavioral_auth.similarity_with_profile(features, profile or {})
    risk = risk_engine.compute_risk(prediction["confidence"], similarity, features)
    trust = risk_engine.trust_from_confidence(prediction["confidence"])

    db.log_behavior(user_id, "-", features)
    db.log_authentication(
        user_id=user_id, session_id="-",
        event_type="behavioral_auth", confidence=prediction["confidence"],
        trust_score=trust, risk_score=risk["score"],
        status="success" if prediction["is_genuine"] else "failure",
        ip_address=_ip(),
        details={"risk_level": risk["level"], "similarity": similarity},
    )

    return jsonify({
        "is_genuine":  prediction["is_genuine"],
        "confidence":  prediction["confidence"],
        "similarity":  similarity,
        "trust_score": trust,
        "risk_score":  risk["score"],
        "risk_level":  risk["level"],
        "reasons":     risk["reasons"],
    })


# ===========================================================================
# POST /continuous-auth   (called every 20 seconds by the frontend)
# ===========================================================================
@app.route("/continuous-auth", methods=["POST"])
@auth.token_required
def continuous_auth():
    user_id = request.user["user_id"]
    payload = request.get_json() or {}
    session_id = payload.get("session_id")
    features = payload.get("features") or {}

    if not session_id:
        return jsonify({"error": "session_id required"}), 400
    if not features:
        return jsonify({"error": "features required"}), 400

    profile = db.get_behavioral_profile(user_id)
    prediction = behavioral_auth.predict(features)
    similarity = behavioral_auth.similarity_with_profile(features, profile or {})
    risk = risk_engine.compute_risk(prediction["confidence"], similarity, features)
    print("MOUSE SPEED =", features.get("mouse_speed"))
    print("RISK SCORE =", risk["score"])
    trust = risk_engine.trust_from_confidence(prediction["confidence"])

    db.log_behavior(user_id, session_id, features)
    db.update_session_trust(session_id, trust)
    db.log_authentication(
        user_id=user_id, session_id=session_id,
        event_type="continuous", confidence=prediction["confidence"],
        trust_score=trust, risk_score=risk["score"],
        status="success" if prediction["is_genuine"] else "warning",
        ip_address=_ip(),
        details={"risk_level": risk["level"], "similarity": similarity},
    )

    force_logout = risk_engine.should_force_logout(risk["score"])
    if force_logout:
        db.log_risk_event(user_id, session_id, risk["score"], risk["level"],
                          "High risk detected during continuous monitoring",
                          "force_logout")
        db.end_session(session_id)

    return jsonify({
        "is_genuine":    prediction["is_genuine"],
        "confidence":    prediction["confidence"],
        "similarity":    similarity,
        "trust_score":   trust,
        "risk_score":    risk["score"],
        "risk_level":    risk["level"],
        "force_logout":  force_logout,
        "reasons":       risk["reasons"],
        "timestamp":     dt.datetime.utcnow().isoformat(),
    })


# ===========================================================================
# GET /risk-score
# ===========================================================================
@app.route("/risk-score", methods=["GET"])
@auth.token_required
def get_risk_score():
    user_id = request.user["user_id"]
    profile = db.get_behavioral_profile(user_id)
    recent = db.get_user_history(user_id, limit=5)

    if not recent:
        return jsonify({"risk_score": 0, "risk_level": "Low", "reasons": ["No data"]})

    avg_risk = sum(r["risk_score"] or 0 for r in recent) / len(recent)
    avg_conf = sum(r["confidence"] or 0 for r in recent) / len(recent)
    risk = risk_engine.compute_risk(avg_conf, 0.7, None)
    risk["score"] = int(round(avg_risk or risk["score"]))

    if risk["score"] <= 30:
        risk["level"] = "Low"
    elif risk["score"] <= 70:
        risk["level"] = "Medium"
    else:
        risk["level"] = "High"

    return jsonify(risk)


# ===========================================================================
# GET /dashboard
# ===========================================================================
@app.route("/dashboard", methods=["GET"])
@auth.token_required
def dashboard():
    is_admin = request.user.get("is_admin")
    user_id  = request.user["user_id"]

    if is_admin:
        stats = db.get_login_stats()
        sessions = db.get_active_sessions()
        risk_events = db.get_recent_risk_events(limit=10)
        return jsonify({
            "view":          "admin",
            "stats":         stats,
            "active_sessions": [dict(s) for s in sessions],
            "recent_risk_events": [dict(r) for r in risk_events],
        })

    # Regular user view
    profile = db.get_behavioral_profile(user_id)
    history = db.get_user_history(user_id, limit=10)
    sessions = [dict(s) for s in db.get_active_sessions() if s["user_id"] == user_id]

    avg_conf = sum(h["confidence"] or 0 for h in history) / len(history) if history else 0
    avg_risk = sum(h["risk_score"] or 0 for h in history) / len(history) if history else 0
    trust = risk_engine.trust_from_confidence(avg_conf)

    return jsonify({
        "view":          "user",
        "profile":       dict(profile) if profile else {},
        "history":       [dict(h) for h in history],
        "active_sessions": sessions,
        "trust_score":   trust,
        "avg_risk":      int(round(avg_risk)),
    })


# ===========================================================================
# GET /logs
# ===========================================================================
@app.route("/logs", methods=["GET"])
@auth.token_required
def logs():
    is_admin = request.user.get("is_admin")
    user_id  = request.user["user_id"]
    limit    = int(request.args.get("limit", 50))

    if is_admin:
        auth_logs = db.get_recent_auth_logs(limit=limit)
        risk_events = db.get_recent_risk_events(limit=limit)
        return jsonify({
            "authentication_logs": [dict(l) for l in auth_logs],
            "risk_events":         [dict(r) for r in risk_events],
        })

    history = db.get_user_history(user_id, limit=limit)
    return jsonify({
        "authentication_logs": [dict(h) for h in history],
    })


# ===========================================================================
# POST /logout
# ===========================================================================
@app.route("/logout", methods=["POST"])
@auth.token_required
def logout():
    payload = request.get_json() or {}
    session_id = payload.get("session_id")
    if session_id:
        db.end_session(session_id)
    return jsonify({"message": "Session ended"})


# ===========================================================================
# Health check
# ===========================================================================
@app.route("/health", methods=["GET"])
def health():
    model_ok = behavioral_auth.get_model() is not None
    return jsonify({
        "status":      "ok",
        "model_ready": model_ok,
        "timestamp":   dt.datetime.utcnow().isoformat(),
    })


# ===========================================================================
# Main
# ===========================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Behavioral Biometric Authentication API")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)