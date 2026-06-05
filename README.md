# Multi-Channel Ecommerce Operations Platform

A lightweight, resume-worthy ecommerce operations simulation built with **Python + SQLite + Streamlit**.

Demonstrates concepts from real-world tools like PIM, OMS, IMS, and WMS — without any cloud infrastructure, auth, or over-engineering.

---

## Features

| Module | Concepts Demonstrated |
|--------|----------------------|
| 📦 **Product Catalog (PIM)** | CRUD, SKU management, category filtering, search |
| 🏭 **Inventory Management (IMS)** | Stock tracking, low-stock alerts, restock workflow, audit log |
| 🛍️ **Order Management (OMS)** | Multi-channel order creation, atomic inventory deduction, status lifecycle |
| 🚚 **Fulfillment Workflow (WMS)** | Order pipeline visualization, stage advancement, cancellation |
| 📊 **Dashboard** | KPIs, revenue, top products, orders by channel/status |

---

## Tech Stack

- **Python 3.10+**
- **SQLite** — single-file database, zero setup
- **Streamlit** — multi-page web UI
- **Pandas** — data display and manipulation

---

## Project Structure

```
ecommerce_platform/
├── app.py                   # Entry point & DB init
├── requirements.txt
├── README.md
├── data/
│   └── ecommerce.db         # Auto-created on first run
├── database/
│   ├── connection.py        # DB connection helper
│   └── schema.py            # Table creation + seed data
├── modules/
│   ├── products.py          # PIM business logic
│   ├── inventory.py         # IMS business logic
│   ├── orders.py            # OMS business logic
│   └── fulfillment.py       # WMS business logic
└── pages/
    ├── 1_Dashboard.py
    ├── 2_Products.py
    ├── 3_Inventory.py
    ├── 4_Orders.py
    └── 5_Fulfillment.py
```

---

## Database Schema

```sql
products (id, sku, name, category, price, stock, reorder_point, created_at)
orders   (id, channel, status, total_amount, created_at, updated_at)
order_items (id, order_id, product_id, quantity, unit_price)
inventory_log (id, product_id, change_type, quantity_change, note, created_at)
```

---

## Setup & Run

### 1. Clone / download the project

```bash
git clone <your-repo-url>
cd ecommerce_platform
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Activate:
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
streamlit run app.py
```

The browser opens automatically at **http://localhost:8501**.

The SQLite database (`data/ecommerce.db`) and seed data are created automatically on the first run.

---

## Sample Data

10 products across 4 categories (Electronics, Fitness, Kitchen, Stationery), 8 seed orders across Amazon / Shopify / Flipkart, and a full inventory log are loaded automatically.

---

## Order Status Workflow

```
New → Processing → Packed → Shipped → Delivered
 ↓         ↓          ↓        ↓
           Cancelled (from any active state)
```

Cancelling an order automatically **restores inventory** for all line items.

---

## Key Design Decisions

- **No authentication** — single-user local tool
- **No ORM** — raw SQLite with parameterised queries (demonstrates SQL knowledge)
- **Atomic transactions** — order creation deducts stock in a single DB transaction; if any item fails, everything rolls back
- **Modular layout** — business logic lives in `modules/`, UI in `pages/`, DB in `database/`

---

## Resume Talking Points

- Implemented a multi-module ecommerce operations platform simulating PIM, OMS, IMS, and WMS workflows
- Designed a normalised SQLite schema with foreign key constraints and audit logging
- Built atomic inventory deduction with SQLite transactions to prevent overselling
- Created a real-time fulfillment pipeline UI with one-click status advancement
- Developed a multi-channel order management system supporting Amazon, Shopify, and Flipkart

---

*Built in ~5 days as a portfolio / learning project.*
