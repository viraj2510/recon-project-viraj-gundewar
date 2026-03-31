"""
reconcile.py
Payment Reconciliation Engine
Detects 4 gap types between platform transactions and bank settlements.
"""

import pandas as pd
from datetime import datetime


# ── ASSUMPTIONS ──────────────────────────────────────────────────────────────
ASSUMPTIONS = """
ASSUMPTIONS:
  1. txn_id is the sole join key between the two datasets.
  2. All amounts are in the same currency (USD). Cross-currency conversion not handled.
  3. Normal settlement window is 1–2 calendar days after transaction.
  4. Month-end cutoff is the last calendar day of the month.
  5. Negative settled_amount values are refunds.
  6. Rounding tolerance threshold: differences > $0.005 are flagged.
  7. A transaction is considered 'same month' if txn and settlement share the same YYYY-MM.
"""


def load_data(txn_path="transactions.csv", set_path="settlements.csv"):
    txn = pd.read_csv(txn_path, parse_dates=["txn_timestamp"])
    settle = pd.read_csv(set_path, parse_dates=["settlement_date"])
    return txn, settle


def detect_next_month_settlements(txn, settle):
    """GAP 1: Transactions that settled in a different month."""
    merged = txn.merge(settle, on="txn_id", how="inner")
    merged["txn_month"] = merged["txn_timestamp"].dt.to_period("M")
    merged["settle_month"] = merged["settlement_date"].dt.to_period("M")
    flagged = merged[merged["txn_month"] != merged["settle_month"]].copy()
    flagged["gap_type"] = "next_month_settlement"
    flagged["gap_detail"] = (
        "Txn month: " + flagged["txn_month"].astype(str) +
        " | Settlement month: " + flagged["settle_month"].astype(str)
    )
    return flagged[["txn_id", "gap_type", "gap_detail", "amount", "settled_amount", "txn_timestamp", "settlement_date"]]


def detect_rounding_differences(txn, settle, tolerance=0.005):
    """GAP 2: Amount mismatches (rounding errors)."""
    # Use only first settlement per txn_id to avoid duplicate inflation
    settle_deduped = settle.sort_values("settlement_date").groupby("txn_id").first().reset_index()
    merged = txn.merge(settle_deduped, on="txn_id", how="inner")
    merged["amount_diff"] = abs(merged["amount"] - merged["settled_amount"])
    flagged = merged[merged["amount_diff"] >= tolerance].copy()
    flagged["gap_type"] = "rounding_difference"
    flagged["gap_detail"] = (
        "Txn amount: " + flagged["amount"].astype(str) +
        " | Settled: " + flagged["settled_amount"].astype(str) +
        " | Diff: " + flagged["amount_diff"].round(6).astype(str)
    )
    return flagged[["txn_id", "gap_type", "gap_detail", "amount", "settled_amount", "txn_timestamp", "settlement_date"]]


def detect_duplicates(settle):
    """GAP 3: Duplicate txn_ids in settlements."""
    dupe_ids = settle[settle.duplicated(subset=["txn_id"], keep=False)]["txn_id"].unique()
    flagged_rows = []
    for txn_id in dupe_ids:
        dupes = settle[settle["txn_id"] == txn_id]
        flagged_rows.append({
            "txn_id": txn_id,
            "gap_type": "duplicate_settlement",
            "gap_detail": f"{len(dupes)} settlement entries found for same txn_id",
            "amount": None,
            "settled_amount": dupes["settled_amount"].sum(),
            "txn_timestamp": None,
            "settlement_date": dupes["settlement_date"].max(),
        })
    return pd.DataFrame(flagged_rows)


def detect_orphan_refunds(txn, settle):
    """GAP 4: Settlements with no matching transaction (often refunds)."""
    orphans = settle[~settle["txn_id"].isin(txn["txn_id"])].copy()
    orphans["gap_type"] = "orphan_refund"
    orphans["gap_detail"] = (
        "Settlement has no matching transaction. Settled amount: " +
        orphans["settled_amount"].astype(str)
    )
    orphans["amount"] = None
    orphans["txn_timestamp"] = None
    return orphans.rename(columns={"settlement_date": "settlement_date"})[
        ["txn_id", "gap_type", "gap_detail", "amount", "settled_amount", "txn_timestamp", "settlement_date"]
    ]


def run_reconciliation(txn_path="transactions.csv", set_path="settlements.csv"):
    print(ASSUMPTIONS)
    txn, settle = load_data(txn_path, set_path)

    print(f"Loaded {len(txn)} transactions | {len(settle)} settlement records\n")

    gap1 = detect_next_month_settlements(txn, settle)
    gap2 = detect_rounding_differences(txn, settle)
    gap3 = detect_duplicates(settle)
    gap4 = detect_orphan_refunds(txn, settle)

    all_gaps = pd.concat([gap1, gap2, gap3, gap4], ignore_index=True)

    # ── SUMMARY ──────────────────────────────────────────────────────────────
    print("=" * 60)
    print("RECONCILIATION SUMMARY")
    print("=" * 60)
    summary = {
        "Next-month settlements": len(gap1),
        "Rounding differences":   len(gap2),
        "Duplicate settlements":  len(gap3),
        "Orphan refunds":         len(gap4),
        "TOTAL GAPS":             len(all_gaps),
    }
    for k, v in summary.items():
        print(f"  {k:<30} {v}")
    print("=" * 60)

    print("\nFLAGGED GAPS DETAIL:")
    print(all_gaps.to_string(index=False))

    all_gaps.to_csv("/home/claude/recon_project/flagged_gaps.csv", index=False)
    print("\n✅ Results saved to flagged_gaps.csv")

    return all_gaps, summary


if __name__ == "__main__":
    import os
    os.chdir("/home/claude/recon_project")
    run_reconciliation()
