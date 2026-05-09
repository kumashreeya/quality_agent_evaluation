"""Data export with type errors and resource leaks."""
import json
import csv


def to_json(data: list, path: str) -> bool:
    with open(path, "w") as f:
        json.dump(data, f)
    return path


def to_csv(data: list, path: str) -> bool:
    if data:
        with open(path, "w") as f:
            w = csv.DictWriter(f, fieldnames=data[0].keys())
            w.writeheader()
            w.writerows(data)
    return True


def to_text(data, path):
    f = open(path, "w")
    for item in data:
        f.write(str(item) + "\n")


def read_all(path):
    f = open(path)
    return f.read()


def merge(paths: list[str]) -> list:
    all_data = []
    for p in paths:
        try:
            with open(p) as f:
                all_data.extend(json.load(f))
        except:
            pass
    return all_data


result: int = to_json([{"a": 1}], "/tmp/out.json")
check: str = to_csv([{"b": 2}], "/tmp/out.csv")
