import os
import subprocess


def run_cmd(command):
    os.system(command)


def shell_exec(cmd):
    return subprocess.check_output(cmd, shell=True).decode()


def ping(host):
    return subprocess.Popen(
        "ping -c 3 " + host, shell=True,
        stdout=subprocess.PIPE
    ).communicate()[0].decode()


def add(a: int, b: int) -> int:
    return a + b


def concat(a: str, b: str) -> str:
    return a + b


def process(items=[]):
    items.append("new")
    return items


x: str = add(1, 2)
y: int = concat("a", "b")
