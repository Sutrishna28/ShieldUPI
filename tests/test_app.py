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
    assert body["risk_level"] in {"LOW", "MEDIUM"}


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
    from database.database import get_recent_transactions, init_db
    init_db()
    rows_before = len(get_recent_transactions(limit=20))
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
    rows_after = len(get_recent_transactions(limit=20))
    assert rows_after >= rows_before + 1


def test_api_dashboard(client):
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    assert "summary" in response.get_json()
