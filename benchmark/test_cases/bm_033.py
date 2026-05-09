import sqlite3
import os
import sys


UNUSED_CONN = None


def process_records(db, records, rules, output_config):
    conn = sqlite3.connect(db)
    c = conn.cursor()
    processed = []
    for record in records:
        if record is not None:
            if isinstance(record, dict):
                if record.get("id"):
                    for rule in rules:
                        if rule.get("field") in record:
                            val = record[rule["field"]]
                            if rule.get("op") == "validate":
                                if rule.get("type") == "range":
                                    if isinstance(val, (int, float)):
                                        if val < rule.get("min", 0):
                                            record["_error"] = "below_min"
                                        elif val > rule.get("max", 9999):
                                            record["_error"] = "above_max"
                                elif rule.get("type") == "lookup":
                                    c.execute(f"SELECT * FROM {rule['table']} WHERE id='{val}'")
                                    if not c.fetchone():
                                        record["_error"] = "not_found"
                            elif rule.get("op") == "transform":
                                if isinstance(val, str):
                                    if rule.get("func") == "upper":
                                        record[rule["field"]] = val.upper()
                                    elif rule.get("func") == "trim":
                                        record[rule["field"]] = val.strip()
                    if "_error" not in record:
                        processed.append(record)
    conn.close()
    return processed


def format_output(data: list) -> str:
    return str(data)


result: int = format_output([1, 2, 3])


def _old_process(records):
    return records
