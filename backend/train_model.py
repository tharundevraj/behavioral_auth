"""
Machine Learning Training Pipeline
-----------------------------------
Trains a Random Forest classifier on the behavioral biometric dataset
and persists it to disk using joblib. The trained model is consumed by
the Flask backend at runtime for both login-time and continuous
authentication.

Run:
    python train_model.py
"""

import os
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATASET    = os.path.join(BASE_DIR, "..", "dataset", "behavioral_dataset.csv")
MODEL_DIR  = os.path.join(BASE_DIR, "models")
MODEL_PATH = os.path.join(MODEL_DIR, "random_forest.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")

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
# Pipeline
# ---------------------------------------------------------------------------
def load_data():
    print(f"[INFO] Loading dataset: {DATASET}")
    df = pd.read_csv(DATASET)
    print(f"[INFO] Shape: {df.shape}")
    print(f"[INFO] Label distribution:\n{df['label'].value_counts()}")

    X = df[FEATURE_COLUMNS]
    y = df["label"]
    return X, y


def split_data(X, y):
    return train_test_split(
        X, y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )


def train(X_train, y_train):
    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=4,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        class_weight="balanced",
    )
    clf.fit(X_train, y_train)
    return clf


def evaluate(clf, X_test, y_test):
    y_pred = clf.predict(X_test)
    y_proba = clf.predict_proba(X_test)[:, 1]

    metrics = {
        "accuracy":  accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred),
        "recall":    recall_score(y_test, y_pred),
        "f1":        f1_score(y_test, y_pred),
        "cm":        confusion_matrix(y_test, y_pred).tolist(),
        "report":    classification_report(y_test, y_pred, output_dict=True),
        "proba":     y_proba,
    }

    print("\n=== Random Forest Evaluation ===")
    print(f"Accuracy : {metrics['accuracy']:.4f}")
    print(f"Precision: {metrics['precision']:.4f}")
    print(f"Recall   : {metrics['recall']:.4f}")
    print(f"F1-Score : {metrics['f1']:.4f}")
    print(f"Confusion Matrix: {metrics['cm']}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["Impostor", "Genuine"]))

    # Feature importance
    importances = sorted(
        zip(FEATURE_COLUMNS, clf.feature_importances_),
        key=lambda x: x[1], reverse=True,
    )
    print("\nFeature Importance:")
    for name, imp in importances:
        print(f"   {name:<22}: {imp:.4f}")

    return metrics


def save_artifacts(clf, metrics):
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(clf, MODEL_PATH)
    print(f"\n[OK] Model saved -> {MODEL_PATH}")

    # Lightweight metadata describing the model
    metadata = {
        "model_type":   "RandomForestClassifier",
        "n_estimators": clf.n_estimators,
        "max_depth":    clf.max_depth,
        "features":     FEATURE_COLUMNS,
        "metrics": {
            "accuracy":  metrics["accuracy"],
            "precision": metrics["precision"],
            "recall":    metrics["recall"],
            "f1":        metrics["f1"],
        },
    }
    meta_path = os.path.join(MODEL_DIR, "model_metadata.json")
    import json
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"[OK] Metadata saved -> {meta_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    if not os.path.exists(DATASET):
        print(f"[ERROR] Dataset not found: {DATASET}")
        print("Run: python dataset/generate_dataset.py first.")
        sys.exit(1)

    X, y = load_data()
    X_train, X_test, y_train, y_test = split_data(X, y)

    clf = train(X_train, y_train)
    metrics = evaluate(clf, X_test, y_test)
    save_artifacts(clf, metrics)

    print("\n[OK] Training pipeline complete.")


if __name__ == "__main__":
    main()