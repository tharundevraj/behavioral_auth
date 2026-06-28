"""
auth.py
-------
Password hashing utilities and JWT helpers used by the Flask app.

JWTs are signed with HS256 using the secret in the JWT_SECRET environment
variable. Tokens are issued with a 24h expiry by default.
"""

import os
import datetime as dt
from functools import wraps

import bcrypt
import jwt
from flask import request, jsonify


JWT_SECRET = os.environ.get("JWT_SECRET", "behavioral-biometric-secret-key-change-me")
JWT_ALGO   = "HS256"
JWT_EXP_HOURS = 24


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------
def create_token(user_id: int, username: str, is_admin: bool = False) -> str:
    payload = {
        "user_id":  user_id,
        "username": username,
        "is_admin": is_admin,
        "iat":      dt.datetime.utcnow(),
        "exp":      dt.datetime.utcnow() + dt.timedelta(hours=JWT_EXP_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])


def token_required(f):
    """Decorator that enforces a valid JWT on the wrapped route."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401

        token = auth_header.split(" ", 1)[1]
        try:
            payload = decode_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        request.user = payload
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    """Decorator that requires a valid admin JWT."""
    @wraps(f)
    @token_required
    def wrapper(*args, **kwargs):
        if not request.user.get("is_admin"):
            return jsonify({"error": "Admin privileges required"}), 403
        return f(*args, **kwargs)
    return wrapper