import os
from flask import Flask, jsonify, render_template, request

from database.database import get_dashboard_data, get_recent_transactions, init_db, save_transaction
from model.train_model import load_model
from utils.risk_engine import analyze_transaction

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "fraud_model.pkl")

try:
    model = load_model(MODEL_PATH)
except FileNotFoundError:
    model = None

init_db()


def build_demo_transaction(scenario):
    scenarios = {
        "safe": {
            "transaction_amount": 450,
            "transaction_hour": 14,
            "transaction_frequency": 1.5,
            "average_transaction_amount": 520,
            "amount_deviation": 0.2,
            "receiver_age_days": 120,
            "is_new_receiver": 0,
            "is_new_device": 0,
            "is_new_location": 0,
            "previous_transactions_with_receiver": 9,
            "transactions_last_24h": 2,
            "receiver_transaction_count": 12,
            "failed_transaction_attempts": 0,
            "unusual_time": 0,
            "unusual_location": 0,
            "device_change": 0,
            "historical_user_risk": 0.12,
            "fraud_label": 0,
        },
        "suspicious": {
            "transaction_amount": 8500,
            "transaction_hour": 2,
            "transaction_frequency": 3.2,
            "average_transaction_amount": 1200,
            "amount_deviation": 1.8,
            "receiver_age_days": 8,
            "is_new_receiver": 1,
            "is_new_device": 1,
            "is_new_location": 0,
            "previous_transactions_with_receiver": 0,
            "transactions_last_24h": 4,
            "receiver_transaction_count": 1,
            "failed_transaction_attempts": 1,
            "unusual_time": 1,
            "unusual_location": 0,
            "device_change": 1,
            "historical_user_risk": 0.31,
            "fraud_label": 1,
        },
        "fraud": {
            "transaction_amount": 25000,
            "transaction_hour": 2,
            "transaction_frequency": 5.8,
            "average_transaction_amount": 800,
            "amount_deviation": 4.3,
            "receiver_age_days": 2,
            "is_new_receiver": 1,
            "is_new_device": 1,
            "is_new_location": 1,
            "previous_transactions_with_receiver": 0,
            "transactions_last_24h": 7,
            "receiver_transaction_count": 0,
            "failed_transaction_attempts": 4,
            "unusual_time": 1,
            "unusual_location": 1,
            "device_change": 1,
            "historical_user_risk": 0.71,
            "fraud_label": 1,
        },
    }
    return scenarios.get(scenario, scenarios["suspicious"]) 


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze")
def analyze_page():
    return render_template("analyze.html")


@app.route("/result")
def result_page():
    return render_template("result.html")


@app.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")


@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(_):
    return jsonify({"error": "Something went wrong while processing the request."}), 500


@app.route("/api/demo", methods=["POST"])
def demo_analysis():
    data = request.get_json(silent=True) or {}
    scenario = data.get("scenario", "suspicious")
    transaction = build_demo_transaction(scenario)
    result = analyze_transaction(transaction, model)
    save_transaction(result)
    return jsonify(result)


@app.route("/api/analyze", methods=["POST"])
def analyze_api():
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    try:
        result = analyze_transaction(data, model)
        save_transaction(result)
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Unable to analyze this transaction right now."}), 500


@app.route("/api/transactions", methods=["GET"])
def list_transactions():
    records = get_recent_transactions(limit=20)
    return jsonify({"transactions": records})


@app.route("/api/dashboard", methods=["GET"])
def dashboard_api():
    stats = get_dashboard_data()
    return jsonify(stats)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
