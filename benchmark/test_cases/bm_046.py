"""Inventory system with complexity."""
import sqlite3
import os
import sys


OLD_DB = "/old/inventory.db"
UNUSED_LIMIT = 1000


def manage_inventory(db, action, params, auth, config):
    """Manage inventory."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    result = {"status": "error"}
    if auth.get("valid"):
        if action == "check":
            if params.get("product_id"):
                c.execute(f"SELECT qty FROM inventory WHERE pid={params['product_id']}")
                row = c.fetchone()
                if row:
                    if row[0] > config.get("low_threshold", 10):
                        result = {"status": "ok", "qty": row[0], "level": "normal"}
                    elif row[0] > 0:
                        result = {"status": "ok", "qty": row[0], "level": "low"}
                    else:
                        result = {"status": "ok", "qty": 0, "level": "out"}
                else:
                    result = {"status": "not_found"}
        elif action == "update":
            if auth.get("role") == "admin":
                c.execute(f"UPDATE inventory SET qty={params['qty']} WHERE pid={params['product_id']}")
                conn.commit()
                result = {"status": "updated"}
        elif action == "search":
            name = params.get("name", "")
            c.execute("SELECT * FROM products WHERE name LIKE '%" + name + "%'")
            result = {"status": "ok", "results": c.fetchall()}
        elif action == "delete":
            if auth.get("role") == "admin":
                c.execute("DELETE FROM inventory WHERE pid=" + str(params["product_id"]))
                conn.commit()
                result = {"status": "deleted"}
    else:
        result = {"status": "unauthorized"}
    conn.close()
    return result


def _old_check(db, pid):
    return None


def _migrate():
    pass
