"""
Behavioral Biometric Dataset Generator
---------------------------------------
Generates a synthetic dataset of keystroke and mouse dynamics features
for genuine and impostor users. The dataset is used to train the
Random Forest classifier for behavioral biometric authentication.

Output columns:
    user_id, dwell_time, flight_time, typing_speed,
    key_hold_time, typing_rhythm,
    mouse_speed, mouse_acceleration, click_frequency,
    scroll_frequency, movement_pattern, label
"""

import os
import csv
import math
import random

random.seed(42)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
NUM_USERS = 50
SAMPLES_PER_USER = 100          # 50 genuine + 50 impostor per user
GENUINE_PER_USER = 50
IMPOSTOR_PER_USER = 50

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "behavioral_dataset.csv")


# ---------------------------------------------------------------------------
# Helper functions - generate per-user baselines
# ---------------------------------------------------------------------------
def user_baseline(uid: int) -> dict:
    """Random but stable baseline pattern per user."""
    return {
        "dwell_time":       random.uniform(80, 180),    # ms
        "flight_time":      random.uniform(50, 250),    # ms
        "typing_speed":     random.uniform(2.0, 8.0),   # chars/sec
        "key_hold_time":    random.uniform(70, 170),    # ms
        "typing_rhythm":    random.uniform(0.6, 1.2),   # rhythm score
        "mouse_speed":      random.uniform(200, 800),   # px/sec
        "mouse_acceleration": random.uniform(0.5, 2.5), # unitless
        "click_frequency":  random.uniform(0.2, 1.5),   # clicks/sec
        "scroll_frequency": random.uniform(0.1, 1.2),   # scrolls/sec
        "movement_pattern": random.uniform(0.4, 0.9),   # 0-1 score
    }


def sample_around(value: float, jitter_pct: float = 0.10) -> float:
    """Sample around a baseline value with +/- jitter."""
    jitter = value * jitter_pct
    return max(0.01, value + random.uniform(-jitter, jitter))


def random_user_baseline() -> dict:
    """A completely random baseline for an impostor attempt."""
    return user_baseline(random.randint(0, 99999))


# ---------------------------------------------------------------------------
# CSV writer
# ---------------------------------------------------------------------------
def write_csv(rows, path: str):
    fieldnames = [
        "user_id", "dwell_time", "flight_time", "typing_speed",
        "key_hold_time", "typing_rhythm",
        "mouse_speed", "mouse_acceleration", "click_frequency",
        "scroll_frequency", "movement_pattern", "label",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    rows = []

    for uid in range(1, NUM_USERS + 1):
        baseline = user_baseline(uid)

        # Genuine samples (small jitter)
        for _ in range(GENUINE_PER_USER):
            rows.append({
                "user_id":            uid,
                "dwell_time":         round(sample_around(baseline["dwell_time"], 0.08), 2),
                "flight_time":        round(sample_around(baseline["flight_time"], 0.08), 2),
                "typing_speed":       round(sample_around(baseline["typing_speed"], 0.10), 2),
                "key_hold_time":      round(sample_around(baseline["key_hold_time"], 0.08), 2),
                "typing_rhythm":      round(sample_around(baseline["typing_rhythm"], 0.07), 2),
                "mouse_speed":        round(sample_around(baseline["mouse_speed"], 0.10), 2),
                "mouse_acceleration": round(sample_around(baseline["mouse_acceleration"], 0.10), 2),
                "click_frequency":    round(sample_around(baseline["click_frequency"], 0.15), 2),
                "scroll_frequency":   round(sample_around(baseline["scroll_frequency"], 0.15), 2),
                "movement_pattern":   round(sample_around(baseline["movement_pattern"], 0.10), 2),
                "label":              1,  # genuine
            })

        # Impostor samples (random unrelated baselines)
        for _ in range(IMPOSTOR_PER_USER):
            fake = random_user_baseline()
            rows.append({
                "user_id":            uid,
                "dwell_time":         round(sample_around(fake["dwell_time"], 0.08), 2),
                "flight_time":        round(sample_around(fake["flight_time"], 0.08), 2),
                "typing_speed":       round(sample_around(fake["typing_speed"], 0.10), 2),
                "key_hold_time":      round(sample_around(fake["key_hold_time"], 0.08), 2),
                "typing_rhythm":      round(sample_around(fake["typing_rhythm"], 0.07), 2),
                "mouse_speed":        round(sample_around(fake["mouse_speed"], 0.10), 2),
                "mouse_acceleration": round(sample_around(fake["mouse_acceleration"], 0.10), 2),
                "click_frequency":    round(sample_around(fake["click_frequency"], 0.15), 2),
                "scroll_frequency":   round(sample_around(fake["scroll_frequency"], 0.15), 2),
                "movement_pattern":   round(sample_around(fake["movement_pattern"], 0.10), 2),
                "label":              0,  # impostor
            })

    write_csv(rows, OUTPUT_FILE)
    print(f"[OK] Generated {len(rows)} rows -> {OUTPUT_FILE}")


if __name__ == "__main__":
    main()