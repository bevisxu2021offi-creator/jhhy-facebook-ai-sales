import os
from pathlib import Path


def load_env():
    path = Path(".env")
    if not path.exists() or os.getenv("TEST_MODE") == "1":
        return
    for line in path.read_text(encoding="utf8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition("=")
        if key.strip().isidentifier():
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
