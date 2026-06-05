"""
database/connection.py
----------------------
Single place to open/close the SQLite connection.
Every module imports get_connection() from here — no duplicated paths.
"""

import sqlite3
import os

# Always resolve DB path relative to this file so it works from any working directory
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ecommerce.db")


def get_connection() -> sqlite3.Connection:
    """
    Return a SQLite connection with:
      - Row factory so columns are accessible by name (row['column_name'])
      - Foreign key enforcement turned on
    """
    conn = sqlite3.connect(os.path.abspath(DB_PATH))
    conn.row_factory = sqlite3.Row          # dict-like rows
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
