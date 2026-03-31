"""
test_reconciliation.py
Test cases verifying all 4 planted gap types are correctly detected.
Run with: python test_reconciliation.py
"""

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
os.chdir(os.path.dirname(__file__))

from reconcile import (
    load_data,
    detect_next_month_settlements,
    detect_rounding_differences,
    detect_duplicates,
    detect_orphan_refunds,
)

# ── Setup ────────────────────────────────────────────────────────────────────
txn, settle = load_data("transactions.csv", "settlements.csv")
pass_count = 0
fail_count = 0

def test(name, condition, detail=""):
    global pass_count, fail_count
    if condition:
        print(f"  ✅ PASS  {name}")
        pass_count += 1
    else:
        print(f"  ❌ FAIL  {name}  →  {detail}")
        fail_count += 1


print("\n" + "=" * 55)
print("  RECONCILIATION TEST SUITE")
print("=" * 55)

# ── GAP 1: Next-month settlement ──────────────────────────────────────────
print("\n[GAP 1] Next-Month Settlement")
gap1 = detect_next_month_settlements(txn, settle)
test("TXN010 is flagged as next-month settlement",
     "TXN010" in gap1["txn_id"].values)
test("Exactly 1 next-month settlement found",
     len(gap1) == 1,
     f"Found {len(gap1)}")
test("gap_type is 'next_month_settlement'",
     (gap1["gap_type"] == "next_month_settlement").all())

# ── GAP 2: Rounding difference ─────────────────────────────────────────────
print("\n[GAP 2] Rounding Difference")
gap2 = detect_rounding_differences(txn, settle)
test("TXN009 is flagged for rounding difference",
     "TXN009" in gap2["txn_id"].values)
test("Exactly 1 rounding difference found",
     len(gap2) == 1,
     f"Found {len(gap2)}")
test("gap_type is 'rounding_difference'",
     (gap2["gap_type"] == "rounding_difference").all())
if len(gap2) > 0:
    diff = abs(gap2.iloc[0]["amount"] - gap2.iloc[0]["settled_amount"])
    test("Rounding diff is > 0.005",
         diff > 0.005,
         f"Diff was {diff}")

# ── GAP 3: Duplicate settlement ────────────────────────────────────────────
print("\n[GAP 3] Duplicate Settlement")
gap3 = detect_duplicates(settle)
test("TXN003 is flagged as duplicate",
     "TXN003" in gap3["txn_id"].values)
test("Exactly 1 duplicate txn_id group found",
     len(gap3) == 1,
     f"Found {len(gap3)}")
test("gap_type is 'duplicate_settlement'",
     (gap3["gap_type"] == "duplicate_settlement").all())

# ── GAP 4: Orphan refund ───────────────────────────────────────────────────
print("\n[GAP 4] Orphan Refund")
gap4 = detect_orphan_refunds(txn, settle)
test("TXN_REF_999 is flagged as orphan refund",
     "TXN_REF_999" in gap4["txn_id"].values)
test("Exactly 1 orphan refund found",
     len(gap4) == 1,
     f"Found {len(gap4)}")
test("gap_type is 'orphan_refund'",
     (gap4["gap_type"] == "orphan_refund").all())
if len(gap4) > 0:
    test("Orphan refund has negative amount",
         gap4.iloc[0]["settled_amount"] < 0,
         f"Amount was {gap4.iloc[0]['settled_amount']}")

# ── Overall totals ──────────────────────────────────────────────────────────
print("\n[TOTAL] Combined gap count")
all_gaps = pd.concat([gap1, gap2, gap3, gap4], ignore_index=True)
test("Total of 4 distinct gap records found",
     len(all_gaps) == 4,
     f"Found {len(all_gaps)}")

# ── Result ──────────────────────────────────────────────────────────────────
print("\n" + "=" * 55)
print(f"  Results: {pass_count} passed, {fail_count} failed")
print("=" * 55 + "\n")

if fail_count > 0:
    sys.exit(1)
