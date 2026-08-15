from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import numpy as np

from utils.explanation import generate_simple_explanation, generate_technical_summary, risk_factor_cards
from utils.feature_engineering import feature_row_from_payload


def calculate_risk_score(transaction: dict[str, Any], fraud_probability: float) -> int:
    score = float(fraud_probability) * 100.0

    if transaction.get("is_new_receiver"):
        score += 18
    if transaction.get("is_new_device"):
        score += 12
    if transaction.get("is_new_location"):
        score += 12
    if transaction.get("unusual_time"):
        score += 10
    if int(transaction.get("failed_transaction_attempts", 0) or 0) >= 2:
        score += 12

    amount = float(transaction.get("transaction_amount", 0) or 0)
    avg = float(transaction.get("average_transaction_amount", amount) or amount)
    ratio = amount / max(avg, 1.0)
    if ratio > 3:
        score += 18
    elif ratio > 2:
        score += 10
    elif ratio > 1.5:
        score += 6

    receiver_age = float(transaction.get("receiver_age_days", 30) or 30)
    if receiver_age < 7:
        score += 14
    elif receiver_age < 30:
        score += 8

    if int(transaction.get("transactions_last_24h", 0) or 0) >= 8:
        score += 10

    score += min(15, float(transaction.get("amount_deviation", 0.0) or 0.0) * 20)
    if transaction.get("is_new_receiver") and transaction.get("is_new_device"):
        score += 8

    score = max(0, min(100, int(round(score))))
    return score


def get_risk_level(score: int) -> str:
    if score < 30:
        return "LOW"
    if score < 60:
        return "MEDIUM"
    if score < 80:
        return "HIGH"
    return "CRITICAL"


def determine_recommendation(risk_level: str) -> str:
    if risk_level == "CRITICAL":
        return "VERIFY BEFORE PAYING"
    if risk_level == "HIGH":
        return "REVIEW RECEIVER AND DEVICE DETAILS"
    if risk_level == "MEDIUM":
        return "DOUBLE-CHECK PAYMENT DETAILS"
    return "SAFE TO PROCEED"


def model_predict(transaction: dict[str, Any], model: Any | None = None) -> tuple[float, str]:
    if model is None:
        base = 0.08
        if transaction.get("is_new_receiver"):
            base += 0.18
        if transaction.get("is_new_device"):
            base += 0.12
        if transaction.get("is_new_location"):
            base += 0.12
        if transaction.get("unusual_time"):
            base += 0.08
        if int(transaction.get("failed_transaction_attempts", 0) or 0) >= 2:
            base += 0.12
        amount_ratio = float(transaction.get("transaction_amount", 0) or 0) / max(float(transaction.get("average_transaction_amount", 0) or 0), 1)
        base += min(0.38, max(0, amount_ratio - 1.0) * 0.15)
        probability = min(0.99, max(0.01, base))
        name = "Fallback heuristic model"
        return probability, name

    model_payload = model if isinstance(model, dict) else {"model": model}
    estimator = model_payload.get("model")
    feature_columns = model_payload.get("feature_columns", [])
    if estimator is None:
        return model_predict(transaction, None)

    feature_row = feature_row_from_payload(transaction)
    ordered_features = [feature_row.get(column, 0) for column in feature_columns]
    feature_frame = np.array([ordered_features], dtype=float)
    probability = estimator.predict_proba(feature_frame)[0, 1]
    model_name = model_payload.get("model_name", "Random Forest")
    return float(probability), model_name


def analyze_transaction(transaction: dict[str, Any], model: Any | None = None) -> dict[str, Any]:
    if not isinstance(transaction, dict):
        raise ValueError("Transaction payload must be a dictionary.")

    feature_row = feature_row_from_payload(transaction)
    for key, value in feature_row.items():
        transaction[key] = value

    fraud_probability, model_name = model_predict(transaction, model)
    risk_score = calculate_risk_score(transaction, fraud_probability)
    risk_level = get_risk_level(risk_score)
    recommendation = determine_recommendation(risk_level)

    reasons = risk_factor_cards(transaction)
    result = {
        "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "transaction": {
            "transaction_amount": float(transaction.get("transaction_amount", 0.0) or 0.0),
            "average_transaction_amount": float(transaction.get("average_transaction_amount", 0.0) or 0.0),
            "transaction_hour": int(transaction.get("transaction_hour", 0) or 0),
            "receiver_age_days": float(transaction.get("receiver_age_days", 0.0) or 0.0),
            "is_new_receiver": int(bool(transaction.get("is_new_receiver"))),
            "is_new_device": int(bool(transaction.get("is_new_device"))),
            "is_new_location": int(bool(transaction.get("is_new_location"))),
            "previous_transactions_with_receiver": int(transaction.get("previous_transactions_with_receiver", 0) or 0),
            "transactions_last_24h": int(transaction.get("transactions_last_24h", 0) or 0),
            "failed_transaction_attempts": int(transaction.get("failed_transaction_attempts", 0) or 0),
            "unusual_time": int(bool(transaction.get("unusual_time"))),
            "unusual_location": int(bool(transaction.get("unusual_location"))),
            "device_change": int(bool(transaction.get("device_change"))),
        },
        "fraud_probability": round(float(fraud_probability), 4),
        "risk_score": risk_score,
        "risk_level": risk_level,
        "risk_factors": reasons,
        "simple_explanation": generate_simple_explanation(transaction),
        "technical_details": generate_technical_summary(transaction, fraud_probability, risk_score, model_name),
        "model_used": model_name,
        "recommendation": recommendation,
    }
    return result
