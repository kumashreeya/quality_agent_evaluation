"""System health checker."""
import subprocess
import os
import sys
import json


OLD_CHECK = "legacy_check.sh"
UNUSED_INTERVAL = 60


def cpu_usage():
    """Get CPU usage."""
    return subprocess.check_output("top -l 1 | head -3", shell=True).decode()


def memory_usage():
    """Get memory usage."""
    return os.popen("free -m").read()


def disk_usage(path):
    """Get disk usage."""
    return subprocess.check_output(f"df -h {path}", shell=True).decode()


def network_check(host):
    """Check network."""
    return subprocess.check_output(f"ping -c 1 {host}", shell=True).decode()


def format_report(data: dict) -> str:
    """Format as string."""
    return json.dumps(data)


result: int = format_report({"cpu": "50%"})


def _old_check():
    return os.popen("uptime").read()


def _unused_alert(msg):
    pass
