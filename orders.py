"""
modules/orders.py
------------------
Order Management (OMS) operations:
  - Create orders (deducts inventory atomically)
  - List / filter orders
  - Update order status
  - Cancel orders (restores inventory)
"""

from database.connection import get_connection
from modules.inventory import adjust_stock

# Valid channels and status workflow
CHANNELS = ["Amazon", "Shopify", "Flipkart"]

ORDER_STATUSES = ["New", "Processing", "Packed", "Shipped", "Delivered", "Cancelled"]

# Forward-only status transitions (Cancelled is reachable from any non-Delivered state)
VALID_TRANSITIONS = {
    "New":        ["Processing", "Cancelled"],
    "Processing": ["Packed",     "Cancelled"],
    "Packed":     ["Shipped",    "Cancelled"],
    "Shipped":    ["Delivered",  "Cancelled"],
    "Delivered":  [],            # terminal
    "Cancelled":  [],            # terminal
}


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_all_orders(status_filter: str = None, channel_filter: str = None):
    """
    Return orders (newest first) with optional filters.
    Each row includes computed `item_count`.
    """
    conn = get_connection()
    query = """
        SELECT o.*,
               COUNT(oi.id) as item_count
        FROM orders o
        LEFT JOIN order_items oi ON oi.order_id = o.id
        WHERE 1=1
    """
    params = []
    if status_filter and status_filter != "All":
        query += " AND o.status = ?"
        params.append(status_filter)
    if channel_filter and channel_filter != "All":
        query += " AND o.channel = ?"
        params.append(channel_filter)
    query += " GROUP BY o.id ORDER BY o.created_at DESC"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_order_detail(order_id: int):
    """
    Return (order_row, list_of_item_rows) for a single order.
    Item rows include product name and SKU.
    """
    conn = get_connection()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ?", (order_id,)
    ).fetchone()
    items = conn.execute(
        """SELECT oi.*, p.name as product_name, p.sku
           FROM order_items oi
           JOIN products p ON p.id = oi.product_id
           WHERE oi.order_id = ?""",
        (order_id,),
    ).fetchall()
    conn.close()
    return (dict(order) if order else None), [dict(i) for i in items]


def get_order_status_counts() -> dict:
    """Return {status: count} for all statuses."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM orders GROUP BY status"
    ).fetchall()
    conn.close()
    counts = {s: 0 for s in ORDER_STATUSES}
    for r in rows:
        counts[r["status"]] = r["cnt"]
    return counts


def get_orders_by_channel() -> list[dict]:
    """Return [{channel, count, revenue}] for dashboard charts."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT channel,
                  COUNT(*) as order_count,
                  SUM(total_amount) as revenue
           FROM orders
           WHERE status != 'Cancelled'
           GROUP BY channel"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_top_selling_products(limit: int = 5) -> list[dict]:
    """Return top products by total units sold (from non-cancelled orders)."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT p.name, p.sku,
                  SUM(oi.quantity) as units_sold,
                  SUM(oi.quantity * oi.unit_price) as revenue
           FROM order_items oi
           JOIN products p ON p.id = oi.product_id
           JOIN orders o   ON o.id = oi.order_id
           WHERE o.status != 'Cancelled'
           GROUP BY oi.product_id
           ORDER BY units_sold DESC
           LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def create_order(channel: str, items: list[dict]) -> tuple[bool, str, int | None]:
    """
    Create an order atomically.

    `items` is a list of dicts: [{product_id, quantity, unit_price}, ...]

    Steps:
      1. Deduct inventory for each item (rolls back all if any fail).
      2. Insert order header.
      3. Insert order_items.
      4. Return (success, message, order_id).
    """
    if not items:
        return False, "Order must have at least one item.", None

    conn = get_connection()
    try:
        with conn:
            total = sum(i["quantity"] * i["unit_price"] for i in items)

            # Insert order header
            cur = conn.execute(
                """INSERT INTO orders (channel, status, total_amount)
                   VALUES (?, 'New', ?)""",
                (channel, total),
            )
            order_id = cur.lastrowid

            # Insert items and deduct stock
            for item in items:
                pid = item["product_id"]
                qty = item["quantity"]
                price = item["unit_price"]

                # Check stock inline (inside same transaction)
                row = conn.execute(
                    "SELECT stock, name FROM products WHERE id = ?", (pid,)
                ).fetchone()
                if row is None:
                    raise ValueError(f"Product id {pid} not found.")
                if row["stock"] < qty:
                    raise ValueError(
                        f"Insufficient stock for '{row['name']}'. "
                        f"Available: {row['stock']}, Requested: {qty}"
                    )

                # Deduct stock
                conn.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?", (qty, pid)
                )
                # Log the deduction
                conn.execute(
                    """INSERT INTO inventory_log (product_id, change_type, quantity_change, note)
                       VALUES (?, 'sale', ?, ?)""",
                    (pid, -qty, f"Order #{order_id} placed via {channel}"),
                )
                # Insert order item
                conn.execute(
                    """INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                       VALUES (?, ?, ?, ?)""",
                    (order_id, pid, qty, price),
                )

        return True, f"Order #{order_id} created successfully.", order_id
    except Exception as e:
        return False, str(e), None
    finally:
        conn.close()


def update_order_status(order_id: int, new_status: str) -> tuple[bool, str]:
    """
    Move an order to `new_status`.
    Validates the transition is allowed.
    If cancelling, restores inventory.
    """
    conn = get_connection()
    try:
        order = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if order is None:
            return False, "Order not found."

        current = order["status"]
        allowed = VALID_TRANSITIONS.get(current, [])

        if new_status not in allowed:
            return False, (
                f"Cannot move from '{current}' → '{new_status}'. "
                f"Allowed transitions: {allowed or ['None (terminal state)']}"
            )

        with conn:
            conn.execute(
                """UPDATE orders
                   SET status = ?, updated_at = datetime('now')
                   WHERE id = ?""",
                (new_status, order_id),
            )

            # If cancelling, restore stock
            if new_status == "Cancelled":
                items = conn.execute(
                    "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
                    (order_id,),
                ).fetchall()
                for item in items:
                    conn.execute(
                        "UPDATE products SET stock = stock + ? WHERE id = ?",
                        (item["quantity"], item["product_id"]),
                    )
                    conn.execute(
                        """INSERT INTO inventory_log (product_id, change_type, quantity_change, note)
                           VALUES (?, 'adjustment', ?, ?)""",
                        (item["product_id"], item["quantity"],
                         f"Stock restored — Order #{order_id} cancelled"),
                    )

        return True, f"Order #{order_id} moved to '{new_status}'."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()
