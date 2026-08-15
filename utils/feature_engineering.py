from __future__ import annotations

from typing import Any

import numpy as np

REQUIRED_FIELDS = [
    "transaction_amount",
    "transaction_hour",
    "average_transaction_amount",
    "receiver_age_days",
    "is_new_receiver",
    "is_new_device",
    "is_new_location",
    "previous_transactions_with_receiver",
    "transactions_last_24h",
    "failed_transaction_attempts",
]


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        value = float(value)
        if np.isnan(value):
            return default
        return value
    except (TypeError, ValueError):
        return default


def validate_transaction_input(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict) or not payload:
        raise ValueError("A transaction payload is required.")

    cleaned = {}
    for field in REQUIRED_FIELDS:
        if field not in payload:
            raise ValueError(f"Missing required field: {field}")
        cleaned[field] = payload[field]

    amount = _safe_float(cleaned["transaction_amount"])
    if amount <= 0:
        raise ValueError("Transaction amount must be greater than zero.")

    avg_amount = _safe_float(cleaned["average_transaction_amount"], default=max(amount, 1.0))
    if avg_amount <= 0:
        cleaned["average_transaction_amount"] = max(amount, 1.0)

    cleaned["transaction_amount"] = amount
    cleaned["transaction_hour"] = int(cleaned["transaction_hour"])
    cleaned["receiver_age_days"] = max(0.0, _safe_float(cleaned["receiver_age_days"], default=30.0))
    cleaned["is_new_receiver"] = int(bool(cleaned["is_new_receiver"]))
    cleaned["is_new_device"] = int(bool(cleaned["is_new_device"]))
    cleaned["is_new_location"] = int(bool(cleaned["is_new_location"]))
    cleaned["previous_transactions_with_receiver"] = max(0, int(cleaned["previous_transactions_with_receiver"]))
    cleaned["transactions_last_24h"] = max(0, int(cleaned["transactions_last_24h"]))
    cleaned["failed_transaction_attempts"] = max(0, int(cleaned["failed_transaction_attempts"]))

    cleaned["transaction_frequency"] = max(0.1, cleaned["transactions_last_24h"] / 24.0 + 0.5)
    cleaned["amount_deviation"] = abs(amount - avg_amount) / max(avg_amount, 1.0)
    cleaned["receiver_transaction_count"] = max(cleaned["previous_transactions_with_receiver"], 0)
    cleaned["unusual_time"] = int((cleaned["transaction_hour"] <= 5) or (cleaned["transaction_hour"] >= 23))
    cleaned["unusual_location"] = cleaned["is_new_location"]
    cleaned["device_change"] = cleaned["is_new_device"]
    cleaned["historical_user_risk"] = min(1.0, 0.12 + (cleaned["failed_transaction_attempts"] * 0.09))

    return cleaned


def feature_row_from_payload(payload: dict[str, Any]) -> dict[str, float | int]:
    cleaned = validate_transaction_input(payload)
    return {
        "transaction_amount": cleaned["transaction_amount"],
        "transaction_hour": cleaned["transaction_hour"],
        "transaction_frequency": cleaned["transaction_frequency"],
        "average_transaction_amount": cleaned["average_transaction_amount"],
        "amount_deviation": cleaned["amount_deviation"],
        "receiver_age_days": cleaned["receiver_age_days"],
        "is_new_receiver": cleaned["is_new_receiver"],
        "is_new_device": cleaned["is_new_device"],
        "is_new_location": cleaned["is_new_location"],
        "previous_transactions_with_receiver": cleaned["previous_transactions_with_receiver"],
        "transactions_last_24h": cleaned["transactions_last_24h"],
        "receiver_transaction_count": cleaned["receiver_transaction_count"],
        "failed_transaction_attempts": cleaned["failed_transaction_attempts"],
        "unusual_time": cleaned["unusual_time"],
        "unusual_location": cleaned["unusual_location"],
        "device_change": cleaned["device_change"],
        "historical_user_risk": cleaned["historical_user_risk"],
    }
