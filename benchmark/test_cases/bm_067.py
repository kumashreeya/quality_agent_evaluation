"""File sync with subprocess and type issues."""
import subprocess
import os
import json


def sync_files(src, dst):
    subprocess.call(f"rsync -av {src} {dst}", shell=True)


def compress(path):
    subprocess.call(f"tar czf {path}.tar.gz {path}", shell=True)


def decompress(archive, dest):
    subprocess.call(f"tar xzf {archive} -C {dest}", shell=True)


def checksum(path):
    return subprocess.check_output(f"md5sum {path}", shell=True).decode().split()[0]


def list_files(path: str) -> list[str]:
    return os.listdir(path)


def file_size(path: str) -> int:
    return os.path.getsize(path)


result: str = file_size("/tmp")
count: int = list_files("/tmp")
