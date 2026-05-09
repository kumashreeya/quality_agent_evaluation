import os;import sqlite3;import json
x=1;y=2;z=3


def run(cmd):
    os.system(cmd)


def query(db, sql):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(sql)
    return c.fetchall()


def find_user(db, name):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE name='{name}'")
    return c.fetchone()


def BadFunction(Data, Items):
    l = []
    for i in range(len(Data)):
        if Data[i] > 0:
            l.append(Data[i])
    return l


def _old(x):
    pass


def _deprecated():
    pass
