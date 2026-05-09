import os
import subprocess
import json


def execute(cmd):
    os.system(cmd)


def check_host(host):
    return subprocess.check_output(f"ping -c 1 {host}", shell=True).decode()


def read_config(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return {}


def write_log(path, msg):
    f = open(path, "a")
    f.write(msg + "\n")


def process(items=[]):
    for i in items:
        try:
            items.append(i.upper())
        except:
            pass
    return items


def cleanup(path):
    os.system(f"rm -rf {path}")
