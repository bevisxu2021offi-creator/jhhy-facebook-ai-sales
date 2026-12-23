import os, sys, asyncio, hashlib, hmac, secrets, time, threading, json, subprocess, re
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from .channels import adapter, Meta, ingest, dispatch
from .workflow import state, event, receive

home = Path(os.environ.get("JHHY_HOME", "."))
sys.path.insert(0, str(Path("scripts").resolve()))
import local

cfg = {}
runtime = {}
tickets = {}
sessions = set()
seen = set()
checks = {}
hooks = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
secret_names = {"secret", "token", "MODEL_KEY", "TAVILY_API_KEY", "RESEARCH_TOKEN"}


def vault(key, value=None):
    import keyring

    service = "JHHY Sales " + str(home) + "/" + cfg["channel"]
    if key == "MODEL_KEY":
        service += "/" + cfg.get("PROVIDER", "mock")
    if value is not None:
        keyring.set_password(service, key, value)
    return keyring.get_password(service, key)


def save():
    local.write(
        local.CONF,
        {k: v for k, v in cfg.items() if k not in secret_names and k != "verified"},
    )


def configure():
    cfg.update(local.read(local.CONF))
    cfg.update(
        governed=True,
        verified=False,
        send=False,
        auto=False,
        last_event=None,
        last_plugin=None,
    )
    runtime.update(local.read(local.RUN))
    os.environ["SALES_CHANNEL"] = active()
    if cfg.get("minutes"):
        os.environ["JHHY_MINUTES"] = json.dumps(cfg["minutes"])
    for k in secret_names:
        if cfg.get("stored_" + k):
            try:
                cfg[k] = vault(k) or ""
            except Exception:
                checks[k] = "failed"
    for k in (
        "endpoint",
        "timeout",
        "PROVIDER",
        "MODEL",
        "MODEL_CAP",
        "MODEL_KEY",
        "TAVILY_API_KEY",
        "RESEARCH_TOKEN",
        "RESEARCH_URL",
        "RESEARCH_CAP",
        "REVIEWED_URLS",
    ):
        if k in cfg:
            os.environ[k] = str(cfg[k])


def status():
    return {
        k: cfg.get(k)
        for k in (
            "channel",
            "endpoint",
            "timeout",
            "waba",
            "account",
            "graph",
            "verified",
            "send",
            "auto",
            "limit",
            "cooldown",
            "desktop",
            "repeat",
            "sound",
            "autostart",
            "MODEL",
            "PROVIDER",
            "MODEL_CAP",
            "RESEARCH_CAP",
            "RESEARCH_URL",
            "REVIEWED_URLS",
            "callback",
            "last_event",
            "last_plugin",
        )
    } | dict(
        checks=checks, hook=runtime.get("hook"), home=str(home), version=local.VERSION
    )


def ok(req):
    return req.cookies.get("jhhy") in sessions


def active():
    return cfg.get("channel", "")


@hooks.get("/webhook")
def challenge(req: Request):
    q = req.query_params
    if (
        active() not in ("whatsapp", "facebook")
        or not cfg.get("verify")
        or q.get("hub.mode") != "subscribe"
        or not hmac.compare_digest(q.get("hub.verify_token", ""), cfg["verify"])
    ):
        raise HTTPException(403)
    checks["callback"] = "connected"
    return PlainTextResponse(q.get("hub.challenge", ""))


@hooks.post("/webhook")
async def callback(req: Request):
    a = adapter(cfg)
    if not isinstance(a, Meta):
        raise HTTPException(404)
    raw = await req.body()
    if len(raw) > 2000000:
        raise HTTPException(413)
    if not a.verify_webhook(raw, req.headers.get("x-hub-signature-256")):
        raise HTTPException(403)
    try:
        messages = list(a.receive_message(json.loads(raw)))
    except (KeyError, TypeError, ValueError, AttributeError):
        raise HTTPException(400)
    with state() as d:
        for msg in messages:
            ingest(d, msg)
    if messages:
        cfg["last_event"] = time.time()
        checks["callback"] = "connected"
    return {"received": len(messages)}


