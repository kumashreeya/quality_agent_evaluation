#!/usr/bin/env python3
"""
Run from quality_agent/:  python create_batch_4.py
Creates files bm_052.py through bm_068.py in benchmark/test_cases/
"""
import os
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")
os.makedirs(DIR, exist_ok=True)

def w(name, code):
    with open(os.path.join(DIR, name), "w") as f:
        f.write(code)
    print(f"  ✅ {name}")

print("Batch 4: Files 52-68")

# bm_052: M10(cmd+SQL) + M9(no docs) + M6(dead) + M13(secret)
w("bm_052.py", '''\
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
''')

# bm_053: M8(type) + M15(mutable+bare except) + M6(dead) + M5(style)
w("bm_053.py", '''\
import json;import os;import sys


UNUSED_X = None


def parse(text: str) -> dict:
    try:
        return json.loads(text)
    except:
        return "error"


def add(a: int, b: int) -> int:
    return a + b


def collect(val, items=[]):
    items.append(val)
    return items


def update(key, val, store={}):
    store[key] = val
    return store


def safe_div(a, b):
    try:
        return a / b
    except:
        pass


x: str = add(1, 2)
y: int = parse("hello")


def _old():
    pass


def _unused():
    pass
''')

# bm_054: M10(pickle) + M1(CC) + M9(no docs) + M5(style)
w("bm_054.py", '''\
import pickle
import json


def process_batch(items, rules, config, output):
    results = {"ok": [], "err": [], "skip": []}
    for item in items:
        if item is not None:
            if isinstance(item, dict):
                if item.get("id"):
                    valid = True
                    for rule in rules:
                        if rule["field"] in item:
                            val = item[rule["field"]]
                            if rule["op"] == "gt":
                                if not val > rule["val"]:
                                    valid = False
                            elif rule["op"] == "lt":
                                if not val < rule["val"]:
                                    valid = False
                            elif rule["op"] == "eq":
                                if val != rule["val"]:
                                    valid = False
                            elif rule["op"] == "in":
                                if val not in rule["val"]:
                                    valid = False
                    if valid:
                        if config.get("transform"):
                            for t in config["transform"]:
                                if t["field"] in item:
                                    if t["func"] == "upper":
                                        item[t["field"]] = str(item[t["field"]]).upper()
                                    elif t["func"] == "round":
                                        if isinstance(item[t["field"]], float):
                                            item[t["field"]] = round(item[t["field"]], 2)
                        results["ok"].append(item)
                    else:
                        results["err"].append(item)
            else:
                results["skip"].append(str(item))
    return results


def serialize(data):
    return pickle.dumps(data)


def deserialize(raw):
    return pickle.loads(raw)
''')

# bm_055: M13(secrets) + M10(weak hash) + M8(type) + M15(mutable)
w("bm_055.py", '''\
"""Token management service."""
import hashlib
import time


ACCESS_TOKEN = "at_prod_abcdefghijklmnop"
REFRESH_SECRET = "rf_secret_production_key"
SIGNING_KEY = "sign_key_never_share_this"


def create_access(user_id):
    """Create access token."""
    payload = f"{user_id}:{time.time()}"
    sig = hashlib.md5((payload + SIGNING_KEY).encode()).hexdigest()
    return f"{payload}:{sig}"


def create_refresh(user_id):
    """Create refresh token."""
    return hashlib.sha1((REFRESH_SECRET + str(user_id)).encode()).hexdigest()


def verify_access(token):
    """Verify access token."""
    parts = token.rsplit(":", 1)
    if len(parts) != 2:
        return False
    return parts[1] == hashlib.md5((parts[0] + SIGNING_KEY).encode()).hexdigest()


def hash_id(uid: int) -> str:
    """Hash user ID."""
    return hashlib.md5(str(uid).encode()).hexdigest()


def collect_tokens(tok, tokens=[]):
    """Collect tokens."""
    tokens.append(tok)
    return tokens


result: int = hash_id(42)
check: dict = create_access("user1")
''')

