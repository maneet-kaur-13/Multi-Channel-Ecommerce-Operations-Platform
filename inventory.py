"""
modules/inventory.py
---------------------
Inventory Management (IMS) operations:
  - Full inventory table
  - Low-stock detection
  - Restocking (adjusts stock + writes to inventory_log)
  - Inventory history log
"""

from database.connection import get_connection


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_inventory_summary():
    """
    Returns all products with inventory-relevant columns plus a
    computed 'status' column: 'OK' | 'Low Stock' | 'Out of Stock'.
    """
    conn = get_connection()
    rows = conn.execute(
        """SELECT
               id, sku, name, category, price,
               stock, reorder_point,
               CASE
                   WHEN stock = 0            THEN 'Out of Stock'
                   WHEN stock <= reorder_point THEN 'Low Stock'
                   ELSE 'OK'
               END AS status
           FROM products
           ORDER BY category, name"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_inventory_log(product_id: int = None, limit: int = 100):
    """
    Return recent inventory log entries.
    Optionally filter by product_id.
    Joins product name for display.
    """
    conn = get_connection()
    if product_id:
        rows = conn.execute(
            """SELECT il.*, p.name as product_name, p.sku
               FROM inventory_log il
               JOIN products p ON p.id = il.product_id
               WHERE il.product_id = ?
               ORDER BY il.created_at DESC
               LIMIT ?""",
            (product_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT il.*, p.name as product_name, p.sku
               FROM inventory_log il
               JOIN products p ON p.id = il.product_id
               ORDER BY il.created_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_inventory_value() -> float:
    """Total inventory value = SUM(stock * price) across all products."""
    conn = get_connection()
    result = conn.execute(
        "SELECT COALESCE(SUM(stock * price), 0) as total FROM products"
    ).fetchone()
    conn.close()
    return result["total"]


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def restock_product(product_id: int, quantity: int, note: str = "") -> tuple[bool, str]:
    """
    Add `quantity` units to a product's stock and log the event.
    Returns (success, message).
    """
    if quantity <= 0:
        return False, "Restock quantity must be a positive number."

    conn = get_connection()
    try:
        with conn:
            # Update stock
            conn.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (quantity, product_id),
            )
            # Write log
            note_text = note.strip() if note else "Manual restock"
            conn.execute(
                """INSERT INTO inventory_log (product_id, change_type, quantity_change, note)
                   VALUES (?, 'restock', ?, ?)""",
                (product_id, quantity, note_text),
            )
        return True, f"Restocked {quantity} units successfully."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def adjust_stock(product_id: int, quantity_change: int, note: str) -> tuple[bool, str]:
    """
    General stock adjustment (positive or negative).
    Used internally by order creation and manual corrections.
    """
    conn = get_connection()
    try:
        with conn:
            # Guard: don't go below 0
            current = conn.execute(
                "SELECT stock FROM products WHERE id = ?", (product_id,)
            ).fetchone()
            if current is None:
                return False, "Product not found."
            new_stock = current["stock"] + quantity_change
            if new_stock < 0:
                return False, f"Insufficient stock. Available: {current['stock']}"

            conn.execute(
                "UPDATE products SET stock = ? WHERE id = ?",
                (new_stock, product_id),
            )
            conn.execute(
                """INSERT INTO inventory_log (product_id, change_type, quantity_change, note)
                   VALUES (?, 'sale', ?, ?)""",
                (product_id, quantity_change, note),
            )
        return True, "Stock adjusted."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()