def seed(d):
    if d.get("demo_seeded") or d["chats"]:
        return
    for i, (name, text) in enumerate(
        json.load(open("tests/fixtures/leads.json", encoding="utf8"))
    ):
        receive(d, str(i), name, text, "demo" + str(i))
    d["demo_seeded"] = True


def notify(priority):
    msg = priority + " 询盘待人工跟进，请打开 JHHY"
    if sys.platform == "darwin":
        subprocess.run(
            [
                "osascript",
                "-e",
                "display notification "
                + json.dumps(msg, ensure_ascii=False)
                + ' with title "JHHY Sales"',
            ],
            timeout=6,
            check=True,
        )
    elif os.name == "nt":
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                """Add-Type -AssemblyName System.Windows.Forms; $n=New-Object System.Windows.Forms.NotifyIcon; $n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;$n.ShowBalloonTip(4000,'JHHY','"""
                + priority
                + """ sales follow-up',[System.Windows.Forms.ToolTipIcon]::Info);Start-Sleep 5;$n.Dispose()""",
            ],
            timeout=12,
            check=True,
        )
    else:
        raise ValueError("unsupported")


def pulse():
    jobs = []
    alerts = []
    with state() as d:
        now = time.time()
        for c in d["chats"].values():
            if c["source"] not in (active(), "mock" if active() == "demo" else ""):
                continue
            if c.get("follow") and not c.get("ack") and c.get("remind", 0) <= now:
                event(d, c["id"], c["priority"] + " 人工跟进待确认")
                alerts.append(c["priority"])
                c["remind"] = now + cfg.get("repeat", 300)
            if (
                c["source"] == active()
                and c.get("pending")
                and c["pending"] <= now
                and c["mode"] == "Auto"
            ):
                jobs.append((c["id"], c["revision"]))
    for id, rev in jobs:
        dispatch(adapter(cfg), id, rev, auto=True)
        with state() as d:
            c = d["chats"].get(id)
            if c and c["revision"] == rev:
                c["pending"] = None
    if alerts and cfg.get("desktop"):
        try:
            notify(sorted(alerts)[0])
        except Exception:
            checks["desktop"] = "failed"


def recover():
    with state() as d:
        if active() == "demo":
            seed(d)
        for c in d["chats"].values():
            if c.get("delivery", {}).get("status") == "sending":
                c["delivery"]["status"] = "unknown"
                c.update(human=True, pending=None)
                event(d, c["id"], "发送状态未知，先人工对账")
            if c.get("pending") and c["source"] != "mock":
                c["pending"] = None


async def control(action: str, req: Request):
    nonce = req.headers.get("x-nonce", "")

    def sign(p):
        return hmac.new(
            runtime["control"].encode(), (p + nonce).encode(), "sha256"
        ).hexdigest()

    if (
        not nonce
        or nonce in seen
        or not hmac.compare_digest(req.headers.get("x-control", ""), sign(action))
    ):
        raise HTTPException(403)
    seen.add(nonce)
    result = {"proof": sign("response")}
    if action == "login":
        t = secrets.token_hex(24)
        tickets[t] = time.time() + 120
        result["ticket"] = t
    elif action == "stop":
        server.should_exit = True
    return result


async def login(req: Request):
    if (
        req.headers.get("x-local") != "1"
        or tickets.pop((await req.json()).get("ticket", ""), 0) < time.time()
    ):
        raise HTTPException(403)
    key = secrets.token_hex(32)
    sessions.add(key)
    r = JSONResponse({"ok": True})
    r.set_cookie("jhhy", key, httponly=True, samesite="strict")
    return r


