from __future__ import annotations

from typing import Any


def risk_factor_cards(transaction: dict[str, Any]) -> list[dict[str, str]]:
    amount = float(transaction.get("transaction_amount", 0.0) or 0.0)
    average = float(transaction.get("average_transaction_amount", amount) or amount)
    ratio = amount / average if average else 0.0

    cards: list[dict[str, str]] = []

    if ratio > 2.0:
        cards.append({
            "title": "UNUSUAL AMOUNT",
            "detail": f"₹{amount:,.0f}",
            "context": f"{ratio:.1f}x your normal payment",
        })

    if transaction.get("is_new_receiver"):
        cards.append({
            "title": "NEW RECEIVER",
            "detail": "First transaction",
            "context": "You have never paid this receiver before.",
        })

    if transaction.get("is_new_device"):
        cards.append({
            "title": "NEW DEVICE",
            "detail": "Device changed",
            "context": "The device pattern has changed from your usual sessions.",
        })

    if transaction.get("unusual_time"):
        cards.append({
            "title": "UNUSUAL TIME",
            "detail": f"{int(transaction.get('transaction_hour', 0))}:00",
            "context": "This payment happened during an unusual hour.",
        })

    receiver_age = float(transaction.get("receiver_age_days", 0.0) or 0.0)
    if receiver_age < 7:
        cards.append({
            "title": "RECEIVER AGE",
            "detail": f"{receiver_age:.0f} days",
            "context": "The receiver account appears newly created.",
        })

    if transaction.get("is_new_location"):
        cards.append({
            "title": "NEW LOCATION",
            "detail": "Location changed",
            "context": "The transaction came from an unusual place for you.",
        })

    failed_attempts = int(transaction.get("failed_transaction_attempts", 0) or 0)
    if failed_attempts >= 2:
        cards.append({
            "title": "FAILED ATTEMPTS",
            "detail": f"{failed_attempts} failed retries",
            "context": "Multiple failed attempts increase the risk signal.",
        })

    frequency = float(transaction.get("transaction_frequency", 0.0) or 0.0)
    if frequency >= 3.0:
        cards.append({
            "title": "HIGH FREQUENCY",
            "detail": f"{frequency:.1f}x recent activity",
            "context": "This payment is happening in a burst of unusually frequent transactions.",
        })

    if not cards:
        cards.append({
            "title": "NORMAL PATTERN",
            "detail": "No major risk signals",
            "context": "This transaction matches your usual payment behavior.",
        })

    return cards[:5]


def generate_simple_explanation(transaction: dict[str, Any]) -> str:
    reasons: list[str] = []
    if transaction.get("is_new_receiver"):
        reasons.append("you have never paid this person before")
    if float(transaction.get("transaction_amount", 0) or 0) > 0 and float(transaction.get("average_transaction_amount", 0) or 0):
        amount_ratio = float(transaction.get("transaction_amount", 0) or 0) / max(float(transaction.get("average_transaction_amount", 0) or 0), 1)
        if amount_ratio > 2:
            reasons.append("the payment is much larger than your usual spending")
    if transaction.get("is_new_device"):
        reasons.append("your device pattern changed")
    if transaction.get("is_new_location"):
        reasons.append("the location pattern is unusual")
    if transaction.get("unusual_time"):
        reasons.append("the transaction happened at an unusual time")
    if float(transaction.get("receiver_age_days", 0) or 0) < 7:
        reasons.append("the receiver account appears newly created")
    if int(transaction.get("failed_transaction_attempts", 0) or 0) >= 2:
        reasons.append("multiple failed attempts suggest unusual behavior")

    if not reasons:
        return "This payment looks consistent with your normal activity and does not show major risk signals."

    strongest = reasons[:3]
    joined = ", ".join(strongest[:-1])
    if len(strongest) > 1:
        joined = joined + ", and " + strongest[-1]
    else:
        joined = strongest[0]

    return (
        "This payment looks significantly different from your normal activity. "
        f"The strongest signals are {joined}. Recommended action: verify the receiver before paying."
    )


def generate_technical_summary(transaction: dict[str, Any], fraud_probability: float, risk_score: int, model_name: str) -> dict[str, Any]:
    return {
        "fraud_probability": round(float(fraud_probability), 4),
        "shield_risk_score": int(risk_score),
        "model_used": model_name,
        "risk_factors": risk_factor_cards(transaction),
        "feature_values": {
            "amount": transaction.get("transaction_amount"),
            "average_amount": transaction.get("average_transaction_amount"),
            "receiver_age_days": transaction.get("receiver_age_days"),
            "is_new_receiver": transaction.get("is_new_receiver"),
            "is_new_device": transaction.get("is_new_device"),
            "is_new_location": transaction.get("is_new_location"),
            "transactions_last_24h": transaction.get("transactions_last_24h"),
            "failed_attempts": transaction.get("failed_transaction_attempts"),
            "transaction_hour": transaction.get("transaction_hour"),
        },
        "signals": {
            "amount_risk": float(transaction.get("amount_deviation", 0.0) or 0.0),
            "receiver_risk": int(bool(transaction.get("is_new_receiver"))),
            "device_risk": int(bool(transaction.get("is_new_device"))),
            "location_risk": int(bool(transaction.get("is_new_location"))),
            "time_risk": int(bool(transaction.get("unusual_time"))),
            "failed_attempts": int(transaction.get("failed_transaction_attempts", 0) or 0),
        },
    }
