import os
import sqlite3
from typing import Any

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS analyzed_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            amount REAL NOT NULL,
            receiver_age REAL,
            is_new_receiver INTEGER,
            is_new_device INTEGER,
            is_new_location INTEGER,
            risk_score INTEGER,
            risk_level TEXT,
            fraud_probability REAL,
            recommendation TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def save_transaction(result: dict[str, Any]) -> int:
    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO analyzed_transactions (
            timestamp, amount, receiver_age, is_new_receiver, is_new_device, is_new_location,
            risk_score, risk_level, fraud_probability, recommendation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result.get("timestamp"),
            result.get("transaction", {}).get("transaction_amount"),
            result.get("transaction", {}).get("receiver_age_days"),
            int(bool(result.get("transaction", {}).get("is_new_receiver"))),
            int(bool(result.get("transaction", {}).get("is_new_device"))),
            int(bool(result.get("transaction", {}).get("is_new_location"))),
            result.get("risk_score"),
            result.get("risk_level"),
            result.get("fraud_probability"),
            result.get("recommendation"),
        ),
    )
    conn.commit()
    transaction_id = cursor.lastrowid
    conn.close()
    return transaction_id


def get_recent_transactions(limit: int = 20):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT * FROM analyzed_transactions
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_dashboard_data():
    conn = get_connection()
    summary = conn.execute(
        """
        SELECT
            COUNT(*) AS total_transactions,
            SUM(CASE WHEN risk_level = 'CRITICAL' THEN 1 ELSE 0 END) AS critical_risk,
            SUM(CASE WHEN risk_level = 'HIGH' THEN 1 ELSE 0 END) AS high_risk,
            SUM(CASE WHEN risk_level = 'MEDIUM' THEN 1 ELSE 0 END) AS medium_risk,
            SUM(CASE WHEN risk_level = 'LOW' THEN 1 ELSE 0 END) AS low_risk,
            AVG(risk_score) AS avg_risk_score
        FROM analyzed_transactions
        """
    ).fetchone()

    risk_distribution = conn.execute(
        """
        SELECT risk_level, COUNT(*) AS count
        FROM analyzed_transactions
        GROUP BY risk_level
        """
    ).fetchall()

    trend_rows = conn.execute(
        """
        SELECT substr(timestamp, 1, 10) AS day, AVG(risk_score) AS avg_risk
        FROM analyzed_transactions
        GROUP BY substr(timestamp, 1, 10)
        ORDER BY day ASC
        LIMIT 10
        """
    ).fetchall()

    conn.close()
    return {
        "summary": dict(summary),
        "risk_distribution": [dict(row) for row in risk_distribution],
        "trend": [dict(row) for row in trend_rows],
    }
