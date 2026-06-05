"""
pages/4_Orders.py
------------------
Order Management (OMS):
  - Create new orders (multi-item, multi-channel)
  - Browse and filter all orders
  - View order details
  - Update order status
"""

import streamlit as st
import pandas as pd
from modules.orders import (
    get_all_orders,
    get_order_detail,
    create_order,
    update_order_status,
    CHANNELS,
    ORDER_STATUSES,
    VALID_TRANSITIONS,
)
from modules.products import get_product_options

st.set_page_config(page_title="Orders", page_icon="🛍️", layout="wide")
st.title("🛍️ Order Management (OMS)")
st.markdown("---")

tab_list, tab_create, tab_detail = st.tabs(
    ["📋 All Orders", "➕ Create Order", "🔍 Order Detail & Status Update"]
)


# ── TAB 1: Order List ─────────────────────────────────────────────────────────
with tab_list:
    st.subheader("All Orders")

    col_st, col_ch = st.columns(2)
    with col_st:
        status_filter  = st.selectbox("Filter by Status",  ["All"] + ORDER_STATUSES, key="st_f")
    with col_ch:
        channel_filter = st.selectbox("Filter by Channel", ["All"] + CHANNELS,       key="ch_f")

    orders = get_all_orders(
        status_filter  = None if status_filter  == "All" else status_filter,
        channel_filter = None if channel_filter == "All" else channel_filter,
    )

    if orders:
        df = pd.DataFrame(orders)[
            ["id", "channel", "status", "total_amount", "item_count", "created_at", "updated_at"]
        ]
        df.columns = ["Order ID", "Channel", "Status", "Amount (₹)", "Items", "Created At", "Updated At"]
        df["Amount (₹)"] = df["Amount (₹)"].apply(lambda x: f"₹{x:,.2f}")

        STATUS_COLORS = {
            "New":        "#dbeafe",
            "Processing": "#fef9c3",
            "Packed":     "#ede9fe",
            "Shipped":    "#d1fae5",
            "Delivered":  "#bbf7d0",
            "Cancelled":  "#fee2e2",
        }

        def colour_status(row):
            color = STATUS_COLORS.get(row["Status"], "")
            return [f"background-color: {color}"] * len(row)

        st.dataframe(
            df.style.apply(colour_status, axis=1),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Showing {len(orders)} order(s).")
    else:
        st.info("No orders match the selected filters.")


# ── TAB 2: Create Order ───────────────────────────────────────────────────────
with tab_create:
    st.subheader("Create New Order")

    available_products = get_product_options()
    if not available_products:
        st.warning("No products with stock available. Please restock first.")
    else:
        channel = st.selectbox("Sales Channel", CHANNELS, key="new_channel")
        st.markdown("#### Order Items")
        st.caption("Add up to 5 line items. Set quantity to 0 to skip a row.")

        # Dynamic product map for the dropdowns
        prod_map = {f"[{p['sku']}] {p['name']} — ₹{p['price']} (Stock: {p['stock']})": p
                    for p in available_products}
        prod_labels = list(prod_map.keys())

        # Collect items via a simple repeated selectbox pattern (up to 5 rows)
        items_input = []
        for i in range(5):
            c1, c2 = st.columns([4, 1])
            with c1:
                label = st.selectbox(f"Product {i+1}", ["— Select —"] + prod_labels,
                                     key=f"prod_{i}")
            with c2:
                qty = st.number_input(f"Qty {i+1}", min_value=0, step=1, key=f"qty_{i}")

            if label != "— Select —" and qty > 0:
                p = prod_map[label]
                items_input.append({
                    "product_id": p["id"],
                    "quantity":   qty,
                    "unit_price": p["price"],
                    "_name":      p["name"],
                    "_stock":     p["stock"],
                })

        # Preview
        if items_input:
            st.markdown("**Order Preview:**")
            total = sum(i["quantity"] * i["unit_price"] for i in items_input)
            for item in items_input:
                st.write(f"• {item['_name']}  ×  {item['quantity']}  =  ₹{item['quantity'] * item['unit_price']:,.2f}")
            st.write(f"**Total: ₹{total:,.2f}**")

        if st.button("Place Order", type="primary", disabled=not items_input):
            clean_items = [
                {"product_id": i["product_id"], "quantity": i["quantity"], "unit_price": i["unit_price"]}
                for i in items_input
            ]
            ok, msg, oid = create_order(channel, clean_items)
            if ok:
                st.success(msg)
                st.balloons()
            else:
                st.error(msg)


# ── TAB 3: Order Detail & Status Update ──────────────────────────────────────
with tab_detail:
    st.subheader("Order Detail & Status Update")

    order_id_input = st.number_input("Enter Order ID", min_value=1, step=1, value=1)

    if st.button("Load Order"):
        order, items = get_order_detail(int(order_id_input))
        if order is None:
            st.error("Order not found.")
        else:
            st.session_state["loaded_order"] = order
            st.session_state["loaded_items"] = items

    if "loaded_order" in st.session_state:
        order = st.session_state["loaded_order"]
        items = st.session_state["loaded_items"]

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Order ID",    f"#{order['id']}")
        col2.metric("Channel",     order["channel"])
        col3.metric("Status",      order["status"])
        col4.metric("Total",       f"₹{order['total_amount']:,.2f}")

        st.markdown(f"**Created:** {order['created_at']}  |  **Updated:** {order['updated_at']}")

        st.markdown("**Line Items:**")
        if items:
            df_items = pd.DataFrame(items)[
                ["sku", "product_name", "quantity", "unit_price"]
            ]
            df_items.columns = ["SKU", "Product", "Qty", "Unit Price (₹)"]
            df_items["Unit Price (₹)"] = df_items["Unit Price (₹)"].apply(lambda x: f"₹{x:,.2f}")
            st.dataframe(df_items, use_container_width=True, hide_index=True)

        # Status update
        st.markdown("---")
        st.markdown("**Update Status:**")
        allowed = VALID_TRANSITIONS.get(order["status"], [])
        if not allowed:
            st.info(f"Order is in terminal state: **{order['status']}**. No further updates allowed.")
        else:
            new_status = st.selectbox("Move to", allowed)
            if new_status == "Cancelled":
                st.warning("⚠️ Cancelling will restore inventory for all items.")
            if st.button("Update Status", type="primary"):
                ok, msg = update_order_status(order["id"], new_status)
                if ok:
                    st.success(msg)
                    # Refresh cached order
                    updated_order, _ = get_order_detail(order["id"])
                    st.session_state["loaded_order"] = updated_order
                    st.rerun()
                else:
                    st.error(msg)
