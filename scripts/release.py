from pathlib import Path
import zipfile, subprocess, hashlib

target = Path("release/jhhy-desktop.zip")
target.parent.mkdir(exist_ok=True)
files = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
    for name in files:
        if not name or name.startswith(
            (".github/", "upstream/", "data/", "knowledge/internal/")
        ):
            continue
        if name not in (".env.example",) and (
            name.startswith(".env")
            or name.endswith((".db", ".log", "local.json", ".pem"))
        ):
            raise ValueError("Sensitive path")
        z.write(name)
print(hashlib.sha256(target.read_bytes()).hexdigest(), target)
