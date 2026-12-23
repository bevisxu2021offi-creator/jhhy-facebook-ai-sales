import time, os, json, re, httpx, uuid
from fastapi import HTTPException, UploadFile, Request
from . import desktop as dt, business as biz
from .store import state
from .engine import config, analyze
from .adapters import completion


def check(req):
    if not req.state.admin or not dt.active():
        raise HTTPException(403, "请重新打开桌面助手并选择平台")


def document(req: Request, file: UploadFile, sheet: int = 0, header: int = 1):
    check(req)
    if not 0 <= sheet < 100 or not 1 <= header <= 100:
        biz.fail("请检查工作表或表头位置")
    try:
        return biz.preview(file.file.read(6000001), file.filename, sheet, header)
    except HTTPException:
        raise
    except Exception:
        biz.fail("文件无法识别，请检查文件、工作表和表头，也可以直接粘贴文字")


def probe(op):
    cfg = dt.cfg
    p = cfg.get("PROVIDER", "mock")
    if p == "mock" or (p != "ollama" and not cfg.get("MODEL_KEY")):
        biz.fail("尚未配置真实模型。仍可使用本地需求摘要和回复建议。")
    model = cfg.get("MODEL")
    if op == "probe" and not model:
        biz.fail("请先选择可用模型")
    unit = cfg.get("MODEL_CAP", 0)
    start = time.monotonic()
    with httpx.Client(timeout=cfg.get("timeout", 30)) as client:
        if op == "models":
            url = cfg.get("endpoint") if p == "custom" else config("models")[p]
            models = (
                client.get(
                    url + "/models",
                    headers={
                        "Authorization": "Bearer " + cfg.get("MODEL_KEY", "local")
                    },
                )
                .raise_for_status()
                .json()["data"]
            )
            return {"names": [x["id"] for x in models][:1000]}
        if p != "ollama" and unit <= 0:
            biz.fail("请先设置单次费用预留和每日限额")
        uid = uuid.uuid4().hex
        with state() as d:
            if (
                unit
                + sum(x["usd"] for x in d["costs"] if x["time"] > time.time() - 86400)
                > d["settings"]["budget"]
            ):
                biz.fail("今日预算不足，请联系负责人。仍可使用本地草稿。")
            d["costs"].append(
                dict(id=uid, time=time.time(), kind=p + "/test", usd=unit)
            )
        res = completion(
            p,
            model,
            "We need 100 container houses for a construction camp in Saudi Arabia.",
            client,
            "Extract product, quantity (integer), country, application. Write an English follow-up reply asking about configuration and port, and its Chinese translation zh. No promises. Return only JSON with those six keys: product,quantity,country,application,reply,zh.",
        )
        with state() as d:
            next(r for r in d["costs"] if r["id"] == uid)["usage"] = res.get("usage")
        obj = json.loads(
            res["choices"][0]["message"]["content"]
            .strip()
            .removeprefix(chr(96) * 3 + "json")
            .removesuffix(chr(96) * 3)
        )
        valid = (
            obj.get("quantity") == 100
            and "saudi" in str(obj.get("country")).lower()
            and "container" in str(obj.get("product")).lower()
            and "camp" in str(obj.get("application")).lower()
            and re.search("[一-鿿]", obj.get("zh", ""))
            and re.search("[A-Za-z]", obj.get("reply", ""))
        )
        return dict(
            result=obj,
            model=res.get("model"),
            usage=res.get("usage"),
            elapsed=round(time.monotonic() - start, 2),
            passed=bool(valid),
        )


