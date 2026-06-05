"""
pages/2_Products.py
--------------------
Product Information Management (PIM):
  - Search / browse products
  - Add new product
  - Edit existing product
  - Delete product
"""

import streamlit as st
import pandas as pd
from modules.products import (
    get_all_products,
    search_products,
    add_product,
    update_product,
    delete_product,
    get_categories,
)

st.set_page_config(page_title="Products", page_icon="📦", layout="wide")
st.title("📦 Product Catalog (PIM)")
st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_browse, tab_add, tab_edit, tab_delete = st.tabs(
    ["🔍 Browse / Search", "➕ Add Product", "✏️ Edit Product", "🗑️ Delete Product"]
)


# ── TAB 1: Browse & Search ────────────────────────────────────────────────────
with tab_browse:
    st.subheader("Product Catalog")

    col_search, col_filter = st.columns([3, 1])
    with col_search:
        query = st.text_input("Search by SKU, Name, or Category", placeholder="e.g. Wireless")
    with col_filter:
        cats = ["All"] + get_categories()
        cat_filter = st.selectbox("Category", cats)

    if query:
        products = search_products(query)
    else:
        products = get_all_products()

    # Apply category filter client-side
    if cat_filter != "All":
        products = [p for p in products if dict(p)["category"] == cat_filter]

    if products:
        df = pd.DataFrame([dict(p) for p in products])[
            ["sku", "name", "category", "price", "stock", "reorder_point", "created_at"]
        ]
        df.columns = ["SKU", "Name", "Category", "Price (₹)", "Stock", "Reorder Point", "Created At"]

        # Highlight low-stock rows
        def highlight_stock(row):
            if row["Stock"] == 0:
                return ["background-color: #ffe0e0"] * len(row)
            elif row["Stock"] <= row["Reorder Point"]:
                return ["background-color: #fff3cd"] * len(row)
            return [""] * len(row)

        st.dataframe(
            df.style.apply(highlight_stock, axis=1),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Showing {len(products)} product(s). 🔴 Out of stock  🟡 Low stock")
    else:
        st.info("No products found.")


# ── TAB 2: Add Product ────────────────────────────────────────────────────────
with tab_add:
    st.subheader("Add New Product")

    with st.form("form_add_product", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            sku      = st.text_input("SKU *",           placeholder="e.g. SKU-011")
            name     = st.text_input("Product Name *",  placeholder="e.g. Smart Watch")
            category = st.text_input("Category *",      placeholder="e.g. Electronics")
        with col2:
            price         = st.number_input("Price (₹) *",        min_value=0.0, step=0.01, format="%.2f")
            stock         = st.number_input("Initial Stock *",      min_value=0,  step=1)
            reorder_point = st.number_input("Reorder Point *",      min_value=0,  step=1, value=10)

        submitted = st.form_submit_button("Add Product", type="primary")
        if submitted:
            if not sku or not name or not category:
                st.error("SKU, Name, and Category are required.")
            else:
                ok, msg = add_product(sku, name, category, price, stock, reorder_point)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)


# ── TAB 3: Edit Product ───────────────────────────────────────────────────────
with tab_edit:
    st.subheader("Edit Existing Product")

    all_products = get_all_products()
    if not all_products:
        st.info("No products available.")
    else:
        # Build a dict {display_label -> product_dict}
        product_map = {
            f"[{dict(p)['sku']}] {dict(p)['name']}": dict(p)
            for p in all_products
        }
        selected_label = st.selectbox("Select Product to Edit", list(product_map.keys()))
        prod = product_map[selected_label]

        with st.form("form_edit_product"):
            st.write(f"**SKU:** {prod['sku']} *(SKU cannot be changed)*")
            col1, col2 = st.columns(2)
            with col1:
                new_name     = st.text_input("Product Name",   value=prod["name"])
                new_category = st.text_input("Category",       value=prod["category"])
            with col2:
                new_price    = st.number_input("Price (₹)",    value=float(prod["price"]),
                                               min_value=0.0, step=0.01, format="%.2f")
                new_reorder  = st.number_input("Reorder Point", value=int(prod["reorder_point"]),
                                               min_value=0, step=1)

            st.info(f"Current Stock: **{prod['stock']}** units  "
                    f"*(use Inventory page to restock)*")

            submitted = st.form_submit_button("Save Changes", type="primary")
            if submitted:
                if not new_name or not new_category:
                    st.error("Name and Category are required.")
                else:
                    ok, msg = update_product(
                        prod["id"], new_name, new_category, new_price, new_reorder
                    )
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)


# ── TAB 4: Delete Product ─────────────────────────────────────────────────────
with tab_delete:
    st.subheader("Delete Product")
    st.warning("⚠️ Products with existing orders cannot be deleted.")

    all_products = get_all_products()
    if not all_products:
        st.info("No products available.")
    else:
        product_map = {
            f"[{dict(p)['sku']}] {dict(p)['name']}": dict(p)
            for p in all_products
        }
        selected_label = st.selectbox("Select Product to Delete", list(product_map.keys()),
                                      key="delete_select")
        prod = product_map[selected_label]

        st.markdown(
            f"**Name:** {prod['name']}  |  **SKU:** {prod['sku']}  |  "
            f"**Stock:** {prod['stock']}  |  **Price:** ₹{prod['price']}"
        )

        confirm = st.checkbox("I understand this action is irreversible.")
        if st.button("Delete Product", type="primary", disabled=not confirm):
            ok, msg = delete_product(prod["id"])
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
