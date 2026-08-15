# Shield UPI

Shield UPI is a hackathon prototype for explainable UPI fraud detection. It combines a machine learning fraud model with clear, human-friendly explanations and recommended actions so users can understand why a payment looks risky before they proceed.

> Shield UPI is a hackathon prototype using public/synthetic transaction data. It does not connect to real UPI accounts or process real payments.

## Problem

People often ignore fraud alerts because most systems only say a payment is risky without explaining why. In high-pressure payment moments, unclear warnings create confusion and reduce trust.

## Solution

Shield UPI detects suspicious transactions and explains the risk in simple language. It turns a black-box alert into an understandable decision with a recommended next action.

## Key Innovation

Detection + Explanation + Action.

## Features

- AI fraud probability based on transaction behavior
- Shied risk scoring from 0 to 100
- Simple-language explanations for users
- Technical explanation mode for deeper analysis
- Demo safe, suspicious, and critical transaction scenarios
- SQLite transaction logging
- Dashboard with simulated transaction analytics
- Realistic synthetic UPI fraud dataset and model training pipeline

## Architecture

Frontend
↓
Flask API
↓
Risk Engine
↓
ML Model
↓
SQLite

## Machine Learning

The prototype uses a synthetic UPI transaction dataset with a minority fraud class. It trains and compares Logistic Regression and Random Forest models, then selects the stronger model for deployment based on fraud-focused metrics.

## Dataset

The dataset is synthetic and created for prototype testing. It is intended to simulate realistic UPI payment behavior such as unusual amounts, new receivers, new devices, unusual timing, repeated failures, and account age patterns. It is not a real-world production dataset and should not be treated as actual fraud statistics.

## Model Evaluation

The training pipeline evaluates each model using precision, recall, F1-score, ROC-AUC, and confusion matrix values. The selected model is saved to the `model` folder and used by the Flask app at runtime.

## Installation

```bash
pip install -r requirements.txt
```

## Running

```bash
python app.py
```

Then open the app in the browser at http://127.0.0.1:5000.

## Demo

The app includes three demo modes:

- Safe Demo: low-risk transaction that looks normal
- Suspicious Demo: medium-risk transaction with some unusual indicators
- Fraud Demo: critical-risk transaction with several warning signals

## Limitations

- This is a prototype and not production-grade banking security
- The dataset is synthetic, not sourced from real UPI payment data
- It does not connect to a real payment network
- Detection should be treated as decision support rather than a guarantee

## Future Scope

- Real-time payment integration
- Stronger anomaly detection
- Federated learning
- Graph-based fraud detection
- Device intelligence
- Multilingual alerts
- Financial institution integration

## Project Structure

```text
shield-upi/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   ├── raw/
│   └── processed/
├── model/
│   ├── train_model.py
│   ├── fraud_model.pkl
│   └── model_metrics.json
├── database/
│   └── database.py
├── utils/
│   ├── feature_engineering.py
│   ├── risk_engine.py
│   └── explanation.py
├── templates/
│   ├── index.html
│   ├── analyze.html
│   ├── result.html
│   └── dashboard.html
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── app.js
│   └── assets/
├── tests/
│   └── test_app.py
└── database.db
```
