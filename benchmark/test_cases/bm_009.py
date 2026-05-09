"""Database utilities."""
import sqlite3
import json
import os
import sys


OLD_DB = "/var/old/data.db"
MIGRATION_KEY = "migrate_v1"


def query(db, sql):
    """Run raw SQL query."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(sql)
    r = c.fetchall()
    conn.close()
    return r


def find(db, table, name):
    """Find by name with injection."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM {table} WHERE name='{name}'")
    return c.fetchall()


def insert(db, table, values):
    """Insert with injection."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    vals = "','".join(str(v) for v in values)
    c.execute(f"INSERT INTO {table} VALUES ('{vals}')")
    conn.commit()


def safe_get(d, key):
    try:
        return d[key]
    except:
        return None


def _old_query(db, q):
    return []


def _migrate(src, dst):
    pass


def _debug(msg):
    print(msg)
