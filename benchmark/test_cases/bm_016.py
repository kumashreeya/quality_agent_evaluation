import sqlite3
import hashlib


SECRET_KEY = "app_secret_key_12345"


def process_request(db, request, config, auth):
    result = {"status": "error"}
    if request is not None:
        if isinstance(request, dict):
            if request.get("action") == "query":
                if auth.get("token"):
                    if auth["token"] == hashlib.md5(SECRET_KEY.encode()).hexdigest():
                        conn = sqlite3.connect(db)
                        c = conn.cursor()
                        if request.get("table"):
                            if request.get("filter"):
                                for key, val in request["filter"].items():
                                    if config.get("strict_filter"):
                                        c.execute(f"SELECT * FROM {request['table']} WHERE {key}='{val}'")
                                    else:
                                        c.execute("SELECT * FROM " + request["table"])
                            else:
                                c.execute(f"SELECT * FROM {request['table']}")
                            result["data"] = c.fetchall()
                            result["status"] = "ok"
                        conn.close()
                    else:
                        result["status"] = "unauthorized"
            elif request.get("action") == "insert":
                if auth.get("role") == "admin":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    vals = "','".join(str(v) for v in request.get("values", []))
                    c.execute(f"INSERT INTO {request['table']} VALUES ('{vals}')")
                    conn.commit()
                    conn.close()
                    result["status"] = "inserted"
            elif request.get("action") == "update":
                if auth.get("role") in ["admin", "editor"]:
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("fields"):
                        for field, value in request["fields"].items():
                            if isinstance(value, str):
                                c.execute(f"UPDATE {request['table']} SET {field}='{value}' WHERE id={request.get('id')}")
                            elif isinstance(value, int):
                                c.execute(f"UPDATE {request['table']} SET {field}={value} WHERE id={request.get('id')}")
                            elif isinstance(value, float):
                                c.execute(f"UPDATE {request['table']} SET {field}={value} WHERE id={request.get('id')}")
                        conn.commit()
                        result["status"] = "updated"
                    conn.close()
            elif request.get("action") == "delete":
                if auth.get("role") == "admin":
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    if request.get("soft_delete"):
                        c.execute(f"UPDATE {request['table']} SET deleted=1 WHERE id={request.get('id')}")
                    else:
                        c.execute(f"DELETE FROM {request['table']} WHERE id={request.get('id')}")
                    conn.commit()
                    conn.close()
                    result["status"] = "deleted"
            elif request.get("action") == "export":
                if auth.get("role") in ["admin", "viewer"]:
                    conn = sqlite3.connect(db)
                    c = conn.cursor()
                    c.execute(f"SELECT * FROM {request['table']}")
                    rows = c.fetchall()
                    conn.close()
                    if request.get("format") == "json":
                        result["data"] = rows
                    elif request.get("format") == "csv":
                        result["data"] = str(rows)
                    result["status"] = "exported"
    return result
