import asyncio, contextlib, hashlib, hmac, json, io, subprocess, sys, logging
from fastapi import FastAPI, HTTPException, Request, UploadFile, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .workflow import *
from .store import refresh, version
from threading import Lock

refresh_lock = Lock()
from .engine import Inquiry
from .env import load_env

desktop_mode = bool(os.getenv("JHHY_HOME")) and os.getenv("TEST_MODE") != "1"
if desktop_mode:
    from . import desktop
else:
    load_env()


async def loop(fn):
    while True:
        try:
            await asyncio.to_thread(fn)
        except Exception as ex:
            logging.warning("worker %s", type(ex).__name__)
        await asyncio.sleep(1)


def clock():
    with state() as d:
        tick(d)


@contextlib.asynccontextmanager
async def life(app):
    with state() as d:
        refresh(d)
        for c in d["chats"].values():
            c["quick"] = quick(c["profile"])
        for a in d["reports"]:
            if a["status"] == "调查中":
                a["status"] = "中断待复核"
        if not d.get("initialized"):
            d["initialized"] = True
            if os.getenv("SEED", "1") == "1":
                for i, (name, t) in enumerate(
                    json.load(open("tests/fixtures/leads.json"))
                ):
                    receive(
                        d,
                        str(i),
                        name,
                        t,
                        "demo" + str(i),
                        time.time()
                        - [240, 75, 620, 350, 1320, 765, 160, 90, 360, 400, 220, 500][
                            i
                        ],
                    )
    tasks = [asyncio.create_task(loop(f)) for f in (clock, work)]
    if desktop_mode:
        desktop.recover()
        tasks.append(asyncio.create_task(loop(desktop.pulse)))
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(lifespan=life, docs_url=None, redoc_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.middleware("http")
async def guard(req: Request, call):
    if req.url.path.startswith("/api/"):
        token = (
            os.getenv("ADMIN_KEY", "")
            if desktop_mode and desktop.ok(req)
            else req.headers.get("x-key", "")
        )
        admin = os.getenv("ADMIN_KEY", "")
        if req.headers.get("x-local") != "1" or (
            admin
            and not hmac.compare_digest(token, admin)
            and not (token and hmac.compare_digest(token, os.getenv("STAFF_KEY", "")))
        ):
            return JSONResponse({"detail": "请输入本机访问密钥"}, 401)
        req.state.admin = not admin or hmac.compare_digest(token, admin)
    res = await call(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Frame-Options"] = "DENY"
    return res


def admin(req):
    if not req.state.admin:
        raise HTTPException(403, "仅管理员")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": desktop.local.VERSION if desktop_mode else "legacy",
        "desktop": desktop_mode,
    }


@app.get("/mock")
def mock_page():
    from fastapi.responses import FileResponse

    return FileResponse("tests/fixtures/chat.html")


@app.get("/api/state")
def view(req: Request):
    from .business import statistics

    with state() as d:
        return dict(
            {
                k: v
                for k, v in d.items()
                if k not in ("training_archive", "archive_v1", "feedback", "questions")
            },
            feedback=d.get("feedback", []) if req.state.admin else [],
            center=statistics(d) if desktop_mode and req.state.admin else {},
            local=desktop.status() if desktop_mode else None,
            admin=req.state.admin,
            kb=d["kb"] if req.state.admin else [],
            rules={k: config(k) for k in ("scoring", "priority")},
            provider=os.getenv("PROVIDER", "mock"),
            window=config("reply-policy")["window"],
        )


@app.get("/api/schema")
def schema():
    return Inquiry.model_json_schema()


@app.post("/assist")
def assist(body: dict, req: Request):
    if (
        req.headers.get("x-local") != "1"
        or os.getenv("ADMIN_KEY")
        and not (
            os.getenv("EXT_KEY")
            and hmac.compare_digest(req.headers.get("x-key", ""), os.environ["EXT_KEY"])
        )
    ):
        raise HTTPException(403)
    if desktop_mode:
        if not desktop.active() or body.get("channel") != desktop.active():
            raise HTTPException(403)
        desktop.cfg["last_plugin"] = time.time()
    from .business import assist as enrich, edit

    if desktop_mode and body.get("ping"):
        return {"ok": True}
    a = analyze(body["messages"][-20:])
    if desktop_mode:
        with state() as d:
            enrich(d, a, body["messages"][-1])
            if d.get("default_mode") == "Manual":
                a.update(draft="", zh="")
            if body.get("suggest"):
                import uuid
                from .business import redact

                edit(
                    d,
                    dict(
                        category=(
                            "标准话术" if body["suggest"] == "template" else "产品资料"
                        ),
                        title="插件建议 " + uuid.uuid4().hex[:8],
                        content=redact(str(body["content"])[:2000]),
                        origin="插件人工提交",
                        scope="销售",
                    ),
                )
    from .translation import gloss

    if body.get("variant") and a["draft"] and not a["blocked"] and a["question_ids"]:
        from .engine import prompts

        def alternate(lang):
            opts = prompts[lang].split("|")
            return " ".join(opts[i] for i in a["question_ids"][:2][::-1])

        a.update(draft=alternate(a["profile"]["language"]), zh=alternate("zh"))
    a["gloss"] = gloss(a, body["messages"][-1])
    a["summary"] = ("本地线索 · " if desktop_mode else "模拟 · ") + json.dumps(
        quick(a["profile"]), ensure_ascii=False
    )
    return a


@app.post("/agentbot")
async def agent(req: Request):
    raw = await req.body()
    secret = os.getenv("BOT_SECRET")
    if (
        not secret
        or not os.getenv("ADMIN_KEY")
        or not hmac.compare_digest(
            hmac.new(secret.encode(), raw, "sha256").hexdigest(),
            req.headers.get("x-bridge-signature", ""),
        )
    ):
        raise HTTPException(403)
    b = json.loads(raw)
    if desktop_mode:
        raise HTTPException(403)
    if b.get("event") != "message_created" or b.get("private") or not b.get("content"):
        return {}
    account = str(b["account"]["id"])
    conv = b["conversation"]
    conv.setdefault("inbox_id", b.get("inbox", {}).get("id"))
    if account != os.getenv("ACCOUNT_ID") or str(conv["inbox_id"]) != os.getenv(
        "INBOX_ID"
    ):
        raise HTTPException(403)
    id = f"cw-{account}-{int(conv['id'])}"
    with state() as d:
        if (
            b["message_type"] == "incoming"
            and b.get("sender", {}).get("type", "contact").lower() == "contact"
        ):
            from datetime import datetime

            stamp = b["created_at"]
            receive(
                d,
                id,
                b["sender"]["name"],
                b["content"],
                str(b["id"]),
                (
                    float(stamp)
                    if isinstance(stamp, (int, float))
                    else datetime.fromisoformat(stamp).timestamp()
                ),
                "chatwoot",
            )
        elif (
            b["message_type"] == "outgoing"
            and id in d["chats"]
            and b.get("sender", {}).get("type", "").lower() == "user"
        ):
            c = d["chats"][id]
            mid = str(b["id"])
            if not any(m["mid"] == mid for m in c["messages"]):
                c["messages"].append(
                    dict(mid=mid, out=True, text=b["content"], time=time.time())
                )
                c.update(human=True, pending=None, unread=0, draft="", zh="")
    return {"readOnly": True}


@app.post("/api/action")
def action(req: Request, b: dict):
    op = b["op"]
    if desktop_mode and op in ("in", "send") and desktop.active() != "demo":
        raise HTTPException(403, "只允许 Demo 模式模拟消息")
    id = b.get("id") or uuid.uuid4().hex
    if not isinstance(id, str) or len(id) > 120:
        raise HTTPException(422, "会话标识无效")
    with state() as d:
        c = d["chats"].get(id)
        if desktop_mode and not desktop.active():
            raise HTTPException(409, "请先选择渠道")
        if op == "in":
            if c and c["source"] != "mock":
                raise HTTPException(403)
            if (
                not isinstance(id, str)
                or id.startswith("cw-")
                or not isinstance(b.get("text"), str)
                or not isinstance(b.get("name", ""), str)
            ):
                raise HTTPException(422, "模拟会话标识或内容无效")
            text = b["text"].strip()[:4000]
            if not text:
                raise HTTPException(422, "请输入询盘")
            receive(
                d,
                id,
                b.get("name") or "模拟客户",
                text,
                b.get("mid") or uuid.uuid4().hex,
            )
        elif op == "research":
            company = b["company"].strip()
            if not company:
                raise HTTPException(422)
            if company.startswith(("http://", "https://")):
                from urllib.parse import urlparse

                b["url"] = company
                company = urlparse(company).hostname or ""
            if not company or company.lower() in (
                "gmail.com",
                "hotmail.com",
                "outlook.com",
                "yahoo.com",
                "qq.com",
            ):
                raise HTTPException(422, "请提供明确的企业标识")
            if b.get("level") == 2:
                admin(req)
            id = queue(d, company, b.get("url") or None, b.get("level", 1), True)
        elif op == "settings":
            admin(req)
            for key, v in b["settings"].items():
                if (
                    key in d["settings"]
                    and isinstance(v, (float, int))
                    and v >= int(key == "retention")
                ):
                    d["settings"][key] = v
                    if key == "retention":
                        d["settings"]["retention_confirmed"] = True
        elif op == "knowledge":
            admin(req)
            x = b["item"]
            old = next((a for a in d["kb"] if a["source"] == x["source"]), {})
            if old.get("category"):
                raise HTTPException(409, "请在公司资料中审核此项")
            internal = (
                old.get("scope") == "内部"
                or x["scope"] == "内部"
                or re.search(
                    "利润|成本|底价|价格表|margin|supplier price|cost price",
                    x["content"],
                    re.I,
                )
            )
            version(
                d,
                dict(
                    source=x["source"],
                    product=x["product"],
                    content=x["content"],
                    scope="内部" if internal else x["scope"],
                    public=bool(x["public"] and not internal),
                    status=x["status"],
                    expires=x.get("expires"),
                    hash=old.get("hash"),
                ),
            )
        elif not c:
            raise HTTPException(404)
        elif op == "delete":
            admin(req)
            purge(d, id)
        elif op == "send":
            if c["revision"] != b["revision"]:
                raise HTTPException(409, "已有新询盘，请重新确认")
            try:
                outgoing(d, c, b["text"])
            except ValueError as e:
                raise HTTPException(409, str(e))
        elif op == "edit":
            patch = {
                k: v
                for k, v in b["patch"].items()
                if k in ("human", "owner", "mode", "stage", "grade", "risk", "priority")
            }
            if "human" in patch and type(patch["human"]) is not bool:
                raise HTTPException(422, "接管状态无效")
            if "stage" in patch and (patch["stage"] == "L7" or c["stage"] == "L7"):
                admin(req)
            for k, pattern in {
                "stage": "L[0-8]",
                "risk": "V[1-5]",
                "grade": "[SABCDU]",
                "priority": "P[0-4]",
                "mode": "Manual|Auto|Copilot",
            }.items():
                if k in patch and not re.fullmatch(pattern, str(patch[k])):
                    raise HTTPException(422, "无效评级或模式")
            if "priority" in patch:
                patch["due"] = (
                    c["last"]
                    + config("priority")["minutes"][int(patch["priority"][1])] * 60
                )
            if patch.get("human") is False:
                c["streak"] = 0
            if patch.get("human") or "mode" in patch:
                patch["pending"] = None
            if patch.get("mode") == "Manual":
                patch.update(draft="", zh="")
            if patch.get("mode") in ("Copilot", "Auto"):
                a = analyze(c["profile"]["evidence"])
                patch.update(draft=a["draft"], zh=a["zh"])
            if patch.get("stage") == "L7":
                patch.update(human=True, pending=None)
            c.update(patch)
            c["history"].append(dict(time=time.time(), manual=patch))
            event(d, id, "人工修改 " + str(patch))
        else:
            raise HTTPException(400)
    return dict(id=id)


def crawl():
    if not refresh_lock.acquire(blocking=False):
        return
    try:
        run_refresh()
    finally:
        refresh_lock.release()


def run_refresh():
    result = subprocess.run([sys.executable, "scripts/crawl.py"], check=False)
    with state() as d:
        refresh(d)
        event(
            d,
            "",
            (
                "官网刷新结束，请核对条目"
                if result.returncode == 0
                else "部分页面刷新失败，已保留旧内容，请检查日志"
            ),
        )


@app.post("/api/refresh")
def update(req: Request, tasks: BackgroundTasks):
    admin(req)
    tasks.add_task(crawl)
    return {}


@app.post("/api/import")
def upload(req: Request, file: UploadFile, internal: bool = True):
    admin(req)
    raw = file.file.read(10000001)
    if len(raw) > 10000000:
        raise HTTPException(413)
    f = io.BytesIO(raw)
    ext = file.filename.split(".")[-1].lower()
    try:
        if ext == "pdf":
            from pypdf import PdfReader

            text = "\n".join(x.extract_text() for x in PdfReader(f).pages)
        elif ext == "docx":
            import docx

            text = "\n".join(x.text for x in docx.Document(f).paragraphs)
        elif ext == "xlsx":
            import openpyxl

            text = "\n".join(
                str(row)
                for sheet in openpyxl.load_workbook(f, read_only=True, data_only=True)
                for row in sheet.values
            )
        elif ext in ["md", "csv", "txt"]:
            text = raw.decode("utf-8-sig")
        elif ext in ["png", "jpg", "jpeg", "webp"]:
            import base64

            text = "data:image/" + ext + ";base64," + base64.b64encode(raw).decode()
        else:
            raise ValueError()
    except Exception:
        raise HTTPException(422, "格式不支持或文件损坏")
    with state() as d:
        name = "文件/" + file.filename
        old = next((x for x in d["kb"] if x["source"] == name), {})
        internal = bool(
            internal
            or old.get("scope") == "内部"
            or re.search(
                "利润|成本|底价|价格表|margin|supplier price|cost price",
                file.filename + " " + text[:100000],
                re.I,
            )
        )
        version(
            d,
            dict(
                source=name,
                content=text,
                scope="内部" if internal else "产品",
                product=file.filename,
                public=False,
                status="待审核",
                expires=None,
            ),
        )
    return {}


@app.post("/api/translate")
def translation(req: Request, b: dict):
    from .translation import translate

    admin(req)
    try:
        translate(b["id"], b["mid"])
    except Exception:
        raise HTTPException(409, "翻译失败，请检查服务端模型、额度及密钥")
    return {}


@app.post("/api/compose")
def compose(req: Request, b: dict):
    admin(req)
    from .planner import plan

    try:
        return plan(
            b["id"], b["revision"], contextual=desktop_mode and b.get("context") is True
        )
    except (ValueError, KeyError, httpx.HTTPError, IndexError, TypeError):
        raise HTTPException(409, "未采用模型建议，请检查会话、模型返回或预算")


@app.get("/api/reports.xlsx")
def excel():
    import openpyxl
    from fastapi.responses import Response

    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(["企业", "状态", "来源", "摘要", "可信度"])
    with state() as d:
        for a in d["reports"]:
            sheet.append(
                [
                    a["company"],
                    a["status"],
                    " ".join(a["sources"]),
                    a["summary"],
                    a["confidence"],
                ]
            )
            for cell in sheet[sheet.max_row]:
                cell.data_type = "s"
    f = io.BytesIO()
    book.save(f)
    return Response(
        f.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if desktop_mode:
    from . import desk

    app.mount("/ocr", StaticFiles(directory=str(desktop.home / "assets/extension")))
    app.post("/api/v3/document")(desk.document)
    app.post("/api/v3/{op}")(desk.endpoint)
    app.post("/local/{action}")(desktop.control)
    app.post("/session")(desktop.login)
    app.post("/api/v2/{op}")(desktop.setup)
app.mount(
    "/",
    StaticFiles(
        directory=(
            str(desktop.home / "assets/dashboard")
            if desktop_mode
            else "apps/dashboard/dist"
        ),
        html=True,
    ),
)