def endpoint(req: Request, op: str, b: dict):
    check(req)
    try:
        if op in ("models", "probe"):
            try:
                r = probe(op)
                dt.checks[op] = (
                    "connected" if r.get("passed", r.get("names")) else "failed"
                )
                return r
            except HTTPException:
                raise
            except Exception:
                dt.checks[op] = "failed"
                biz.fail(
                    "模型连接或结果校验失败。请检查网络、服务名称、余额和授权，仍可使用本地分析。"
                )
        if op == "diagnose":
            research_state = dt.test_service("research")
        with state() as d:
            if op == "diagnose":
                c = dt.cfg
                chats = list(d["chats"].values())
                return dict(
                    版本=dt.local.VERSION,
                    渠道=dt.active(),
                    工作台="正常",
                    数据库="正常",
                    模型=c.get("MODEL") or "尚未配置真实模型",
                    模型推理=dt.checks.get("probe", "未验证"),
                    今日用量=sum(
                        (r.get("usage") or {}).get("total_tokens", 0) or 0
                        for r in d["costs"]
                        if r["time"] > time.time() - 86400
                    ),
                    企业搜索="待测试" if c.get("TAVILY_API_KEY") else "未配置",
                    深度背调=research_state,
                    平台授权=dt.checks.get("official", "未验证"),
                    插件=dt.test_service("plugin"),
                    回调=dt.checks.get("callback", "未验证"),
                    自动发送="已授权" if c.get("auto") else "已关闭",
                    资料条目=len(biz.current(d)),
                    有效公开资料=sum(biz.valid(x) for x in biz.current(d).values()),
                    剩余预算=round(
                        d["settings"]["budget"]
                        - sum(
                            x["usd"]
                            for x in d["costs"]
                            if x["time"] > time.time() - 86400
                        ),
                        4,
                    ),
                    最近收信=c.get("last_event"),
                    最近受理=max(
                        (
                            m["time"]
                            for a in chats
                            if a["source"] in ("whatsapp", "facebook")
                            for m in a["messages"]
                            if m.get("out")
                            and m.get("status")
                            in ("accepted", "delivered", "read", "sent")
                        ),
                        default=None,
                    ),
                )
            if op == "leaveDemo" and dt.active() == "demo":
                dt.local.backup()
                d.setdefault("training_archive", []).append(
                    {
                        k: d.get(k)
                        for k in ("chats", "events", "reports", "feedback", "questions")
                    }
                )
                d.update(
                    chats={},
                    events=[],
                    reports=[],
                    feedback=[],
                    questions=[],
                    demo_seeded=False,
                    guided=False,
                    default_mode="Copilot",
                    licenses={},
                )
                dt.cfg.update(channel="", verified=False, send=False, auto=False)
                for k in dt.secret_names:
                    dt.cfg.pop(k, None)
                    dt.cfg.pop("stored_" + k, None)
                    os.environ.pop(k, None)
                dt.checks.clear()
                os.environ["SALES_CHANNEL"] = ""
                dt.save()
                dt.local.plugin()
                return {"ok": True}
            if op == "preferences":
                if (
                    b["mode"] not in ("Manual", "Copilot", "Auto")
                    or b["mode"] == "Auto"
                    and not dt.cfg.get("auto")
                ):
                    biz.fail("自动发送需要负责人先授权")
                d["default_mode"] = b["mode"]
                d["guided"] = True
                dt.local.plugin()
                for chat in d["chats"].values():
                    if b["mode"] == "Copilot" and not chat["human"]:
                        chat.update(mode="Copilot", pending=None)
                        if not chat["draft"] and chat["unread"]:
                            a = biz.assist(
                                d,
                                analyze(chat["profile"]["evidence"]),
                                chat["profile"]["evidence"][-1],
                            )
                            chat.update(draft=a["draft"], zh=a["zh"])
                if b["mode"] == "Manual":
                    for c in d["chats"].values():
                        c.update(mode="Manual", pending=None, draft="", zh="")
                return {"ok": True}
            if op == "pause":
                dt.cfg.update(auto=False)
                dt.save()
                d.update(default_mode="Copilot", licenses={})
                for c in d["chats"].values():
                    if c["mode"] == "Auto":
                        c.update(mode="Copilot", pending=None)
                d["settings"]["auto"] = False
                return {"ok": True}
            if op == "parse":
                return biz.parse(str(b["text"])[:20000])
            if op == "canned":
                return {"items": biz.canned(b["rows"])}
            return biz.command(d, op, b)
    except HTTPException:
        raise
    except Exception:
        biz.fail("操作未完成。请检查内容并刷新后重试，已保存的资料仍可查看。")
