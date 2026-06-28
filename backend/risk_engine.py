"""
risk_engine.py
---------------
Risk score calculation.

The score combines:
  * ML confidence (lower confidence = higher risk)
  * Similarity to the stored behavioral profile
  * Anomalous activity heuristics (very fast / very slow typing, etc.)

Score bands:
  0-30   Low Risk
  31-70  Medium Risk
  71-100 High Risk
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
LOW_THRESHOLD    = 30
MEDIUM_THRESHOLD = 70


def compute_risk(confidence: float, similarity: float, features: dict = None) -> dict:
    """
    Returns a dict with `score`, `level`, and `reasons`.

    Args:
        confidence : ML confidence that the user is genuine (0-1)
        similarity : similarity to the stored profile (0-1)
        features   : raw feature dict used for heuristic checks
    """
    reasons = []

    # ML confidence component (40%)
    ml_component = (1 - confidence) * 100 * 0.40

    # Profile similarity component (40%)
    sim_component = (1 - similarity) * 100 * 0.40

    # Heuristic anomalies (20%)
    heuristic_component = 0.0
    if features:
        dwell = features.get("dwell_time", 0)
        flight = features.get("flight_time", 0)
        typing_speed = features.get("typing_speed", 0)
        mouse_speed = features.get("mouse_speed", 0)
        click_freq = features.get("click_frequency", 0)

        # Extreme dwell/flight
        if dwell < 30 or dwell > 300:
            heuristic_component += 5
            reasons.append("Anomalous key hold time")

        if flight < 20 or flight > 400:
            heuristic_component += 5
            reasons.append("Anomalous flight time")

        # Implausibly fast / slow typing
        if typing_speed > 60:
            heuristic_component += 4
            reasons.append("Typing speed unusually fast")
        elif typing_speed < 0.5:
            heuristic_component += 4
            reasons.append("Typing speed unusually slow")

        # Mouse behaviour
        if mouse_speed > 250:
            heuristic_component += 40
            reasons.append("Mouse speed unusually high")
        if click_freq > 20:
            heuristic_component += 3
            reasons.append("Click frequency unusually high")

    score = ml_component + sim_component + heuristic_component
    score = int(round(min(100, max(0, score))))

    if score <= LOW_THRESHOLD:
        level = "Low"
    elif score <= MEDIUM_THRESHOLD:
        level = "Medium"
    else:
        level = "High"

    if not reasons:
        reasons.append("Behavior consistent with stored profile")

    return {
        "score":   score,
        "level":   level,
        "reasons": reasons,
    }


def trust_from_confidence(confidence: float) -> float:
    """Map ML confidence (0-1) to a 0-100 trust score."""
    return round(confidence * 100, 2)


def should_force_logout(risk_score: int) -> bool:
    return risk_score > 60