"""
modules/products.py
--------------------
All Product (PIM) CRUD operations.
Each function opens its own connection and closes it — keeps things simple.
"""

from database.connection import get_connection


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_all_products():
    """Return all products as a list of sqlite3.Row objects."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM products ORDER BY category, name"
    ).fetchall()
    conn.close()
    return rows


def search_products(query: str):
    """
    Case-insensitive search across SKU, name, and category.
    Returns matching rows.
    """
    conn = get_connection()
    like = f"%{query}%"
    rows = conn.execute(
        """SELECT * FROM products
           WHERE sku LIKE ? OR name LIKE ? OR category LIKE ?
           ORDER BY name""",
        (like, like, like),
    ).fetchall()
    conn.close()
    return rows


def get_product_by_id(product_id: int):
    """Return a single product row or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    conn.close()
    return row


def get_low_stock_products():
    """Products where current stock <= reorder_point."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT * FROM products
           WHERE stock <= reorder_point
           ORDER BY (reorder_point - stock) DESC"""
    ).fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def add_product(sku: str, name: str, category: str,
                price: float, stock: int, reorder_point: int) -> tuple[bool, str]:
    """
    Insert a new product.
    Returns (success: bool, message: str).
    """
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                """INSERT INTO products (sku, name, category, price, stock, reorder_point)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (sku.strip().upper(), name.strip(), category.strip(),
                 price, stock, reorder_point),
            )
            # Log the initial stock as a 'restock' event
            product_id = conn.execute(
                "SELECT id FROM products WHERE sku = ?", (sku.strip().upper(),)
            ).fetchone()["id"]
            conn.execute(
                """INSERT INTO inventory_log (product_id, change_type, quantity_change, note)
                   VALUES (?, 'restock', ?, 'Initial stock on product creation')""",
                (product_id, stock),
            )
        return True, f"Product '{name}' added successfully."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def update_product(product_id: int, name: str, category: str,
                   price: float, reorder_point: int) -> tuple[bool, str]:
    """
    Update editable fields (SKU and stock are managed separately).
    Returns (success, message).
    """
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                """UPDATE products
                   SET name=?, category=?, price=?, reorder_point=?
                   WHERE id=?""",
                (name.strip(), category.strip(), price, reorder_point, product_id),
            )
        return True, f"Product updated successfully."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def delete_product(product_id: int) -> tuple[bool, str]:
    """
    Delete a product. Will fail if the product is referenced by any order_items
    (foreign key ON DELETE RESTRICT).
    """
    conn = get_connection()
    try:
        with conn:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        return True, "Product deleted."
    except Exception as e:
        return False, f"Cannot delete — product is used in existing orders. ({e})"
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Helpers for other modules
# ---------------------------------------------------------------------------

def get_categories() -> list[str]:
    """Distinct categories, sorted alphabetically."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT category FROM products ORDER BY category"
    ).fetchall()
    conn.close()
    return [r["category"] for r in rows]


def get_product_options() -> list[dict]:
    """
    Lightweight list of {id, sku, name, price, stock} for dropdowns.
    Excludes out-of-stock products.
    """
    conn = get_connection()
    rows = conn.execute(
        """SELECT id, sku, name, price, stock
           FROM products WHERE stock > 0 ORDER BY name"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
