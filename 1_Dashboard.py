"""
pages/1_Dashboard.py
---------------------
Executive dashboard: KPI cards + charts.
"""

import streamlit as st
import pandas as pd
from database.connection import get_connection
from modules.inventory import get_inventory_value
from modules.orders import (
    get_all_orders,
    get_order_status_counts,
    get_orders_by_channel,
    get_top_selling_products,
)
from modules.products import get_low_stock_products

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
st.title("📊 Dashboard")
st.markdown("---")

# ── KPI row ──────────────────────────────────────────────────────────────────
orders       = get_all_orders()
all_orders   = get_all_orders()
active_orders = [o for o in all_orders if o["status"] != "Cancelled"]

total_orders   = len(all_orders)
total_revenue  = sum(o["total_amount"] for o in active_orders)
inventory_val  = get_inventory_value()
low_stock_cnt  = len(get_low_stock_products())

col1, col2, col3, col4 = st.columns(4)
col1.metric("🛍️ Total Orders",     total_orders)
col2.metric("💰 Total Revenue",    f"₹{total_revenue:,.2f}")
col3.metric("📦 Inventory Value",  f"₹{inventory_val:,.2f}")
col4.metric("⚠️ Low Stock Items",  low_stock_cnt,
            delta=f"-{low_stock_cnt} need restock" if low_stock_cnt else None,
            delta_color="inverse")

st.markdown("---")

# ── Row 2: Orders by Channel + Orders by Status ───────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Orders by Channel")
    channel_data = get_orders_by_channel()
    if channel_data:
        df_ch = pd.DataFrame(channel_data)
        df_ch.columns = ["Channel", "Orders", "Revenue"]
        st.bar_chart(df_ch.set_index("Channel")["Orders"])
        st.dataframe(df_ch, use_container_width=True, hide_index=True)
    else:
        st.info("No order data yet.")

with col_right:
    st.subheader("Orders by Status")
    status_counts = get_order_status_counts()
    df_st = pd.DataFrame(
        [{"Status": k, "Count": v} for k, v in status_counts.items() if v > 0]
    )
    if not df_st.empty:
        st.bar_chart(df_st.set_index("Status")["Count"])
        st.dataframe(df_st, use_container_width=True, hide_index=True)
    else:
        st.info("No orders yet.")

st.markdown("---")

# ── Row 3: Top Selling Products + Low Stock Alert ─────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("🏆 Top Selling Products")
    top = get_top_selling_products(5)
    if top:
        df_top = pd.DataFrame(top)
        df_top.columns = ["Product", "SKU", "Units Sold", "Revenue"]
        df_top["Revenue"] = df_top["Revenue"].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df_top, use_container_width=True, hide_index=True)
    else:
        st.info("No sales data yet.")

with col_b:
    st.subheader("⚠️ Low Stock Alerts")
    low = get_low_stock_products()
    if low:
        df_low = pd.DataFrame([dict(r) for r in low])[
            ["sku", "name", "stock", "reorder_point"]
        ]
        df_low.columns = ["SKU", "Product", "Stock", "Reorder Point"]
        # Colour rows red where out of stock
        def highlight_row(row):
            color = "background-color: #ffe0e0" if row["Stock"] == 0 else "background-color: #fff3cd"
            return [color] * len(row)
        st.dataframe(
            df_low.style.apply(highlight_row, axis=1),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("All products are adequately stocked! ✅")

st.markdown("---")

# ── Row 4: Recent orders table ────────────────────────────────────────────
st.subheader("🕐 Recent Orders (Last 10)")
recent = all_orders[:10]
if recent:
    df_recent = pd.DataFrame(recent)[
        ["id", "channel", "status", "total_amount", "created_at"]
    ]
    df_recent.columns = ["Order ID", "Channel", "Status", "Amount", "Created At"]
    df_recent["Amount"] = df_recent["Amount"].apply(lambda x: f"₹{x:,.2f}")
    st.dataframe(df_recent, use_container_width=True, hide_index=True)
else:
    st.info("No orders yet.")