def serve():
    global server
    import uvicorn

    configure()
    from .main import app

    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=runtime["port"], access_log=False)
    )
    callback_server = uvicorn.Server(
        uvicorn.Config(
            hooks,
            host="127.0.0.1",
            port=runtime["hook"],
            access_log=False,
            lifespan="off",
        )
    )

    def run():
        try:
            callback_server.run()
        except BaseException:
            checks["callback"] = "failed"

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    try:
        server.run()
    finally:
        callback_server.should_exit = True


def test_service(kind):
    import httpx

    try:
        if kind == "official":
            a = adapter(cfg)
            s = a.health_check()["status"]
            cfg["verified"] = s == "connected"
            if not cfg["verified"]:
                cfg.update(send=False, auto=False)
                save()
        elif kind == "model":
            from .engine import config

            p = cfg.get("PROVIDER", "mock")
            if p == "mock":
                return "demo"
            if p != "ollama" and not cfg.get("MODEL_KEY"):
                return "unconfigured"
            data = (
                httpx.get(
                    (cfg.get("endpoint") if p == "custom" else config("models")[p])
                    + "/models",
                    headers={
                        "Authorization": "Bearer " + cfg.get("MODEL_KEY", "local")
                    },
                    timeout=10,
                )
                .raise_for_status()
                .json()
            )
            s = (
                "connected"
                if cfg.get("MODEL") in [x["id"] for x in data["data"]]
                else "failed"
            )
        elif kind == "research":
            if not cfg.get("RESEARCH_URL"):
                return "unconfigured"
            resp = (
                httpx.get(
                    cfg["RESEARCH_URL"] + "/openapi.json",
                    timeout=10,
                    headers=(
                        {"Authorization": "Bearer " + cfg["RESEARCH_TOKEN"]}
                        if cfg.get("RESEARCH_TOKEN")
                        else {}
                    ),
                )
                .raise_for_status()
                .json()
            )
            s = "connected" if "/research" in resp["paths"] else "failed"
        elif kind == "plugin":
            s = (
                "connected"
                if time.time() - cfg.get("last_plugin", 0) < 90
                else "unconfigured"
            )
        elif kind == "desktop":
            notify("P1")
            s = "requested"
        else:
            s = "unsupported"
        return s
    except Exception:
        return "failed"


