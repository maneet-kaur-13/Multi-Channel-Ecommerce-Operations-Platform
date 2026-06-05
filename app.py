"""
app.py
------
Entry point for the Multi-Channel Ecommerce Operations Platform.
Streamlit automatically picks up pages/ directory for navigation.

Run with:  streamlit run app.py
"""

import streamlit as st
from database.schema import init_db

# ── Page config (must be first Streamlit call) ──────────────────────────────
st.set_page_config(
    page_title="Ecommerce Ops Platform",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── One-time DB initialisation ───────────────────────────────────────────────
init_db()

# ── Landing / home screen ────────────────────────────────────────────────────
st.title("🛒 Multi-Channel Ecommerce Operations Platform")
st.markdown(
    """
    Welcome! Use the **sidebar** to navigate between modules.

    | Module | Description |
    |--------|-------------|
    | 📊 Dashboard | KPIs, charts, top products |
    | 📦 Products | PIM — add, edit, search, delete |
    | 🏭 Inventory | IMS — stock levels, alerts, restock |
    | 🛍️ Orders | OMS — create orders, update status |
    | 🚚 Fulfillment | WMS — order pipeline & lifecycle |

    ---
    *Built with Python · SQLite · Streamlit*
    """
)

st.info("👈 Select a page from the sidebar to get started.")
