import json

import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_model_loading():
    from model.train_model import load_model
    model = load_model("model/fraud_model.pkl")
    assert model is not None


def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200


def test_valid_transaction(client):
    payload = {
        "transaction_amount": 450,
        "transaction_hour": 14,
        "average_transaction_amount": 500,
        "receiver_age_days": 90,
        "is_new_receiver": 0,
        "is_new_device": 0,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 4,
        "transactions_last_24h": 2,
        "failed_transaction_attempts": 0,
    }
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 200
    body = response.get_json()
    assert "risk_score" in body
    assert 0 <= body["risk_score"] <= 100


def test_safe_transaction(client):
    payload = {
        "transaction_amount": 450,
        "transaction_hour": 14,
        "average_transaction_amount": 500,
        "receiver_age_days": 90,
        "is_new_receiver": 0,
        "is_new_device": 0,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 4,
        "transactions_last_24h": 2,
        "failed_transaction_attempts": 0,
    }
    response = client.post("/api/analyze", json=payload)
    body = response.get_json()
    assert body["risk_level"] == "LOW"


def test_critical_transaction(client):
    payload = {
        "transaction_amount": 25000,
        "transaction_hour": 2,
        "average_transaction_amount": 800,
        "receiver_age_days": 2,
        "is_new_receiver": 1,
        "is_new_device": 1,
        "is_new_location": 1,
        "previous_transactions_with_receiver": 0,
        "transactions_last_24h": 7,
        "failed_transaction_attempts": 4,
    }
    response = client.post("/api/analyze", json=payload)
    body = response.get_json()
    assert body["risk_level"] in {"HIGH", "CRITICAL"}


def test_invalid_input(client):
    response = client.post("/api/analyze", json={"transaction_amount": -1})
    assert response.status_code == 400


def test_database_insertion(client):
    from database.database import get_connection, init_db
    init_db()
    conn = get_connection()
    rows_before = conn.execute("SELECT COUNT(*) FROM analyzed_transactions").fetchone()[0]
    conn.close()

    payload = {
        "transaction_amount": 900,
        "transaction_hour": 12,
        "average_transaction_amount": 700,
        "receiver_age_days": 50,
        "is_new_receiver": 0,
        "is_new_device": 0,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 2,
        "transactions_last_24h": 3,
        "failed_transaction_attempts": 0,
    }
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 200

    conn = get_connection()
    rows_after = conn.execute("SELECT COUNT(*) FROM analyzed_transactions").fetchone()[0]
    conn.close()
    assert rows_after >= rows_before + 1


def test_risk_score_is_realistic_and_explanatory(client):
    safe = {
        "transaction_amount": 450,
        "transaction_hour": 14,
        "average_transaction_amount": 500,
        "receiver_age_days": 90,
        "is_new_receiver": 0,
        "is_new_device": 0,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 4,
        "transactions_last_24h": 2,
        "failed_transaction_attempts": 0,
    }
    suspicious = {
        "transaction_amount": 8500,
        "transaction_hour": 2,
        "average_transaction_amount": 1200,
        "receiver_age_days": 8,
        "is_new_receiver": 1,
        "is_new_device": 1,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 0,
        "transactions_last_24h": 4,
        "failed_transaction_attempts": 1,
    }
    critical = {
        "transaction_amount": 25000,
        "transaction_hour": 2,
        "average_transaction_amount": 800,
        "receiver_age_days": 2,
        "is_new_receiver": 1,
        "is_new_device": 1,
        "is_new_location": 1,
        "previous_transactions_with_receiver": 0,
        "transactions_last_24h": 7,
        "failed_transaction_attempts": 4,
    }

    safe_result = client.post("/api/analyze", json=safe).get_json()
    suspicious_result = client.post("/api/analyze", json=suspicious).get_json()
    critical_result = client.post("/api/analyze", json=critical).get_json()

    assert 0 <= safe_result["risk_score"] <= 100
    assert 0 <= suspicious_result["risk_score"] <= 100
    assert 0 <= critical_result["risk_score"] <= 100
    assert safe_result["risk_score"] < suspicious_result["risk_score"] < critical_result["risk_score"]
    assert safe_result["risk_score"] < 35
    assert suspicious_result["risk_score"] < 90
    assert critical_result["risk_score"] < 100
    assert critical_result["risk_score"] != 100
    assert "never paid this person before" in critical_result["simple_explanation"].lower()
    assert "normal activity" in safe_result["simple_explanation"].lower()


def test_dynamic_score_changes_with_risk_signal_profile(client):
    base = {
        "transaction_amount": 350,
        "transaction_hour": 14,
        "average_transaction_amount": 400,
        "receiver_age_days": 120,
        "is_new_receiver": 0,
        "is_new_device": 0,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 7,
        "transactions_last_24h": 2,
        "failed_transaction_attempts": 0,
    }
    changed = {
        **base,
        "transaction_amount": 8000,
        "receiver_age_days": 5,
        "is_new_receiver": 1,
        "is_new_device": 1,
        "failed_transaction_attempts": 2,
    }

    base_result = client.post("/api/analyze", json=base).get_json()
    changed_result = client.post("/api/analyze", json=changed).get_json()

    assert base_result["risk_score"] != changed_result["risk_score"]
    assert base_result["risk_score"] < changed_result["risk_score"]


def test_explanation_updates_when_risk_factors_change(client):
    clean = {
        "transaction_amount": 420,
        "transaction_hour": 14,
        "average_transaction_amount": 500,
        "receiver_age_days": 90,
        "is_new_receiver": 0,
        "is_new_device": 0,
        "is_new_location": 0,
        "previous_transactions_with_receiver": 3,
        "transactions_last_24h": 1,
        "failed_transaction_attempts": 0,
    }
    risky = {
        **clean,
        "transaction_amount": 15000,
        "receiver_age_days": 2,
        "is_new_receiver": 1,
        "is_new_device": 1,
        "is_new_location": 1,
        "transactions_last_24h": 6,
        "failed_transaction_attempts": 3,
    }

    clean_result = client.post("/api/analyze", json=clean).get_json()
    risky_result = client.post("/api/analyze", json=risky).get_json()

    assert "device pattern changed" not in clean_result["simple_explanation"].lower()
    assert "device pattern changed" in risky_result["simple_explanation"].lower()
    assert "you have never paid this person before" in risky_result["simple_explanation"].lower()
    assert "you have never paid this person before" not in clean_result["simple_explanation"].lower()


def test_api_dashboard(client):
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    assert "summary" in response.get_json()
