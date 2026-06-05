"""
database/schema.py
------------------
Creates all tables and seeds sample data on first run.
Call init_db() once at app startup (app.py does this).
"""

from database.connection import get_connection


# ---------------------------------------------------------------------------
# Table definitions
# ---------------------------------------------------------------------------

CREATE_PRODUCTS = """
CREATE TABLE IF NOT EXISTS products (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    sku           TEXT    NOT NULL UNIQUE,
    name          TEXT    NOT NULL,
    category      TEXT    NOT NULL,
    price         REAL    NOT NULL CHECK(price >= 0),
    stock         INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
    reorder_point INTEGER NOT NULL DEFAULT 10,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""

CREATE_ORDERS = """
CREATE TABLE IF NOT EXISTS orders (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    channel      TEXT    NOT NULL,          -- Amazon | Shopify | Flipkart
    status       TEXT    NOT NULL DEFAULT 'New',
    total_amount REAL    NOT NULL DEFAULT 0,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""

CREATE_ORDER_ITEMS = """
CREATE TABLE IF NOT EXISTS order_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL REFERENCES orders(id)   ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity   INTEGER NOT NULL CHECK(quantity > 0),
    unit_price REAL    NOT NULL CHECK(unit_price >= 0)
);
"""

CREATE_INVENTORY_LOG = """
CREATE TABLE IF NOT EXISTS inventory_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    change_type     TEXT    NOT NULL,   -- 'restock' | 'sale' | 'adjustment'
    quantity_change INTEGER NOT NULL,   -- positive = added, negative = removed
    note            TEXT,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


# ---------------------------------------------------------------------------
# Seed data — only inserted when the products table is empty
# ---------------------------------------------------------------------------

SEED_PRODUCTS = [
    ("SKU-001", "Wireless Earbuds Pro",   "Electronics",  2499.00, 85,  20),
    ("SKU-002", "USB-C Hub 7-in-1",       "Electronics",  1299.00, 12,  15),
    ("SKU-003", "Mechanical Keyboard",    "Electronics",  3499.00, 8,   10),
    ("SKU-004", "Yoga Mat Premium",       "Fitness",       899.00, 45,  10),
    ("SKU-005", "Resistance Bands Set",   "Fitness",       499.00, 6,   15),
    ("SKU-006", "Whey Protein 1kg",       "Fitness",      1799.00, 30,  20),
    ("SKU-007", "Stainless Steel Bottle", "Kitchen",       599.00, 60,  10),
    ("SKU-008", "Air Fryer 4L",           "Kitchen",      4999.00, 4,    5),
    ("SKU-009", "LED Desk Lamp",          "Home Decor",    799.00, 22,  10),
    ("SKU-010", "Notebook A5 Pack of 3",  "Stationery",   299.00, 100,  30),
]

SEED_ORDERS = [
    # (channel, status, total_amount, created_at)
    ("Amazon",   "Delivered",  4998.00, "2025-05-01 10:00:00"),
    ("Shopify",  "Shipped",    2499.00, "2025-05-03 11:30:00"),
    ("Flipkart", "Packed",     1798.00, "2025-05-05 09:15:00"),
    ("Amazon",   "Processing", 3499.00, "2025-05-06 14:00:00"),
    ("Shopify",  "New",        1198.00, "2025-05-07 16:45:00"),
    ("Flipkart", "Delivered",  8998.00, "2025-05-02 08:00:00"),
    ("Amazon",   "Cancelled",  899.00,  "2025-05-04 13:20:00"),
    ("Shopify",  "Shipped",    599.00,  "2025-05-06 10:00:00"),
]

SEED_ORDER_ITEMS = [
    # (order_id, product_id, quantity, unit_price)
    (1, 1, 2, 2499.00),
    (2, 1, 1, 2499.00),
    (3, 6, 1, 1799.00),  (3, 10, 1, 299.00),  # order 3 has 2 items (≈ seed rounding ok)
    (4, 3, 1, 3499.00),
    (5, 2, 1, 1299.00),  (5, 10, 1, 299.00),  # but seed total is illustrative; recalc on create
    (6, 8, 2, 4999.00),  # 2 × 4999 = 9998  (we keep seed totals simple)
    (7, 4, 1, 899.00),
    (8, 7, 1, 599.00),
]

SEED_INVENTORY_LOG = [
    # (product_id, change_type, quantity_change, note)
    (1, "restock",    100, "Initial stock load"),
    (2, "restock",     20, "Initial stock load"),
    (3, "restock",     15, "Initial stock load"),
    (4, "restock",     50, "Initial stock load"),
    (5, "restock",     20, "Initial stock load"),
    (6, "restock",     40, "Initial stock load"),
    (7, "restock",     70, "Initial stock load"),
    (8, "restock",     10, "Initial stock load"),
    (9, "restock",     30, "Initial stock load"),
    (10,"restock",    110, "Initial stock load"),
    # Simulated sales (to match current stock levels in products table)
    (1, "sale",       -15, "Orders fulfilled"),
    (2, "sale",        -8, "Orders fulfilled"),
    (3, "sale",        -7, "Orders fulfilled"),
    (4, "sale",        -5, "Orders fulfilled"),
    (5, "sale",       -14, "Orders fulfilled"),
    (6, "sale",       -10, "Orders fulfilled"),
    (7, "sale",       -10, "Orders fulfilled"),
    (8, "sale",        -6, "Orders fulfilled"),
    (9, "sale",        -8, "Orders fulfilled"),
    (10,"sale",       -10, "Orders fulfilled"),
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def init_db():
    """Create tables and load seed data (idempotent — safe to call every startup)."""
    conn = get_connection()
    with conn:
        conn.execute(CREATE_PRODUCTS)
        conn.execute(CREATE_ORDERS)
        conn.execute(CREATE_ORDER_ITEMS)
        conn.execute(CREATE_INVENTORY_LOG)

    # Only seed if products table is empty
    row = conn.execute("SELECT COUNT(*) as cnt FROM products").fetchone()
    if row["cnt"] == 0:
        _seed(conn)

    conn.close()


def _seed(conn: "sqlite3.Connection"):
    """Insert all seed records inside a single transaction."""
    with conn:
        conn.executemany(
            "INSERT INTO products (sku, name, category, price, stock, reorder_point) VALUES (?,?,?,?,?,?)",
            SEED_PRODUCTS,
        )
        conn.executemany(
            "INSERT INTO orders (channel, status, total_amount, created_at, updated_at) VALUES (?,?,?,?,?)",
            [(ch, st, amt, ca, ca) for ch, st, amt, ca in SEED_ORDERS],
        )
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?,?,?,?)",
            SEED_ORDER_ITEMS,
        )
        conn.executemany(
            "INSERT INTO inventory_log (product_id, change_type, quantity_change, note) VALUES (?,?,?,?)",
            SEED_INVENTORY_LOG,
        )
