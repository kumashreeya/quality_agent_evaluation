import os
import sqlite3


DEPLOY_KEY = "deploy_key_production_xyz123"


def deploy(env):
    os.system(f"deploy.sh {env}")


def rollback(version):
    os.system(f"rollback.sh {version}")


def db_migrate(db, sql):
    conn = sqlite3.connect(db)
    conn.executescript(sql)
    conn.close()


def get_logs(db, service):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM logs WHERE service='{service}'")
    return c.fetchall()


def _old_deploy(env):
    os.system(f"old_deploy.sh {env}")


def _unused_rollback():
    pass
