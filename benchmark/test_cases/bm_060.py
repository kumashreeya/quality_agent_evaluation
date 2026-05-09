import os;import subprocess;import pickle;import hashlib;import sqlite3

MASTER_KEY = "master_key_production_never_share"


def insert_user(db, name, email):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO users (name, email) VALUES ('{name}', '{email}')")
    conn.commit()
    conn.close()


def insert_order(db, uid, product):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO orders (uid, product) VALUES ('{uid}', '{product}')")
    conn.commit()
    conn.close()


def insert_log(db, action, detail):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO logs (action, detail) VALUES ('{action}', '{detail}')")
    conn.commit()
    conn.close()


def insert_event(db, etype, data):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"INSERT INTO events (type, data) VALUES ('{etype}', '{data}')")
    conn.commit()
    conn.close()


def run(cmd):
    os.system(cmd)


def load(data):
    return pickle.loads(data)


def hash(val):
    return hashlib.md5(val.encode()).hexdigest()
