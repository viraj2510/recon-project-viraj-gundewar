"""
generate_data.py
Generates synthetic transactions.csv and settlements.csv
with 4 deliberately planted reconciliation gaps.
"""

import pandas as pd
from datetime import datetime

# ── TRANSACTIONS (what the platform recorded) ──────────────────────────────
transactions = pd.DataFrame([
    # Normal transactions
    {"txn_id": "TXN001", "customer_id": "C101", "amount": 250.00,  "currency": "USD", "txn_timestamp": "2024-01-05 10:15:00", "status": "success"},
    {"txn_id": "TXN002", "customer_id": "C102", "amount": 89.99,   "currency": "USD", "txn_timestamp": "2024-01-08 14:22:00", "status": "success"},
    {"txn_id": "TXN003", "customer_id": "C103", "amount": 500.00,  "currency": "USD", "txn_timestamp": "2024-01-12 09:05:00", "status": "success"},
    {"txn_id": "TXN004", "customer_id": "C104", "amount": 120.50,  "currency": "USD", "txn_timestamp": "2024-01-15 16:40:00", "status": "success"},
    {"txn_id": "TXN005", "customer_id": "C105", "amount": 75.25,   "currency": "USD", "txn_timestamp": "2024-01-18 11:30:00", "status": "success"},
    {"txn_id": "TXN006", "customer_id": "C106", "amount": 310.00,  "currency": "USD", "txn_timestamp": "2024-01-20 08:55:00", "status": "success"},
    {"txn_id": "TXN007", "customer_id": "C107", "amount": 45.00,   "currency": "USD", "txn_timestamp": "2024-01-22 13:10:00", "status": "success"},
    {"txn_id": "TXN008", "customer_id": "C108", "amount": 199.99,  "currency": "USD", "txn_timestamp": "2024-01-25 17:00:00", "status": "success"},
    {"txn_id": "TXN009", "customer_id": "C109", "amount": 60.00,   "currency": "USD", "txn_timestamp": "2024-01-27 12:00:00", "status": "success"},  # GAP 2: rounding
    {"txn_id": "TXN010", "customer_id": "C110", "amount": 430.00,  "currency": "USD", "txn_timestamp": "2024-01-31 23:45:00", "status": "success"},  # GAP 1: next-month settlement
])

# ── SETTLEMENTS (what the bank reported) ──────────────────────────────────
settlements = pd.DataFrame([
    # Normal settlements (T+1 or T+2)
    {"settlement_id": "SET001", "txn_id": "TXN001", "settled_amount": 250.00,  "settlement_date": "2024-01-06", "batch_id": "B001"},
    {"settlement_id": "SET002", "txn_id": "TXN002", "settled_amount": 89.99,   "settlement_date": "2024-01-09", "batch_id": "B001"},
    {"settlement_id": "SET003", "txn_id": "TXN003", "settled_amount": 500.00,  "settlement_date": "2024-01-13", "batch_id": "B002"},
    {"settlement_id": "SET004", "txn_id": "TXN004", "settled_amount": 120.50,  "settlement_date": "2024-01-16", "batch_id": "B002"},
    {"settlement_id": "SET005", "txn_id": "TXN005", "settled_amount": 75.25,   "settlement_date": "2024-01-19", "batch_id": "B003"},
    {"settlement_id": "SET006", "txn_id": "TXN006", "settled_amount": 310.00,  "settlement_date": "2024-01-21", "batch_id": "B003"},
    {"settlement_id": "SET007", "txn_id": "TXN007", "settled_amount": 45.00,   "settlement_date": "2024-01-23", "batch_id": "B004"},
    {"settlement_id": "SET008", "txn_id": "TXN008", "settled_amount": 199.99,  "settlement_date": "2024-01-26", "batch_id": "B004"},

    {"settlement_id": "SET009", "txn_id": "TXN009", "settled_amount": 60.01,   "settlement_date": "2024-01-28", "batch_id": "B004"},

    # ── GAP 2: TXN010 — settled the following month (Jan 31 → Feb 2) ──
    {"settlement_id": "SET010", "txn_id": "TXN010", "settled_amount": 430.00,  "settlement_date": "2024-02-02", "batch_id": "B005"},

    # ── GAP 3: TXN003 — duplicate entry in settlements ──
    {"settlement_id": "SET011", "txn_id": "TXN003", "settled_amount": 500.00,  "settlement_date": "2024-01-13", "batch_id": "B002"},

    # ── GAP 4: Orphan refund — no matching txn_id in transactions ──
    {"settlement_id": "SET012", "txn_id": "TXN_REF_999", "settled_amount": -150.00, "settlement_date": "2024-01-29", "batch_id": "B004"},
])

transactions.to_csv("/home/claude/recon_project/transactions.csv", index=False)
settlements.to_csv("/home/claude/recon_project/settlements.csv", index=False)

print("✅ transactions.csv — 10 rows")
print("✅ settlements.csv — 12 rows (includes 4 planted gaps)")
print()
print("Planted gaps:")
print("  GAP 1 — TXN010: settled Feb 2 (transaction was Jan 31)")
print("  GAP 2 — TXN009: rounding diff (txn=60.005, settled=60.01)")
print("  GAP 3 — TXN003: duplicate settlement entry (SET003 + SET011)")
print("  GAP 4 — TXN_REF_999: orphan refund with no matching transaction")
