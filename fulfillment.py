"""
modules/fulfillment.py
-----------------------
Basic WMS / Fulfillment workflow helpers.
Provides data needed by the Fulfillment page.
"""

from database.connection import get_connection
from modules.orders import ORDER_STATUSES, VALID_TRANSITIONS


# Workflow stages in display order (exclude Cancelled from the main pipeline)
PIPELINE_STAGES = ["New", "Processing", "Packed", "Shipped", "Delivered"]


def get_pipeline_summary() -> list[dict]:
    """
    Return a list of dicts for each pipeline stage:
      {stage, count, orders: [{id, channel, total_amount, created_at}]}
    Only active (non-cancelled) orders.
    """
    conn = get_connection()
    result = []
    for stage in PIPELINE_STAGES:
        rows = conn.execute(
            """SELECT id, channel, total_amount, created_at
               FROM orders WHERE status = ?
               ORDER BY created_at""",
            (stage,),
        ).fetchall()
        result.append({
            "stage": stage,
            "count": len(rows),
            "orders": [dict(r) for r in rows],
        })
    conn.close()
    return result


def get_cancelled_orders() -> list[dict]:
    """All cancelled orders for the sidebar view."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT id, channel, total_amount, created_at, updated_at
           FROM orders WHERE status = 'Cancelled'
           ORDER BY updated_at DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_fulfillment_metrics() -> dict:
    """
    Aggregate metrics for the fulfillment page header cards:
      - orders_in_pipeline (non-cancelled, non-delivered)
      - delivered_today
      - avg_order_value
      - cancellation_rate (%)
    """
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) as c FROM orders").fetchone()["c"]
    in_pipeline = conn.execute(
        "SELECT COUNT(*) as c FROM orders WHERE status NOT IN ('Delivered','Cancelled')"
    ).fetchone()["c"]
    delivered = conn.execute(
        "SELECT COUNT(*) as c FROM orders WHERE status = 'Delivered'"
    ).fetchone()["c"]
    cancelled = conn.execute(
        "SELECT COUNT(*) as c FROM orders WHERE status = 'Cancelled'"
    ).fetchone()["c"]
    avg_val = conn.execute(
        "SELECT COALESCE(AVG(total_amount),0) as a FROM orders WHERE status != 'Cancelled'"
    ).fetchone()["a"]

    conn.close()
    return {
        "in_pipeline":        in_pipeline,
        "delivered":          delivered,
        "cancelled":          cancelled,
        "avg_order_value":    round(avg_val, 2),
        "cancellation_rate":  round((cancelled / total * 100) if total else 0, 1),
    }