def setup(op: str, req: Request, b: dict):
    if not req.state.admin:
        raise HTTPException(403)
    if not active() and op != "choose":
        raise HTTPException(409, "请先选择渠道")
    if op == "choose":
        channel = b.get("channel")
        if active() or channel not in ("demo", "whatsapp", "facebook"):
            raise HTTPException(409, "每个安装仅选一个渠道")
        with state() as d:
            if channel == "demo":
                seed(d)
            else:
                # V1 demo data stays recoverable without polluting the working inbox.
                d.setdefault(
                    "archive_v1", {k: d[k] for k in ["chats", "reports", "events"]}
                )
                d.update(chats={}, reports=[], events=[])
            cfg.update(channel=channel)
            os.environ["SALES_CHANNEL"] = channel
            save()
            local.plugin()
            report = local.read(home / "installation.json")
            report.update(channel=channel)
            local.write(home / "installation.json", report)
    elif op == "check":
        key = b["service"]
        checks[key] = test_service(key)
        return {"status": checks[key]}
    elif op == "settings":
        if not active():
            raise HTTPException(409)
        for k in (
            "endpoint",
            "timeout",
            "waba",
            "account",
            "graph",
            "callback",
            "MODEL",
            "PROVIDER",
            "RESEARCH_URL",
            "REVIEWED_URLS",
        ):
            if k not in b:
                continue
            value = str(b[k]).strip()
            if k == "PROVIDER" and value not in (
                "mock",
                "ollama",
                "deepseek",
                "openrouter",
                "openai",
                "custom",
            ):
                raise HTTPException(422)
            if (
                k == "RESEARCH_URL"
                and value
                and not re.fullmatch(r"http://127\.0\.0\.1:\d{2,5}", value)
            ):
                raise HTTPException(422, "背调仅允许本机端口")
            if (
                k == "callback"
                and value
                and not re.fullmatch("https://[A-Za-z0-9.-]+/webhook", value)
            ):
                raise HTTPException(422, "请填写公开 HTTPS 回调地址，路径 /webhook")
            if k in ("account", "graph", "callback") and value != cfg.get(k):
                cfg.update(send=False, auto=False, verified=False, last_event=None)
                checks.pop("official", None)
                checks.pop("callback", None)
            if k == "timeout":
                if not value:
                    continue
                if not value.isdigit() or not 5 <= int(value) <= 180:
                    raise HTTPException(422, "超时范围 5 到 180 秒")
                value = int(value)
            if (
                k == "endpoint"
                and value
                and not re.fullmatch(
                    r"(?:https://[a-zA-Z0-9.-]+|http://127\.0\.0\.1:\d{2,5})(?:/[\w.-]+)*",
                    value,
                )
            ):
                raise HTTPException(422, "请使用可信 HTTPS 地址或本机服务地址")
            if k in ("endpoint", "MODEL", "PROVIDER") and value != cfg.get(k):
                checks.pop("probe", None)
                checks.pop("models", None)
            if k in ("endpoint", "PROVIDER") and value != cfg.get(k):
                cfg.pop("stored_MODEL_KEY", None)
                cfg.pop("MODEL_KEY", None)
                os.environ.pop("MODEL_KEY", None)
                checks.pop("model", None)
            cfg[k] = value
        for k in ("desktop", "sound", "autostart"):
            if type(b.get(k)) == bool:
                cfg[k] = b[k]
        for k, lo, hi in [
            ("limit", 1, 10),
            ("cooldown", 10, 86400),
            ("repeat", 60, 86400),
            ("MODEL_CAP", 0, 100),
            ("RESEARCH_CAP", 0, 100),
        ]:
            if k in b:
                v = float(b[k])
                if not lo <= v <= hi:
                    raise HTTPException(422, "超出设置范围")
                cfg[k] = v
        for k in secret_names:
            if not b.get(k):
                continue
            try:
                v = vault(k, b[k])
            except Exception:
                raise HTTPException(409, "系统密钥存储不可用，密钥未写入配置文件")
            if not v:
                raise HTTPException(409, "密钥未保存")
            cfg[k] = v
            cfg["stored_" + k] = True
            if k in ("secret", "token"):
                cfg.update(verified=False, send=False, auto=False, last_event=None)
                checks.pop("official", None)
                checks.pop("callback", None)
        if (
            "autostart" in b
            and local.read(local.CONF).get("autostart", False) != cfg["autostart"]
        ):
            local.shortcuts(cfg["autostart"])
        if "minutes" in b:
            values = b["minutes"]
            if len(values) != 5 or not all(
                type(x) == int and 1 <= x <= 10080 for x in values
            ):
                raise HTTPException(422)
            cfg["minutes"] = values
            os.environ["JHHY_MINUTES"] = json.dumps(values)
        save()
        for k in (
            "endpoint",
            "timeout",
            "MODEL",
            "PROVIDER",
            "MODEL_CAP",
            "MODEL_KEY",
            "RESEARCH_URL",
            "RESEARCH_TOKEN",
            "RESEARCH_CAP",
            "REVIEWED_URLS",
            "TAVILY_API_KEY",
        ):
            if k in cfg:
                os.environ[k] = str(cfg[k])
    elif op == "permissions":
        if b.get("send") is True:
            if (
                not cfg.get("verified")
                or not cfg.get("last_event")
                or not cfg.get("secret")
                or checks.get("callback") != "connected"
                or b.get("confirm") != active()
            ):
                raise HTTPException(409, "需验证官方连接、签名回调与渠道确认")
            cfg.update(send=True, auto=b.get("auto") is True)
        else:
            cfg.update(send=False, auto=False)
        save()
    elif op == "send":
        if b.get("confirm") != active() or not isinstance(adapter(cfg), Meta):
            raise HTTPException(403)
        return dispatch(adapter(cfg), b["id"], b["revision"], b["text"])
    elif op == "resolve":
        with state() as d:
            c = d["chats"][b["id"]]
            attempt = c.get("delivery", {})
            if (
                attempt.get("status") not in ("unknown", "failed")
                or b.get("revision") != attempt.get("revision")
                or b.get("outcome") not in ("confirmed", "not_sent")
            ):
                raise HTTPException(409, "请刷新并核对发送状态")
            c.setdefault("attempts", []).append(attempt.copy())
            attempt.update(status=b["outcome"], checked=time.time())
            c.update(human=True, pending=None)
            if c["revision"] == attempt["revision"]:
                if b["outcome"] == "confirmed":
                    c.update(unread=0, draft="", zh="")
                else:
                    c.update(unread=max(c["unread"], 1))
                    for m in c["messages"]:
                        if m.get("reply_to") == attempt["revision"]:
                            m.pop("reply_to")
            event(d, c["id"], "人工核对平台回执 · " + b["outcome"])
    elif op == "follow":
        with state() as d:
            c = d["chats"][b["id"]]
            c.update(
                human_followup_completed=b.get("ack") is True,
                ack=b.get("ack") is True,
                remind=time.time() + 600,
            )
            event(d, c["id"], "人工已确认处理" if c["ack"] else "十分钟后提醒")
    elif op == "backup":
        return {"file": str(local.backup())}
    elif op == "verify":
        return {"verify": cfg["verify"]}
    elif op == "doctor":
        return local.report()
    elif op == "update":
        from upgrade import latest

        try:
            r = latest()
            r.pop("asset", None)
            return r
        except Exception:
            raise HTTPException(502, "GitHub 查询失败")
    elif op == "export":
        with state() as d:
            internal = b.get("internal") is True
            items = []
            seen_sources = set()
            for x in d["kb"]:
                if x["source"] in seen_sources:
                    continue
                seen_sources.add(x["source"])
                if (x["scope"] == "内部") != internal:
                    continue
                if not internal and (
                    not x["public"]
                    or x["status"] != "已审核"
                    or x.get("expires")
                    and x["expires"] < time.time()
                ):
                    continue
                items.append(
                    {
                        k: x.get(k)
                        for k in (
                            "source",
                            "product",
                            "content",
                            "scope",
                            "updated",
                            "expires",
                            "version",
                        )
                    }
                )
            return dict(
                format="jhhy-kb-2",
                internal=internal,
                updated=int(time.time()),
                items=items,
            )
    elif op == "import":
        from .store import version

        if (
            b.get("format") != "jhhy-kb-2"
            or type(b.get("internal")) != bool
            or not isinstance(b.get("items"), list)
        ):
            raise HTTPException(422)
        with state() as d:
            for x in b["items"]:
                if not all(
                    isinstance(x.get(k), str) and x[k]
                    for k in ("product", "source", "content", "scope")
                ):
                    raise HTTPException(422)
                sensitive = (
                    b["internal"]
                    or x["scope"] == "内部"
                    or re.search("利润|底价|成本|margin|cost price", x["content"], re.I)
                )
                src = ("内部导入/" if sensitive else "公开导入/") + x["source"]
                version(
                    d,
                    dict(
                        source=src,
                        product=x["product"],
                        content=x["content"],
                        scope="内部" if sensitive else "参考",
                        public=False,
                        status="待审核",
                        expires=x.get("expires"),
                        origin_version=x.get("version"),
                    ),
                )
    elif op == "login":
        raise HTTPException(403)
    else:
        raise HTTPException(404)
    return {"status": "saved"}
