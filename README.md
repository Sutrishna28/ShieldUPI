# 🛡️ Shield UPI

### Detect the risk. Understand the reason. Make a safer decision.

Shield UPI is an explainable UPI fraud detection hackathon prototype. It combines machine learning-based fraud detection with human-friendly explanations and recommended actions.

Instead of simply saying that a payment is risky, Shield UPI explains **why the transaction looks suspicious** and helps the user decide what to do next.

> ⚠️ **Prototype Notice:** Shield UPI uses synthetic transaction data for demonstration. It does not connect to real UPI accounts, banks, or payment networks and does not process real payments.

---

## 🎯 Problem

Fraud alerts often tell users that a transaction is risky without clearly explaining why.

During a payment, users may not know whether the warning is caused by:

- An unusually large amount
- A new receiver
- A new device
- A new location
- An unusual transaction time
- Multiple failed attempts
- Unusual transaction activity

A warning without context can create confusion and reduce trust.

---

## 💡 Solution

Shield UPI transforms a generic fraud alert into an understandable decision.

### Detection → Explanation → Action

**1. Detect**

The machine learning model analyzes transaction behavior and estimates fraud probability.

**2. Explain**

Shield UPI identifies important risk signals and translates them into simple language.

**3. Act**

The system recommends an appropriate next step such as verifying the receiver, cancelling the payment, or continuing with confirmation.

---

## 🚀 Key Features

- 🤖 ML-based fraud probability
- 🛡️ Shield Risk Score from 0–100
- 🔍 Explainable risk factors
- 💬 Simple-language fraud explanations
- 📊 Transaction amount comparison
- ⚡ Recommended actions
- 🔬 Technical View for deeper analysis
- 📈 Transaction analytics dashboard
- 🧪 Safe, suspicious, and high-risk demo scenarios
- 💾 SQLite transaction logging
- 🧪 Automated application tests

---

## 🔴 Example: High-Risk Transaction

Imagine a user is about to send:

| Signal | Value |
|---|---:|
| Transaction Amount | ₹25,000 |
| Usual Transaction | ₹800 |
| Receiver | New |
| Receiver Account Age | 2 days |
| Device | New |
| Location | New |
| Transaction Time | 2 AM |
| Failed Attempts | 4 |

Shield UPI can identify this as a high-risk transaction and explain the signals contributing to the decision.

The user sees:

```text
SHIELD SCORE
95 / 100

CRITICAL

VERIFY BEFORE PAYING
