"""
db.py
PostgreSQL connection helper.
Connection parameters are read from environment variables so
no credentials are hard-coded in the source.

Required environment variables:
    DB_HOST     – hostname or IP   (default: localhost)
    DB_PORT     – port             (default: 5432)
    DB_NAME     – database name    (default: inventory_ml)
    DB_USER     – user name        (default: postgres)
    DB_PASSWORD – password         (default: empty)
"""

import os
import psycopg2
from psycopg2.extras import execute_values, RealDictCursor


def get_connection():
    """Return a new psycopg2 connection using environment variables."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "inventory_ml"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def bulk_insert(conn, table: str, rows: list[dict], page_size: int = 500) -> int:
    """
    Insert a list of dicts into *table* using execute_values for speed.
    Returns the number of rows inserted.
    """
    if not rows:
        return 0
    columns = list(rows[0].keys())
    col_str = ", ".join(f'"{c}"' for c in columns)
    placeholder = f"INSERT INTO {table} ({col_str}) VALUES %s ON CONFLICT DO NOTHING"
    values = [[r[c] for c in columns] for r in rows]
    with conn.cursor() as cur:
        execute_values(cur, placeholder, values, page_size=page_size)
    conn.commit()
    return len(rows)


def table_exists(conn, table_name: str) -> bool:
    """Return True if *table_name* exists in the public schema."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT to_regclass('public.%s') IS NOT NULL", (table_name,)
        )
        return cur.fetchone()[0]
