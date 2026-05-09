"""Report module with duplicated SQL patterns."""
import sqlite3
import os


UNUSED_DB = "/old/db.sqlite"


def get_active_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='active'")
    results = c.fetchall()
    conn.close()
    return results


def get_inactive_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='inactive'")
    results = c.fetchall()
    conn.close()
    return results


def get_pending_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='pending'")
    results = c.fetchall()
    conn.close()
    return results


def get_banned_users(db):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE status='banned'")
    results = c.fetchall()
    conn.close()
    return results


def search_user(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE name LIKE '%" + name + "%'")
    return c.fetchall()


def _old_getter(db):
    pass
