"""User-scope installation and process management. Standard library only before bootstrap."""

import os, sys, json, subprocess as sp, sqlite3, time, shutil, platform, socket, secrets, hashlib, zipfile, webbrowser, shlex, hmac, urllib.request, contextlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIN = sys.platform == "win32"
MAC = sys.platform == "darwin"
BASE = Path(
    os.environ.get(
        "LOCALAPPDATA",
        Path.home() / ("Library/Application Support" if MAC else ".local/share"),
    )
)
HOME = (
    Path(os.environ.get("JHHY_HOME", BASE / "JHHY Sales Assistant"))
    .expanduser()
    .resolve()
)
DB = HOME / "local.db"
CONF = HOME / "local.json"
RUN = HOME / "runtime.json"
ACTIVE = HOME / "active.txt"
VERSION = (ROOT / "VERSION").read_text().strip()


def write(path, value):
    tmp = path.with_name(path.name + "." + secrets.token_hex(4))
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else {}


def command(args):
    try:
        return sp.check_output(args, stderr=sp.STDOUT, timeout=6, text=True).strip()
    except Exception:
        return "未检测到"


def report():
    try:
        with socket.create_connection(("github.com", 443), timeout=3):
            network = True
    except OSError:
        network = False
    return dict(
        system=platform.platform(),
        cpu=platform.machine(),
        python=platform.python_version(),
        git=command(["git", "--version"]),
        node=command(["node", "-v"]),
        github=network,
        free_GB=round(shutil.disk_usage(HOME).free / 1e9, 2),
        root=str(ROOT),
        data=str(HOME),
        configured=CONF.exists(),
        db=DB.exists(),
        legacy=(ROOT / "data/local.db").exists(),
        port8765=port(8765) == 8765,
        version=VERSION,
        prebuilt=(ROOT / "bundle/desktop.zip").exists(),
    )


def verify(path):
    if not path.exists():
        raise ValueError("数据库不存在")
    with contextlib.closing(
        sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    ) as db:
        if db.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite 完整性异常")
        d = json.loads(
            db.execute("select payload from workspace where id=1").fetchone()[0]
        )
        if not {"chats", "kb", "settings", "reports", "events", "costs"} <= d.keys():
            raise ValueError("快照缺少必要字段")
        return len(d["chats"])


def backup(src=DB):
    dest = (
        HOME
        / "backups"
        / (
            "snapshot-"
            + time.strftime("%Y%m%d-%H%M%S")
            + "-"
            + secrets.token_hex(3)
            + ".db"
        )
    )
    dest.parent.mkdir(exist_ok=True)
    with contextlib.closing(
        sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)
    ) as a, contextlib.closing(sqlite3.connect(dest)) as b:
        a.backup(b)
    verify(dest)
    return dest


def migrate():
    old = ROOT / "data/local.db"
    if not DB.exists() and old.exists() and os.getenv("JHHY_FRESH") != "1":
        snap = backup(old)
        shutil.copy2(snap, DB)
        verify(DB)
    if not CONF.exists():
        channel = os.getenv("SALES_CHANNEL", "")
        if channel not in ("", "demo", "facebook", "whatsapp"):
            raise ValueError("渠道无效")
        write(
            CONF,
            dict(
                channel=channel,
                admin=secrets.token_hex(32),
                plugin=secrets.token_hex(32),
                verify=secrets.token_hex(20),
                mode="local",
                auto=False,
                send=False,
                limit=3,
                cooldown=60,
                desktop=False,
                repeat=300,
            ),
        )


def port(preferred):
    with socket.socket() as s:
        if not WIN:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", preferred))
        except OSError:
            s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def prepare(extract=True):
    req = ROOT / "requirements.txt"
    digest = hashlib.sha256(req.read_bytes() + sys.version[:6].encode()).hexdigest()[
        :12
    ]
    env = HOME / ("python-" + digest)
    py = env / ("Scripts/python.exe" if WIN else "bin/python")
    if not py.exists():
        sp.check_call([sys.executable, "-m", "venv", str(env)])
    if (
        not (env / "ready").exists()
        or sp.call(
            [
                str(py),
                "-c",
                "import fastapi,uvicorn,httpx,langdetect,keyring,bs4,openpyxl,yaml",
            ]
        )
        != 0
    ):
        sp.check_call(
            [
                str(py),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "-r",
                str(req),
            ]
        )
        sp.check_call([str(py), "-m", "pip", "check"])
        (env / "ready").touch()
    package = ROOT / "bundle/desktop.zip"
    if not package.exists():
        raise RuntimeError("缺少预构建包，请下载完整版本")
    if (
        hashlib.sha256(package.read_bytes()).hexdigest()
        != (ROOT / "bundle/desktop.sha256").read_text().strip()
    ):
        raise RuntimeError("静态包校验失败")
    if extract:
        with zipfile.ZipFile(package) as z:
            z.extractall(HOME / "assets")
    return py