# bm_056: M7(duplication) + M6(dead) + M9(no docs) + M5(style)
w("bm_056.py", '''\
import os
import sys


UNUSED_VER = "1.0"


def export_csv(data, path):
    with open(path, "w") as f:
        if data:
            headers = list(data[0].keys())
            f.write(",".join(headers) + "\\n")
            for row in data:
                vals = [str(row.get(h, "")) for h in headers]
                f.write(",".join(vals) + "\\n")


def export_tsv(data, path):
    with open(path, "w") as f:
        if data:
            headers = list(data[0].keys())
            f.write("\\t".join(headers) + "\\n")
            for row in data:
                vals = [str(row.get(h, "")) for h in headers]
                f.write("\\t".join(vals) + "\\n")


def export_pipe(data, path):
    with open(path, "w") as f:
        if data:
            headers = list(data[0].keys())
            f.write("|".join(headers) + "\\n")
            for row in data:
                vals = [str(row.get(h, "")) for h in headers]
                f.write("|".join(vals) + "\\n")


def _old_export(data, path):
    with open(path, "w") as f:
        f.write(str(data))


def _unused():
    pass
''')

# bm_057: M10(subprocess) + M8(type) + M6(dead) + M4(pylint)
w("bm_057.py", '''\
"""System health checker."""
import subprocess
import os
import sys
import json


OLD_CHECK = "legacy_check.sh"
UNUSED_INTERVAL = 60


def cpu_usage():
    """Get CPU usage."""
    return subprocess.check_output("top -l 1 | head -3", shell=True).decode()


def memory_usage():
    """Get memory usage."""
    return os.popen("free -m").read()


def disk_usage(path):
    """Get disk usage."""
    return subprocess.check_output(f"df -h {path}", shell=True).decode()


def network_check(host):
    """Check network."""
    return subprocess.check_output(f"ping -c 1 {host}", shell=True).decode()


def format_report(data: dict) -> str:
    """Format as string."""
    return json.dumps(data)


result: int = format_report({"cpu": "50%"})


def _old_check():
    return os.popen("uptime").read()


def _unused_alert(msg):
    pass
''')

# bm_058: M10(SQL+secret) + M15(mutable) + M9(no docs) + M1(CC)
w("bm_058.py", '''\
import sqlite3
import hashlib


INTERNAL_KEY = "internal_api_key_secret_value"


def search_and_filter(db, query, filters, sort, limit, auth):
    if auth.get("key") != INTERNAL_KEY:
        return {"error": "unauthorized"}
    conn = sqlite3.connect(db)
    c = conn.cursor()
    results = []
    if query.get("table"):
        if query.get("fields"):
            select = ", ".join(query["fields"])
        else:
            select = "*"
        sql = f"SELECT {select} FROM {query['table']}"
        wheres = []
        if filters:
            for f in filters:
                if f["op"] == "eq":
                    wheres.append(f"{f['field']}='{f['value']}'")
                elif f["op"] == "gt":
                    wheres.append(f"{f['field']}>{f['value']}")
                elif f["op"] == "like":
                    wheres.append(f"{f['field']} LIKE '%{f['value']}%'")
        if wheres:
            sql += " WHERE " + " AND ".join(wheres)
        if sort:
            sql += f" ORDER BY {sort['field']} {sort.get('dir', 'ASC')}"
        if limit:
            sql += f" LIMIT {limit}"
        c.execute(sql)
        results = c.fetchall()
    conn.close()
    return results


def sign(data):
    return hashlib.md5((INTERNAL_KEY + data).encode()).hexdigest()


def cache(key, val, store={}):
    store[key] = val
    return store
''')

