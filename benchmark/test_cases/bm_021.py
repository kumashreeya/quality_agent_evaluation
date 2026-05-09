"""File management service."""
import os
import subprocess
import tempfile


def read_file(filename):
    """Read user file."""
    path = "/var/data/" + filename
    with open(path, "r") as f:
        return f.read()


def compress(src):
    """Compress a directory."""
    subprocess.call(f"tar czf /tmp/out.tar.gz {src}", shell=True)


def list_dir(path):
    """List directory."""
    return subprocess.check_output(f"ls -la {path}", shell=True).decode()


def set_perms(path):
    """Set file permissions."""
    os.system(f"chmod 777 {path}")


def size(path: str) -> int:
    """Get file size."""
    return os.path.getsize(path)


result: str = size("/tmp/test")


def _unused_temp():
    return tempfile.mktemp()


def _old_reader(f):
    return open(f).read()
