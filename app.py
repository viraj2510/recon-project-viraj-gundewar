"""
app.py  —  Payment Reconciliation Dashboard
Deploy: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import sys, os

sys.path.insert(0, os.path.dirname(__file__))

from reconcile import (
    load_data,
    detect_next_month_settlements,
    detect_rounding_differences,
    detect_duplicates,
    detect_orphan_refunds,
)

st.set_page_config(page_title="Payment Reconciliation", page_icon="💳", layout="wide")

st.title("💳 Payment Reconciliation Dashboard")
st.caption("Onelab AI Fitness Assessment — Payments Reconciliation Tool")

# ── File Upload or Default ──────────────────────────────────────────────────
st.sidebar.header("Data Source")
use_default = st.sidebar.checkbox("Use generated test data", value=True)

if use_default:
    txn_path = os.path.join(os.path.dirname(__file__), "transactions.csv")
    set_path = os.path.join(os.path.dirname(__file__), "settlements.csv")
    txn, settle = load_data(txn_path, set_path)
else:
    txn_file = st.sidebar.file_uploader("Upload transactions.csv", type="csv")
    set_file = st.sidebar.file_uploader("Upload settlements.csv", type="csv")
    if txn_file and set_file:
        txn = pd.read_csv(txn_file, parse_dates=["txn_timestamp"])
        settle = pd.read_csv(set_file, parse_dates=["settlement_date"])
    else:
        st.info("Upload both files to begin, or enable test data in the sidebar.")
        st.stop()

# ── Run Reconciliation ──────────────────────────────────────────────────────
gap1 = detect_next_month_settlements(txn, settle)
gap2 = detect_rounding_differences(txn, settle)
gap3 = detect_duplicates(settle)
gap4 = detect_orphan_refunds(txn, settle)
all_gaps = pd.concat([gap1, gap2, gap3, gap4], ignore_index=True)

# ── KPI Cards ───────────────────────────────────────────────────────────────
st.subheader("Summary")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Transactions", len(txn))
c2.metric("Total Settlements", len(settle))
c3.metric("🔴 Total Gaps", len(all_gaps))
c4.metric("Matched Clean", len(txn) - len(all_gaps.dropna(subset=["txn_timestamp"])))
c5.metric("Unresolved $", f"${abs(all_gaps['settled_amount'].dropna().sum()):,.2f}")

st.divider()

# ── Gap Breakdown ────────────────────────────────────────────────────────────
st.subheader("Gap Breakdown")
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🗓 Next-Month Settlements",
    "🔢 Rounding Differences",
    "📋 Duplicate Entries",
    "💸 Orphan Refunds",
    "📄 All Gaps"
])

with tab1:
    st.markdown("**Transactions that settled in a different calendar month.**")
    st.dataframe(gap1, use_container_width=True)

with tab2:
    st.markdown("**Amount mismatches between platform and bank (tolerance > $0.005).**")
    st.dataframe(gap2, use_container_width=True)

with tab3:
    st.markdown("**txn_ids that appear more than once in the settlements file.**")
    st.dataframe(gap3, use_container_width=True)

with tab4:
    st.markdown("**Settlements with no matching transaction — often unmatched refunds.**")
    st.dataframe(gap4, use_container_width=True)

with tab5:
    st.markdown("**All flagged gaps combined.**")
    st.dataframe(all_gaps, use_container_width=True)
    csv = all_gaps.to_csv(index=False).encode()
    st.download_button("⬇️ Download flagged_gaps.csv", csv, "flagged_gaps.csv", "text/csv")

# ── Raw Data ─────────────────────────────────────────────────────────────────
with st.expander("View raw data"):
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**transactions.csv**")
        st.dataframe(txn, use_container_width=True)
    with col2:
        st.markdown("**settlements.csv**")
        st.dataframe(settle, use_container_width=True)

st.divider()
st.caption("⚠️ Production limitations: (1) Assumes single-currency; cross-currency FX gaps are not detected. "
           "(2) txn_id is the sole join key — multi-key matching not supported. "
           "(3) Settlement timing window is hardcoded; international or weekend batches may produce false positives.")
