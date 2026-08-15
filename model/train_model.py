import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "model"
MODEL_PATH = MODEL_DIR / "fraud_model.pkl"
METRICS_PATH = MODEL_DIR / "model_metrics.json"

FEATURE_COLUMNS = [
    "transaction_amount",
    "transaction_hour",
    "transaction_frequency",
    "average_transaction_amount",
    "amount_deviation",
    "receiver_age_days",
    "is_new_receiver",
    "is_new_device",
    "is_new_location",
    "previous_transactions_with_receiver",
    "transactions_last_24h",
    "receiver_transaction_count",
    "failed_transaction_attempts",
    "unusual_time",
    "unusual_location",
    "device_change",
    "historical_user_risk",
]


def generate_synthetic_dataset(output_path: Path | None = None) -> pd.DataFrame:
    output_path = output_path or DATA_DIR / "synthetic_upi_transactions.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    n_rows = 6000

    user_average = rng.normal(900, 350, n_rows)
    user_average = np.clip(user_average, 120, 5000)

    transaction_amount = rng.lognormal(mean=6.3, sigma=0.9, size=n_rows)
    transaction_amount = np.clip(transaction_amount, 100, 35000)

    receiver_age_days = rng.gamma(shape=2.1, scale=32, size=n_rows)
    receiver_age_days = np.clip(receiver_age_days, 1, 800)

    is_new_receiver = rng.binomial(1, 0.22, size=n_rows)
    is_new_device = rng.binomial(1, 0.18, size=n_rows)
    is_new_location = rng.binomial(1, 0.15, size=n_rows)
    previous_transactions_with_receiver = rng.poisson(1.4, n_rows)
    transactions_last_24h = rng.poisson(3.0, n_rows)
    receiver_transaction_count = rng.poisson(2.5, n_rows)
    failed_attempts = rng.poisson(0.6, n_rows)

    transaction_hour = rng.integers(0, 24, size=n_rows)
    transaction_frequency = rng.gamma(shape=2.2, scale=1.4, size=n_rows) + 0.6
    unusual_time = ((transaction_hour <= 5) | (transaction_hour >= 23)).astype(int)
    unusual_location = is_new_location.copy()
    device_change = is_new_device.copy()

    amount_deviation = np.abs(transaction_amount - user_average) / np.maximum(user_average, 1)
    historical_user_risk = rng.beta(2.0, 5.0, size=n_rows) * 0.85

    risk_signal = (
        1.9 * np.log1p(transaction_amount / np.maximum(user_average, 1))
        + 2.3 * is_new_receiver
        + 1.8 * is_new_device
        + 1.7 * is_new_location
        + 1.2 * unusual_time
        + 1.3 * (failed_attempts > 2)
        + 0.9 * np.clip(np.log1p(transactions_last_24h), 0, None)
        + 2.1 * (receiver_age_days < 7)
        + 0.8 * (previous_transactions_with_receiver == 0)
    )
    risk_probability = 1 / (1 + np.exp(-(-3.5 + risk_signal)))
    fraud_label = rng.random(n_rows) < risk_probability

    # Keep fraud as a minority class for realistic imbalance.
    fraud_mask = fraud_label.astype(bool)
    fraud_count = int(fraud_mask.sum())
    if fraud_count > n_rows * 0.30:
        extra_non_fraud = rng.choice(np.where(~fraud_mask)[0], size=int(fraud_count * 0.6), replace=False)
        fraud_label[extra_non_fraud] = False
    elif fraud_count < n_rows * 0.08:
        extra_fraud = rng.choice(np.where(~fraud_label)[0], size=int(n_rows * 0.12), replace=False)
        fraud_label[extra_fraud] = True

    df = pd.DataFrame(
        {
            "transaction_amount": transaction_amount.astype(float),
            "transaction_hour": transaction_hour.astype(int),
            "transaction_frequency": transaction_frequency.astype(float),
            "average_transaction_amount": user_average.astype(float),
            "amount_deviation": amount_deviation.astype(float),
            "receiver_age_days": receiver_age_days.astype(float),
            "is_new_receiver": is_new_receiver.astype(int),
            "is_new_device": is_new_device.astype(int),
            "is_new_location": is_new_location.astype(int),
            "previous_transactions_with_receiver": previous_transactions_with_receiver.astype(int),
            "transactions_last_24h": transactions_last_24h.astype(int),
            "receiver_transaction_count": receiver_transaction_count.astype(int),
            "failed_transaction_attempts": failed_attempts.astype(int),
            "unusual_time": unusual_time.astype(int),
            "unusual_location": unusual_location.astype(int),
            "device_change": device_change.astype(int),
            "historical_user_risk": historical_user_risk.astype(float),
            "fraud_label": fraud_label.astype(int),
        }
    )

    df.to_csv(output_path, index=False)
    return df


def evaluate_model(model_name, model, X_test, y_test):
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = model.predict(X_test)

    return {
        "model": model_name,
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "support": {
            "fraud": int(y_test.sum()),
            "safe": int((1 - y_test).sum()),
        },
    }


def train_models():
    dataset_path = DATA_DIR / "synthetic_upi_transactions.csv"
    if not dataset_path.exists():
        generate_synthetic_dataset(dataset_path)

    df = pd.read_csv(dataset_path)
    X = df[FEATURE_COLUMNS]
    y = df["fraud_label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y,
    )

    logistic_model = LogisticRegression(max_iter=2000, class_weight="balanced")
    logistic_model.fit(X_train, y_train)

    forest_model = RandomForestClassifier(
        n_estimators=250,
        max_depth=10,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
    )
    forest_model.fit(X_train, y_train)

    logistic_metrics = evaluate_model("Logistic Regression", logistic_model, X_test, y_test)
    forest_metrics = evaluate_model("Random Forest", forest_model, X_test, y_test)

    if forest_metrics["f1_score"] >= logistic_metrics["f1_score"]:
        selected_model = forest_model
        selected_name = "Random Forest"
        selected_metrics = forest_metrics
        alternate_metrics = logistic_metrics
    else:
        selected_model = logistic_model
        selected_name = "Logistic Regression"
        selected_metrics = logistic_metrics
        alternate_metrics = forest_metrics

    selected_payload = {
        "model": selected_model,
        "feature_columns": FEATURE_COLUMNS,
        "model_name": selected_name,
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as model_file:
        pickle.dump(selected_payload, model_file)

    metrics_payload = {
        "selected_model": selected_name,
        "models": {
            "logistic_regression": logistic_metrics,
            "random_forest": forest_metrics,
        },
        "selected_model_metrics": selected_metrics,
        "comparison": {
            "chosen_over_alternate": selected_name,
            "alternate_model": alternate_metrics["model"],
        },
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as metrics_file:
        json.dump(metrics_payload, metrics_file, indent=2)

    return selected_payload, metrics_payload


def ensure_model_exists(model_path: str | Path = MODEL_PATH):
    model_path = Path(model_path)
    if not model_path.exists():
        train_models()


def load_model(model_path: str | Path = MODEL_PATH):
    model_path = Path(model_path)
    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found at {model_path}")

    with open(model_path, "rb") as model_file:
        return pickle.load(model_file)


if __name__ == "__main__":
    train_models()
    print("Model trained and saved successfully.")
