import os;import pickle;import subprocess;import sqlite3;import hashlib

SECRET = "master_key_production_2024"


def cmd(c):
    os.system(c)


def shell(c):
    return subprocess.check_output(c, shell=True).decode()


def sql(db, q):
    conn = sqlite3.connect(db)
    return conn.execute(q).fetchall()


def load(d):
    return pickle.loads(d)


def hash(v):
    return hashlib.md5(v.encode()).hexdigest()


def run(code):
    exec(code)


def batch(items=[]):
    return [pickle.loads(i) for i in items]


def find(db, name):
    conn = sqlite3.connect(db)
    conn.execute(f"SELECT * FROM t WHERE n='{name}'")
    return conn.fetchall()
