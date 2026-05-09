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
