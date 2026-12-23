"""Run the employee journey against an empty test profile, never against a live desk."""

import os, tempfile, sys, subprocess, pathlib, json

root = pathlib.Path(__file__).resolve().parents[1]
os.chdir(root)
os.environ.update(
    JHHY_HOME=tempfile.mkdtemp(prefix="模拟 JHHY "),
    JHHY_CHILD="1",
    JHHY_NO_OPEN="1",
    JHHY_NO_SHORTCUT="1",
    JHHY_FRESH="1",
)
os.environ.pop("SALES_CHANNEL", None)
import local

try:
    local.migrate()
    if os.name != "nt" and sys.prefix != sys.base_prefix:
        # Never write into the developer virtual environment.
        import zipfile

        with zipfile.ZipFile("bundle/desktop.zip") as z:
            z.extractall(local.HOME / "assets")
        local.start(pathlib.Path(sys.executable))
    else:
        local.start(local.prepare())
    base = "http://127.0.0.1:" + str(local.read(local.RUN)["port"])
    subprocess.run(
        ["node", "tests/e2e/desk.cjs"],
        input=json.dumps(dict(base=base, ticket=local.rpc("login")["ticket"])).encode(),
        check=True,
    )
finally:
    local.stop()
