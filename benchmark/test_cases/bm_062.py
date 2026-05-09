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
