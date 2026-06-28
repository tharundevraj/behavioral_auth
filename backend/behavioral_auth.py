"""
behavioral_auth.py
------------------
Loads the trained Random Forest model and exposes helpers for:

  * predicting genuine vs impostor from a feature vector
  * computing similarity between a live feature vector and a stored profile
  * building / updating per-user behavioral baselines

The model is loaded once at import time. If it is missing, a helpful
error message is logged and predictions become unavailable.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH  = os.path.join(BASE_DIR, "models", "random_forest.pkl")
META_PATH   = os.path.join(BASE_DIR, "models", "model_metadata.json")

FEATURE_COLUMNS = [
    "dwell_time",
    "flight_time",
    "typing_speed",
    "key_hold_time",
    "typing_rhythm",
    "mouse_speed",
    "mouse_acceleration",
    "click_frequency",
    "scroll_frequency",
    "movement_pattern",
]


# ---------------------------------------------------------------------------
# Model loading
# ---------------------------------------------------------------------------
_MODEL = None
_META  = {}


def load_model():
    global _MODEL, _META
    if _MODEL is not None:
        return _MODEL

    if not os.path.exists(MODEL_PATH):
        print(f"[WARN] Model not found at {MODEL_PATH}")
        print("       Run: python backend/train_model.py first.")
        return None

    _MODEL = joblib.load(MODEL_PATH)
    if os.path.exists(META_PATH):
        with open(META_PATH) as f:
            _META = json.load(f)
    print(f"[OK] Model loaded from {MODEL_PATH}")
    return _MODEL


def get_model():
    return _MODEL or load_model()


def get_metadata():
    if not _META:
        load_model()
    return _META


# ---------------------------------------------------------------------------
# Prediction utilities
# ---------------------------------------------------------------------------
def _to_dataframe(features: dict) -> pd.DataFrame:
    """Convert an ordered feature dict into a DataFrame with the same
    column names used during training (suppresses sklearn warnings)."""
    row = {col: float(features.get(col, 0.0)) for col in FEATURE_COLUMNS}
    return pd.DataFrame([row], columns=FEATURE_COLUMNS)


def _to_array(features: dict) -> np.ndarray:
    """Convert an ordered feature dict into a numpy array of shape (1, 10)."""
    return _to_dataframe(features).values


def _safe_get(row, key, default=None):
    """Cross-dialect row accessor: sqlite3.Row has no .get(), RealDictCursor does."""
    if row is None:
        return default
    if hasattr(row, "get"):
        try:
            v = row.get(key, default)
            return v if v is not None else default
        except Exception:
            pass
    try:
        return row[key]
    except (KeyError, IndexError):
        return default


def predict(features: dict) -> dict:
    """Predict genuine/impostor plus confidence (0-1)."""
    model = get_model()
    if model is None:
        return {
            "label":       "unknown",
            "is_genuine":  False,
            "confidence":  0.0,
            "raw_score":   0.0,
            "model_ready": False,
        }

    X = _to_dataframe(features)
    proba = model.predict_proba(X)[0]
    genuine_score = float(proba[1])     # probability of label=1
    predicted_label = int(model.predict(X)[0])

    return {
        "label":       "genuine" if predicted_label == 1 else "impostor",
        "is_genuine":  predicted_label == 1,
        "confidence":  round(genuine_score, 4),
        "raw_score":   round(genuine_score, 4),
        "model_ready": True,
    }


def similarity_with_profile(live_features: dict, profile) -> float:
    """
    Compute a normalised similarity score (0-1) between a live feature
    vector and the stored user profile. Uses average absolute
    percentage deviation across all 10 features.
    """
    if not profile:
        return 0.0

    diffs = []
    for col in FEATURE_COLUMNS:
        live = float(live_features.get(col, 0.0))
        stored = float(_safe_get(profile, f"avg_{col}", 0.0) or 0.0)
        if stored == 0:
            continue
        diffs.append(abs(live - stored) / stored)

    if not diffs:
        return 0.0

    avg_deviation = sum(diffs) / len(diffs)
    # Map deviation (typically 0.0 - 0.5) to similarity (0-1)
    similarity = max(0.0, 1.0 - avg_deviation)
    return round(similarity, 4)


def build_profile(existing_profile, new_features: dict, alpha: float = 0.3) -> dict:
    """
    Build/update a per-user profile using an exponential moving average.

    new_profile = alpha * new_features + (1 - alpha) * existing_profile
    """
    merged = {}
    for col in FEATURE_COLUMNS:
        new_val = float(new_features.get(col, 0.0))
        old_val = _safe_get(existing_profile, f"avg_{col}") if existing_profile else None
        if old_val is not None and float(old_val) != 0.0:
            merged[col] = round(alpha * new_val + (1 - alpha) * float(old_val), 4)
        else:
            merged[col] = round(new_val, 4)
    return merged


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    model = load_model()
    if model:
        sample = {col: 100.0 for col in FEATURE_COLUMNS}
        print(predict(sample))