def rpc(path):
    r = read(RUN)
    if not r:
        return None
    try:
        nonce = secrets.token_hex(16)

        def signature(p):
            return hmac.new(
                r["control"].encode(), (p + nonce).encode(), "sha256"
            ).hexdigest()

        url = "http://127.0.0.1:" + str(int(r["port"]))
        req = urllib.request.Request(
            url + "/local/" + path,
            headers={"x-control": signature(path), "x-nonce": nonce},
            method="POST",
        )
        with urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPRedirectHandler()
        ).open(req, timeout=3) as res:
            result = json.load(res)
            if hmac.compare_digest(result["proof"], signature("response")):
                return result
    except Exception:
        return None


def unregister_worker():
    if not MAC or os.getenv("JHHY_CHILD"):
        return
    label = "local.jhhy.v2." + hashlib.sha256(str(HOME).encode()).hexdigest()[:12]
    sp.run(["launchctl", "remove", label], capture_output=True)
    for _ in range(50):
        if sp.run(["launchctl", "list", label], capture_output=True).returncode:
            return
        time.sleep(0.1)
    raise RuntimeError("旧服务还未退出，请稍后重试")


def running_version():
    if not rpc("health"):
        return None
    url = "http://127.0.0.1:" + str(read(RUN)["port"]) + "/health"
    with urllib.request.urlopen(url, timeout=3) as reply:
        return json.load(reply).get("version")


def stop():
    if not rpc("health"):
        return
    if not rpc("stop"):
        raise RuntimeError("无法验证服务，未结束进程")
    unregister_worker()
    for _ in range(50):
        time.sleep(0.2)
        if not rpc("health"):
            return
    raise RuntimeError("服务仍在运行，请检查")


def plugin():
    conf = read(CONF)
    r = read(RUN)
    if not conf or not r:
        return
    target = HOME / "extension"
    shutil.copytree(HOME / "assets/extension", target, dirs_exist_ok=True)
    write(
        target / "local.json",
        dict(
            channel=conf["channel"],
            base="http://127.0.0.1:" + str(r["port"]),
            key=conf["plugin"],
        ),
    )


def start(py):
    if rpc("health"):
        return
    r = dict(control=secrets.token_hex(32), port=port(read(RUN).get("port", 8765)))
    r["hook"] = port(8767 if r["port"] != 8767 else 8768)
    write(RUN, r)
    plugin()
    args = [str(py), str(ROOT / "scripts/local.py"), "worker", str(HOME)]
    log = HOME / "service.log"
    if MAC and not os.getenv("JHHY_CHILD"):
        label = "local.jhhy.v2." + hashlib.sha256(str(HOME).encode()).hexdigest()[:12]
        unregister_worker()
        sp.check_call(
            [
                "launchctl",
                "submit",
                "-l",
                label,
                "-o",
                str(log),
                "-e",
                str(log),
                "--",
                *args,
            ]
        )
    else:
        with log.open("ab") as out:
            sp.Popen(
                args,
                stdin=sp.DEVNULL,
                stdout=out,
                stderr=out,
                start_new_session=not WIN,
                creationflags=0x208 if WIN else 0,
            )
    for _ in range(80):
        time.sleep(0.25)
        if rpc("health"):
            return
    raise RuntimeError("启动失败，请检查 " + str(log))


def shortcuts(auto=False):
    if os.getenv("JHHY_NO_SHORTCUT"):
        return
    if MAC:
        app = Path.home() / "Desktop/JHHY 智能销售助手.app"
        if not app.exists() and shutil.which("osacompile"):
            script = "do shell script " + json.dumps(
                "/bin/bash "
                + shlex.quote(str(ROOT / "scripts/start.sh"))
                + " >> "
                + shlex.quote(str(HOME / "launcher.log"))
                + " 2>&1",
                ensure_ascii=False,
            )
            sp.run(["osacompile", "-o", str(app), "-e", script], capture_output=True)
        path = Path.home() / "Desktop/JHHY 智能销售助手.command"
        if not app.exists() and (not path.exists() or "# JHHY V2" in path.read_text()):
            path.write_text(
                "#!/bin/bash\n# JHHY V2\nexec /bin/bash "
                + shlex.quote(str(ROOT / "scripts/start.sh"))
                + "\n"
            )
            path.chmod(0o700)
        import plistlib

        pl = Path.home() / "Library/LaunchAgents/local.jhhy.sales.start.plist"
        if auto:
            pl.parent.mkdir(exist_ok=True)
            pl.write_bytes(
                plistlib.dumps(
                    dict(
                        Label="local.jhhy.sales.start",
                        ProgramArguments=["/bin/bash", str(ROOT / "scripts/start.sh")],
                        RunAtLoad=True,
                    )
                )
            )
        elif pl.exists():
            pl.unlink()
    elif WIN:
        env = dict(
            os.environ, JHHY_CMD=str(ROOT / "Start.cmd"), JHHY_AUTO=str(int(auto))
        )
        sp.check_call(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                """$w=New-Object -ComObject WScript.Shell; foreach($folder in 'Desktop','Startup'){$f=Join-Path ($w.SpecialFolders.Item($folder)) 'JHHY 智能销售助手.lnk';if($folder -eq 'Startup' -and $env:JHHY_AUTO -eq '0'){if(Test-Path $f){Remove-Item -LiteralPath $f};continue};$s=$w.CreateShortcut($f);$s.TargetPath=$env:JHHY_CMD;$s.Save()}""",
            ],
            env=env,
        )


