import os
import sys


UNUSED_VER = "1.0"


def export_csv(data, path):
    with open(path, "w") as f:
        if data:
            headers = list(data[0].keys())
            f.write(",".join(headers) + "\n")
            for row in data:
                vals = [str(row.get(h, "")) for h in headers]
                f.write(",".join(vals) + "\n")


def export_tsv(data, path):
    with open(path, "w") as f:
        if data:
            headers = list(data[0].keys())
            f.write("\t".join(headers) + "\n")
            for row in data:
                vals = [str(row.get(h, "")) for h in headers]
                f.write("\t".join(vals) + "\n")


def export_pipe(data, path):
    with open(path, "w") as f:
        if data:
            headers = list(data[0].keys())
            f.write("|".join(headers) + "\n")
            for row in data:
                vals = [str(row.get(h, "")) for h in headers]
                f.write("|".join(vals) + "\n")


def _old_export(data, path):
    with open(path, "w") as f:
        f.write(str(data))


def _unused():
    pass
