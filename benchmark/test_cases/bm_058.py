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
