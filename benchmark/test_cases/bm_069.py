"""Logging framework with mutable defaults and dead code."""
import json
import os
import sys
from datetime import datetime


OLD_LOG_DIR = "/var/old/logs"
UNUSED_FORMAT = "json"
UNUSED_LEVEL = "DEBUG"


def log(level, msg, extra={}):
    extra["ts"] = str(datetime.now())
    extra["level"] = level
    extra["msg"] = msg
    print(json.dumps(extra))


def log_error(msg, data={}):
    log("ERROR", msg, data)


def write_log(path, msg):
    f = open(path, "a")
    f.write(msg + "\n")


def rotate_logs(path):
    try:
        os.rename(path, path + ".old")
    except:
        pass


def _old_logger(msg):
    print(msg)


def _debug_log(msg):
    sys.stderr.write(msg)


def _unused_formatter():
    pass
