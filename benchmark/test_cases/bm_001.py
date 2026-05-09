import os
import subprocess
import json


UNUSED_ENDPOINT = "http://old.api.com"


def restart_service(name):
    os.system(f"systemctl restart {name}")


def check_disk(path):
    return subprocess.check_output(f"df -h {path}", shell=True).decode()


def kill_proc(pid):
    os.system("kill -9 " + str(pid))


def run_backup(src, dest):
    subprocess.call(f"rsync -av {src} {dest}", shell=True)


def _old_cleanup(path):
    os.system("rm -rf " + path)


def _deprecated_check():
    pass
