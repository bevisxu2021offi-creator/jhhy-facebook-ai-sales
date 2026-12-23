"""Run against a disposable home only. Never point this script at an employee profile."""

import json, sys, os, tempfile, subprocess, socket, shutil, sqlite3, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
os.chdir(ROOT)
if "JHHY_TEST_HOME" in os.environ:
    folder = Path(os.environ["JHHY_TEST_HOME"]).resolve()
    if not folder.is_relative_to(ROOT / "data"):
        raise ValueError("invalid test path")
else:
    folder = Path(tempfile.mkdtemp(prefix="本地 安装 ")).resolve()
os.environ.update(
    JHHY_HOME=str(folder),
    JHHY_NO_OPEN="1",
    JHHY_NO_SHORTCUT="1",
    JHHY_CHILD="1",
    JHHY_FRESH="1",
    PYTHONUTF8="1",
)
os.environ.pop("SALES_CHANNEL", None)
import local


def cmd(op):
    subprocess.check_call(
        [sys.executable, "scripts/local.py", op], stdout=subprocess.DEVNULL
    )


def post(path, payload, key):
    req = urllib.request.Request(
        base + "/api/" + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-Local": "1", "X-Key": key},
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r)


def run():
    global base
    with socket.socket() as blocker:
        try:
            blocker.bind(("127.0.0.1", 8765))
            blocker.listen()
        except OSError:
            pass
        cmd("install")
        r = local.read(local.RUN)
        assert r["port"] != 8765
        base = "http://127.0.0.1:" + str(r["port"])
        assert local.rpc("health") and local.verify(local.DB) >= 0
        assert local.read(folder / "extension/local.json")["base"] == base
        before = local.CONF.read_bytes()
        cmd("install")
        assert before == local.CONF.read_bytes() and local.read(local.RUN) == r
        print("PASS new/legacy, port fallback, plugin, idempotent install")
        if os.getenv("CHECK_UI"):
            url = base + "/#login=" + local.rpc("login")["ticket"]
            subprocess.run(
                ["node", "tests/e2e/desktop.cjs"], input=url, text=True, check=True
            )
        else:
            post("v2/choose", {"channel": "facebook"}, local.read(local.CONF)["admin"])
        admin = local.read(local.CONF)["admin"]
        item = {
            "product": "Test",
            "source": "test://fixture",
            "scope": "销售",
            "content": "Public description",
            "status": "已审核",
            "public": True,
        }
        post("action", dict(op="knowledge", item=item), admin)
        post(
            "action",
            dict(
                op="knowledge",
                item=dict(
                    item, source="test://private", scope="内部", content="sensitive"
                ),
            ),
            admin,
        )
        public = post("v2/export", {"internal": False}, admin)
        assert len(public["items"]) == 1 and "sensitive" not in str(public)
        post("v2/import", public, admin)
        assert (
            post("v2/export", {"internal": True}, admin)["items"][0]["content"]
            == "sensitive"
        )
        print("PASS isolated knowledge export and reimport")
        cmd("stop")
        assert not local.rpc("health")
        cmd("start")
        assert local.rpc("health") and local.read(local.CONF)["channel"]
        print("PASS stop and restart")
        import upgrade

        failed = folder / "invalid-version"
        failed.mkdir(exist_ok=True)
        try:
            upgrade.deploy(local, failed)
        except subprocess.CalledProcessError:
            pass
        else:
            raise AssertionError()
        assert local.rpc("health") and local.verify(local.DB) >= 0
        print("PASS failed update recovery")


try:
    run()
finally:
    local.stop()
