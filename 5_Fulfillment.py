"""
pages/5_Fulfillment.py
-----------------------
Fulfillment Workflow (Basic WMS):
  - Visual pipeline: New → Processing → Packed → Shipped → Delivered
  - Order counts per stage
  - Cancelled orders sidebar
  - Quick status advance from this page
"""

import streamlit as st
import pandas as pd
from modules.fulfillment import (
    get_pipeline_summary,
    get_cancelled_orders,
    get_fulfillment_metrics,
    PIPELINE_STAGES,
)
from modules.orders import update_order_status, VALID_TRANSITIONS

st.set_page_config(page_title="Fulfillment", page_icon="🚚", layout="wide")
st.title("🚚 Fulfillment Workflow (WMS)")
st.markdown("---")

# ── Metrics strip ─────────────────────────────────────────────────────────────
metrics = get_fulfillment_metrics()
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("In Pipeline",        metrics["in_pipeline"])
c2.metric("Delivered",          metrics["delivered"])
c3.metric("Cancelled",          metrics["cancelled"])
c4.metric("Avg Order Value",    f"₹{metrics['avg_order_value']:,.2f}")
c5.metric("Cancellation Rate",  f"{metrics['cancellation_rate']}%",
          delta=f"{metrics['cancellation_rate']}%" if metrics["cancellation_rate"] > 10 else None,
          delta_color="inverse")

st.markdown("---")

# ── Visual Pipeline ───────────────────────────────────────────────────────────
st.subheader("📦 Order Pipeline")

STAGE_ICONS = {
    "New":        "🆕",
    "Processing": "⚙️",
    "Packed":     "📦",
    "Shipped":    "🚚",
    "Delivered":  "✅",
}
STAGE_COLORS = {
    "New":        "#dbeafe",
    "Processing": "#fef9c3",
    "Packed":     "#ede9fe",
    "Shipped":    "#d1fae5",
    "Delivered":  "#bbf7d0",
}

pipeline = get_pipeline_summary()

# Draw pipeline as columns with arrows between
cols = st.columns(len(PIPELINE_STAGES) * 2 - 1)
col_idx = 0
for i, stage_data in enumerate(pipeline):
    stage = stage_data["stage"]
    count = stage_data["count"]
    icon  = STAGE_ICONS[stage]
    color = STAGE_COLORS[stage]

    with cols[col_idx]:
        st.markdown(
            f"""
            <div style="
                background:{color};
                border-radius:12px;
                padding:16px 8px;
                text-align:center;
                border: 1px solid #ccc;
            ">
                <div style="font-size:2rem">{icon}</div>
                <div style="font-weight:700;font-size:1rem">{stage}</div>
                <div style="font-size:2rem;font-weight:800;color:#333">{count}</div>
                <div style="font-size:0.75rem;color:#666">order(s)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    col_idx += 1

    # Arrow between stages
    if i < len(pipeline) - 1:
        with cols[col_idx]:
            st.markdown(
                """<div style="text-align:center;font-size:2rem;padding-top:30px">→</div>""",
                unsafe_allow_html=True,
            )
        col_idx += 1

st.markdown("---")

# ── Stage Details (expandable sections) ──────────────────────────────────────
st.subheader("📋 Orders by Stage")

for stage_data in pipeline:
    stage  = stage_data["stage"]
    orders = stage_data["orders"]
    icon   = STAGE_ICONS[stage]
    color  = STAGE_COLORS[stage]
    label  = f"{icon} {stage}  ({len(orders)} orders)"

    with st.expander(label, expanded=(len(orders) > 0 and stage in ("New", "Processing"))):
        if not orders:
            st.write("No orders in this stage.")
        else:
            for order in orders:
                col_info, col_action = st.columns([4, 2])
                with col_info:
                    st.markdown(
                        f"**Order #{order['id']}** | {order['channel']} | "
                        f"₹{order['total_amount']:,.2f} | *{order['created_at']}*"
                    )
                with col_action:
                    # Show the next valid status as a quick-advance button
                    transitions = VALID_TRANSITIONS.get(stage, [])
                    next_stages = [t for t in transitions if t != "Cancelled"]
                    if next_stages:
                        next_stage = next_stages[0]
                        btn_key = f"advance_{order['id']}_{stage}"
                        if st.button(f"→ {next_stage}", key=btn_key):
                            ok, msg = update_order_status(order["id"], next_stage)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                    else:
                        st.write("—")

st.markdown("---")

# ── Cancelled Orders ──────────────────────────────────────────────────────────
cancelled = get_cancelled_orders()
with st.expander(f"❌ Cancelled Orders ({len(cancelled)})", expanded=False):
    if not cancelled:
        st.write("No cancelled orders.")
    else:
        df_can = pd.DataFrame(cancelled)[
            ["id", "channel", "total_amount", "created_at", "updated_at"]
        ]
        df_can.columns = ["Order ID", "Channel", "Amount (₹)", "Created At", "Cancelled At"]
        df_can["Amount (₹)"] = df_can["Amount (₹)"].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df_can, use_container_width=True, hide_index=True)