def worker():
    global HOME, DB, CONF, RUN
    HOME = Path(sys.argv[2])
    RUN = HOME / "runtime.json"
    DB = HOME / "local.db"
    CONF = HOME / "local.json"
    os.environ.update(
        JHHY_HOME=str(HOME),
        PYTHONUTF8="1",
        DB=str(DB),
        ADMIN_KEY=read(CONF)["admin"],
        EXT_KEY=read(CONF)["plugin"],
        SEED="0",
        PROVIDER="mock",
        APP_MODE="local",
    )
    for k in (
        "DATABASE_URL",
        "TEST_MODE",
        "BOT_SECRET",
        "STAFF_KEY",
        "RESEARCH_URL",
        "MODEL_KEY",
        "RESEARCH_TOKEN",
    ):
        os.environ.pop(k, None)
    sys.path.insert(0, str(ROOT))
    from services.bridge.desktop import serve

    serve()


def main(action):
    if action == "worker":
        worker()
        return
    HOME.mkdir(parents=True, exist_ok=True)
    if action == "install" and ACTIVE.exists():
        prior = Path(ACTIVE.read_text(encoding="utf8")).resolve()
        if (
            prior != ROOT
            and (prior / "VERSION").is_file()
            and (prior / "VERSION").read_text().strip().startswith("2.")
        ):
            import upgrade

            # V2 scripts forward start/install to active.txt. Only upgrade an existing
            # profile after a verified backup. Use the old tree for rollback.
            import importlib.util

            spec = importlib.util.spec_from_file_location(
                "prior_install", prior / "scripts/local.py"
            )
            old = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(old)
            old.stop = stop
            upgrade.deploy(old, ROOT)
    if (
        ACTIVE.exists()
        and action != "activate"
        and Path(ACTIVE.read_text(encoding="utf8")).resolve() != ROOT
    ):
        return sp.check_call(
            [
                sys.executable,
                str(Path(ACTIVE.read_text(encoding="utf8")) / "scripts/local.py"),
                action,
            ]
        )
    if action == "stop":
        stop()
        return
    if action == "doctor":
        info = report()
        info["running_version"] = running_version()
        info["service"] = info["running_version"] == VERSION
        info["records"] = verify(DB) if DB.exists() else None
        info["dependencies"] = [
            command([str(p), "-m", "pip", "check"])
            for p in HOME.glob(
                "python-*/" + ("Scripts/python.exe" if WIN else "bin/python")
            )
        ]
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return
    if action == "update":
        from upgrade import update

        return update(sys.modules[__name__])
    if action not in ("start", "install", "activate"):
        raise ValueError(action)
    info = report()
    if info["free_GB"] < 0.6:
        raise RuntimeError("磁盘不足 600 MB")
    current = running_version()
    if current and current != VERSION:
        if action != "activate":
            raise RuntimeError("已运行其他版本，请先备份并升级")
        stop()
    if not rpc("health"):
        py = prepare()
        migrate()
        start(py)
    if running_version() != VERSION:
        raise RuntimeError("运行版本不一致，未完成启动")
    verify(DB)
    ACTIVE.write_text(str(ROOT), encoding="utf8")
    conf = read(CONF)
    try:
        shortcuts(conf.get("autostart", False))
    except Exception:
        print("桌面快捷方式未创建，请用 scripts/start 启动")
    url = "http://127.0.0.1:" + str(read(RUN)["port"])
    info.update(
        url=url, channel=conf["channel"] or "待首次选择", status="本地服务正常", db=True
    )
    write(HOME / "installation.json", info)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    if not os.getenv("JHHY_NO_OPEN") and action != "activate":
        ticket = rpc("login")["ticket"]
        webbrowser.open(url + "/#login=" + ticket)


if __name__ == "__main__":
    os.umask(0o077)
    os.chdir(ROOT)
    action = sys.argv[1]
    if action in ("install", "start") and not os.getenv("JHHY_CHILD"):
        HOME.mkdir(parents=True, exist_ok=True)
        print("正在检查电脑、准备必要组件和公司资料，请稍候…", flush=True)
        try:
            with (HOME / "install.log").open("a", encoding="utf-8") as log:
                # Capture subprocess output too. Do not redirect the worker log.
                stdout, stderr = os.dup(1), os.dup(2)
                try:
                    os.dup2(log.fileno(), 1)
                    os.dup2(log.fileno(), 2)
                    main(action)
                    sys.stdout.flush()
                    sys.stderr.flush()
                except Exception as e:
                    print("启动中断", type(e).__name__, file=log)
                    raise
                finally:
                    os.dup2(stdout, 1)
                    os.dup2(stderr, 2)
            print("准备完成，请查看浏览器。")
        except Exception:
            print(
                "暂时无法启动，请检查网络和磁盘空间，双击 Doctor 查看诊断。原有资料请保留。"
            )
            sys.exit(1)
    else:
        main(action)