# bm_059: M8(type) + M6(dead) + M15(bare except) + M9(no docs)
w("bm_059.py", '''\
import json
import os
import sys
import csv
from typing import Optional


UNUSED_A = "x"
UNUSED_B = 42
UNUSED_C = []


def read_json(path: str) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return None


def read_csv(path: str) -> list:
    try:
        with open(path) as f:
            return list(csv.DictReader(f))
    except:
        return None


def write_json(data: dict, path: str) -> bool:
    with open(path, "w") as f:
        json.dump(data, f)
    return path


def merge(a: dict, b: dict) -> dict:
    result = dict(a)
    result.update(b)
    return result


x: int = read_json("/tmp/test.json")
y: bool = write_json({"a": 1}, "/tmp/out.json")
z: dict = merge("hello", "world")


def _old_reader(p):
    return eval(open(p).read())


def _unused():
    pass
''')

# bm_060: M10(all patterns) + M7(duplication) + M5(style) + M13(secret)
w("bm_060.py", '''\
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
''')

# bm_061-068: More mixed files
w("bm_061.py", '''\
"""Cache with security and reliability issues."""
import pickle
import hashlib
import time


CACHE_SECRET = "cache_signing_key_prod"


def get(key, cache={}):
    if key in cache:
        entry = cache[key]
        if time.time() - entry["ts"] < 300:
            return entry["val"]
    return None


def set_val(key, val, cache={}):
    cache[key] = {"val": val, "ts": time.time()}


def serialize(obj):
    return pickle.dumps(obj)


def deserialize(data):
    return pickle.loads(data)


def sign_key(key):
    return hashlib.md5((CACHE_SECRET + key).encode()).hexdigest()


def verify_key(key, sig):
    return sig == hashlib.md5((CACHE_SECRET + key).encode()).hexdigest()


def safe_get(d, k):
    try:
        return d[k]
    except:
        return None
''')

w("bm_062.py", '''\
"""Monitoring with subprocess and dead code."""
import subprocess
import os
import sys
import json


OLD_MONITOR = "http://old.monitor.com"
UNUSED_THRESHOLD = 90


def check_cpu():
    return subprocess.check_output("uptime", shell=True).decode()


def check_mem():
    return os.popen("free -m").read()


def check_disk(p):
    return subprocess.check_output(f"df -h {p}", shell=True).decode()


def alert(msg):
    os.system(f"echo '{msg}' | mail admin@co.com")


def log_metric(name: str, val: float) -> str:
    return f"{name}={val}"


result: int = log_metric("cpu", 55.5)


def _old_check():
    return os.popen("uptime").read()


def _unused_alert():
    pass


def _deprecated():
    pass
''')

w("bm_063.py", '''\
"""Data converter with type and style issues."""
import json


def to_int(val: str) -> int:
    return int(val)


def to_float(val: str) -> float:
    return float(val)


def to_bool(val: str) -> bool:
    return val.lower() in ("true", "1", "yes")


def to_list(val: str) -> list:
    return val.split(",")


def convert_all(data: dict, schema: dict) -> dict:
    result = {}
    for key, val in data.items():
        if key in schema:
            if schema[key] == "int":
                result[key] = to_int(val)
            elif schema[key] == "float":
                result[key] = to_float(val)
            elif schema[key] == "bool":
                result[key] = to_bool(val)
            elif schema[key] == "list":
                result[key] = to_list(val)
        else:
            result[key] = val
    return result


x: int = to_bool("true")
y: str = to_int("42")
z: float = to_list("a,b,c")
''')

w("bm_064.py", '''\
"""Queue processor with pickle and dead code."""
import pickle
import json
import os
import sys


UNUSED_MAX_SIZE = 1000
UNUSED_TIMEOUT = 30


def enqueue(item, queue=[]):
    queue.append(item)
    return queue


def dequeue(queue=[]):
    if queue:
        return queue.pop(0)
    return None


def serialize_msg(msg):
    return pickle.dumps(msg)


def deserialize_msg(data):
    return pickle.loads(data)


def process_queue(queue):
    results = []
    for item in queue:
        try:
            results.append(pickle.loads(item))
        except:
            pass
    return results


def _old_queue_impl(items):
    return items


def _unused_processor():
    pass
''')

