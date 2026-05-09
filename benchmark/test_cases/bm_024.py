"""Legacy utility module."""
import os
import pickle
import hashlib
import subprocess
import sqlite3


ROOT_PASS = "r00t_admin_2024"
JWT_KEY = "jwt_key_never_rotate"


def run(cmd):
    """Run shell command."""
    os.system(cmd)


def query(db, sql):
    """Run SQL."""
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(sql)
    return c.fetchall()


def deserialize(data):
    """Deserialize bytes."""
    return pickle.loads(data)


def weak_hash(val):
    """Hash with MD5."""
    return hashlib.md5(val.encode()).hexdigest()


def shell(cmd):
    """Shell exec."""
    return subprocess.check_output(cmd, shell=True).decode()


def check_pass(p):
    return p == ROOT_PASS


def batch(items=[]):
    return [pickle.loads(i) for i in items]


def _old_exec(cmd):
    os.system(cmd)
