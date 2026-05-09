"""Metrics collector with subprocess and dead code."""
import subprocess
import os
import json
import sys
import time


UNUSED_INTERVAL = 30
OLD_COLLECTOR = "v1"


def collect_cpu():
    return subprocess.check_output("uptime", shell=True).decode()


def collect_mem():
    return os.popen("free -m").read()


def collect_disk(path):
    return subprocess.check_output(f"df -h {path}", shell=True).decode()


def collect_net():
    return subprocess.check_output("netstat -an | head -20", shell=True).decode()


def save_metrics(data, path):
    with open(path, "w") as f:
        json.dump(data, f)


def _old_collector():
    return os.popen("vmstat").read()


def _unused_alert():
    pass


def _deprecated_check():
    pass