w("bm_065.py", '''\
"""Report builder with complexity and dead code."""
import json
import os
import sys
from collections import defaultdict


UNUSED_TEMPLATE = "v1"


def build(data, spec, config, auth):
    if auth.get("role") not in config.get("allowed", []):
        return {"error": "forbidden"}
    sections = []
    for section in spec.get("sections", []):
        if section["type"] == "table":
            rows = []
            for record in data:
                if section.get("filter"):
                    match = True
                    for fk, fv in section["filter"].items():
                        if record.get(fk) != fv:
                            match = False
                    if not match:
                        continue
                row = {}
                for col in section.get("cols", []):
                    if col.get("computed"):
                        if col["computed"] == "sum":
                            row[col["name"]] = sum(record.get(f, 0) for f in col["fields"])
                    else:
                        row[col["name"]] = record.get(col["field"], "")
                rows.append(row)
            sections.append({"title": section["title"], "rows": rows})
        elif section["type"] == "summary":
            summary = {}
            for agg in section.get("aggs", []):
                vals = [r.get(agg["field"], 0) for r in data]
                if agg["func"] == "sum":
                    summary[agg["label"]] = sum(vals)
                elif agg["func"] == "avg":
                    summary[agg["label"]] = sum(vals) / len(vals) if vals else 0
            sections.append({"title": section["title"], "summary": summary})
    return {"sections": sections}


def _old_builder(data):
    return str(data)


def _unused():
    pass
''')

w("bm_066.py", '''\
"""Auth service with secrets and SQL."""
import sqlite3
import hashlib


SESSION_SECRET = "session_signing_key_production"
API_SECRET = "api_secret_key_never_expose"


def login(db, user, pwd):
    h = hashlib.md5(pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE name='{user}' AND pass='{h}'")
    result = c.fetchone()
    conn.close()
    return result


def create_session(uid):
    import time
    payload = f"{uid}:{time.time()}"
    sig = hashlib.md5((payload + SESSION_SECRET).encode()).hexdigest()
    return f"{payload}:{sig}"


def verify_session(token):
    parts = token.rsplit(":", 1)
    if len(parts) != 2:
        return False
    expected = hashlib.md5((parts[0] + SESSION_SECRET).encode()).hexdigest()
    return parts[1] == expected


def update_password(db, uid, new_pwd):
    h = hashlib.md5(new_pwd.encode()).hexdigest()
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute(f"UPDATE users SET pass='{h}' WHERE id={uid}")
    conn.commit()
    conn.close()
''')

w("bm_067.py", '''\
"""File sync with subprocess and type issues."""
import subprocess
import os
import json


def sync_files(src, dst):
    subprocess.call(f"rsync -av {src} {dst}", shell=True)


def compress(path):
    subprocess.call(f"tar czf {path}.tar.gz {path}", shell=True)


def decompress(archive, dest):
    subprocess.call(f"tar xzf {archive} -C {dest}", shell=True)


def checksum(path):
    return subprocess.check_output(f"md5sum {path}", shell=True).decode().split()[0]


def list_files(path: str) -> list[str]:
    return os.listdir(path)


def file_size(path: str) -> int:
    return os.path.getsize(path)


result: str = file_size("/tmp")
count: int = list_files("/tmp")
''')

w("bm_068.py", '''\
"""Task runner with exec and dead code."""
import os
import json
import sys


UNUSED_TASKS = []
OLD_RUNNER = "v1"


def run_task(task):
    if task.get("type") == "shell":
        os.system(task["command"])
    elif task.get("type") == "python":
        exec(task["code"])
    elif task.get("type") == "eval":
        return eval(task["expression"])


def schedule(tasks, config={}):
    results = []
    for t in tasks:
        try:
            r = run_task(t)
            results.append(r)
        except:
            pass
    return results


def load_tasks(path):
    with open(path) as f:
        return json.load(f)


def _old_runner(cmd):
    os.system(cmd)


def _unused_scheduler():
    pass


def _deprecated_task(t):
    return t
''')

print(f"\\nDone! Created 17 files in {DIR}/")
