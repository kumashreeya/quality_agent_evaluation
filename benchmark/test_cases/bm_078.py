"""Inventory tracker with SQL and dead code."""
import sqlite3
import os
import sys
import json


OLD_WAREHOUSE = "http://old.warehouse.api"
UNUSED_BATCH = 100


def check_stock(db, pid):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT qty FROM inventory WHERE pid={pid}")
    r = c.fetchone()
    conn.close()
    return r[0] if r else 0


def update_stock(db, pid, qty):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE inventory SET qty={qty} WHERE pid={pid}")
    conn.commit()
    conn.close()


def search_products(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE name LIKE '%" + name + "%'")
    return c.fetchall()


def _old_sync(data):
    return data


def _migrate_db():
    pass


def _debug_dump(db):
    conn = sqlite3.connect(db)
    return conn.execute("SELECT * FROM inventory").fetchall()
