"""
pages/3_Inventory.py
---------------------
Inventory Management (IMS):
  - Full inventory table with status badges
  - Low-stock alert panel
  - Restock form
  - Inventory history log
"""

import streamlit as st
import pandas as pd
from modules.inventory import (
    get_inventory_summary,
    get_inventory_log,
    get_inventory_value,
    restock_product,
)
from modules.products import get_low_stock_products, get_all_products

st.set_page_config(page_title="Inventory", page_icon="🏭", layout="wide")
st.title("🏭 Inventory Management (IMS)")
st.markdown("---")

# ── KPI strip ─────────────────────────────────────────────────────────────────
summary  = get_inventory_summary()
low_cnt  = sum(1 for p in summary if p["status"] in ("Low Stock", "Out of Stock"))
out_cnt  = sum(1 for p in summary if p["status"] == "Out of Stock")
inv_val  = get_inventory_value()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total SKUs",       len(summary))
c2.metric("Inventory Value",  f"₹{inv_val:,.2f}")
c3.metric("Low Stock SKUs",   low_cnt,  delta=f"{low_cnt} need attention" if low_cnt else None, delta_color="inverse")
c4.metric("Out of Stock",     out_cnt,  delta=f"{out_cnt} critical" if out_cnt else None,       delta_color="inverse")

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_inventory, tab_alerts, tab_restock, tab_log = st.tabs(
    ["📋 Inventory Table", "⚠️ Low Stock Alerts", "🔄 Restock Product", "📜 History Log"]
)


# ── TAB 1: Full Inventory Table ───────────────────────────────────────────────
with tab_inventory:
    st.subheader("Current Stock Levels")

    if summary:
        df = pd.DataFrame(summary)[
            ["sku", "name", "category", "price", "stock", "reorder_point", "status"]
        ]
        df.columns = ["SKU", "Name", "Category", "Price (₹)", "Stock", "Reorder Point", "Status"]

        def colour_status(row):
            if row["Status"] == "Out of Stock":
                return ["background-color: #ffe0e0"] * len(row)
            elif row["Status"] == "Low Stock":
                return ["background-color: #fff3cd"] * len(row)
            return ["background-color: #e6ffe6"] * len(row)

        st.dataframe(
            df.style.apply(colour_status, axis=1),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No products found.")


# ── TAB 2: Low Stock Alerts ───────────────────────────────────────────────────
with tab_alerts:
    st.subheader("⚠️ Products Requiring Attention")
    low_products = get_low_stock_products()

    if not low_products:
        st.success("🎉 All products are well stocked!")
    else:
        for p in [dict(r) for r in low_products]:
            deficit = p["reorder_point"] - p["stock"]
            if p["stock"] == 0:
                badge = "🔴 OUT OF STOCK"
                colour = "#ffe0e0"
            else:
                badge = "🟡 LOW STOCK"
                colour = "#fff3cd"

            with st.container():
                st.markdown(
                    f"""
                    <div style="background:{colour};padding:10px 16px;border-radius:8px;margin-bottom:8px">
                        <b>{badge}</b> — <b>{p['name']}</b> ({p['sku']})<br>
                        Stock: <b>{p['stock']}</b> | Reorder Point: <b>{p['reorder_point']}</b>
                        | Deficit: <b>{deficit}</b> units
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


# ── TAB 3: Restock ────────────────────────────────────────────────────────────
with tab_restock:
    st.subheader("Restock a Product")

    all_prods = get_all_products()
    if not all_prods:
        st.info("No products available.")
    else:
        product_map = {
            f"[{dict(p)['sku']}] {dict(p)['name']} (Stock: {dict(p)['stock']})": dict(p)
            for p in all_prods
        }
        selected = st.selectbox("Select Product", list(product_map.keys()))
        prod = product_map[selected]

        with st.form("form_restock", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                qty  = st.number_input("Quantity to Add", min_value=1, step=1, value=50)
            with col2:
                note = st.text_input("Note (optional)", placeholder="e.g. Supplier delivery batch #42")

            submitted = st.form_submit_button("Restock", type="primary")
            if submitted:
                ok, msg = restock_product(prod["id"], qty, note)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)


# ── TAB 4: History Log ────────────────────────────────────────────────────────
with tab_log:
    st.subheader("Inventory History Log")

    col_filter, col_limit = st.columns([3, 1])
    with col_filter:
        all_prods = get_all_products()
        filter_options = {"All Products": None}
        filter_options.update({
            f"[{dict(p)['sku']}] {dict(p)['name']}": dict(p)["id"]
            for p in all_prods
        })
        selected_filter = st.selectbox("Filter by Product", list(filter_options.keys()))
    with col_limit:
        limit = st.selectbox("Show last", [50, 100, 200, 500], index=1)

    pid_filter = filter_options[selected_filter]
    log = get_inventory_log(product_id=pid_filter, limit=limit)

    if log:
        df_log = pd.DataFrame(log)[
            ["created_at", "product_name", "sku", "change_type", "quantity_change", "note"]
        ]
        df_log.columns = ["Timestamp", "Product", "SKU", "Type", "Qty Change", "Note"]

        def colour_change(row):
            if row["Qty Change"] > 0:
                return ["", "", "", "", "background-color: #e6ffe6", ""]
            elif row["Qty Change"] < 0:
                return ["", "", "", "", "background-color: #ffe0e0", ""]
            return [""] * len(row)

        st.dataframe(
            df_log.style.apply(colour_change, axis=1),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Showing {len(log)} log entries. 🟢 Added  🔴 Deducted")
    else:
        st.info("No inventory log entries found.")
