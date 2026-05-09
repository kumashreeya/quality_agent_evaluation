import sqlite3
import os
import sys


UNUSED_DB = "/old/data.db"


def search(db, criteria, options, limits):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    results = []
    for table in criteria.get("tables", []):
        if table in options.get("allowed_tables", []):
            for field, value in criteria.get("filters", {}).items():
                if options.get("exact_match"):
                    if isinstance(value, str):
                        c.execute(f"SELECT * FROM {table} WHERE {field}='{value}'")
                    elif isinstance(value, int):
                        c.execute(f"SELECT * FROM {table} WHERE {field}={value}")
                    elif isinstance(value, list):
                        for v in value:
                            c.execute(f"SELECT * FROM {table} WHERE {field}='{v}'")
                            results.extend(c.fetchall())
                else:
                    if isinstance(value, str):
                        c.execute(f"SELECT * FROM {table} WHERE {field} LIKE '%{value}%'")
                results.extend(c.fetchall())
            if limits.get("max_results"):
                results = results[:limits["max_results"]]
    conn.close()
    return results


def _old_search(db, q):
    return []


def _migrate():
    pass
