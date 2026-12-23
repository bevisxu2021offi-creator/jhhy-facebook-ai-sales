import json, os, time, httpx, re
from .store import state
from .adapters import completion
from .engine import config


def gloss(a, text):
    if a["profile"]["language"] == "zh":
        return text
    f = a["profile"]
    info = [
        {
            "Saudi Arabia": "沙特阿拉伯",
            "Chile": "智利",
            "Brazil": "巴西",
            "France": "法国",
            "Mexico": "墨西哥",
            "UAE": "阿联酋",
        }.get(f["country"], f["country"]),
        str(f["quantity"]) + " 套" if f["quantity"] else None,
        f["company_name"],
    ]
    for p, v in [
        ("how much|price|precio|prix", "询价"),
        ("need|necesito|preciso|أحتاج|je cherche", "有采购需求"),
        ("construction camp", "建筑营地"),
        ("construction project", "建筑项目"),
        ("worker accommodation|dormitory", "工人宿舍"),
        ("mining camp", "矿区营地"),
        ("quotation", "申请报价"),
        ("ready to pay", "准备付款"),
        ("distributor", "经销商"),
        ("every month", "每月采购"),
        ("site office", "工地办公室"),
        ("expandable", "扩展房"),
        ("detachable", "拆装房"),
        ("container house", "集装箱房"),
        ("hola|bonjour|مرحبا|olá|hello", "您好"),
    ]:
        if re.search(p, text, re.I):
            info.append(v)
    return " · ".join(filter(None, info)) or "暂无中文摘要"


def translate(id, mid):
    provider = os.getenv("PROVIDER", "mock")
    if provider not in config("models") or provider == "mock":
        raise ValueError("请配置模型")
    with state() as d:
        m = next(
            m for m in d["chats"][id]["messages"] if m["mid"] == mid and not m["out"]
        )
        text = m["text"][:2000]
        rate = float(os.getenv("MODEL_CAP", "0"))
        if (
            provider != "ollama"
            and rate <= 0
            or rate < 0
            or rate
            + sum(a["usd"] for a in d["costs"] if a["time"] > time.time() - 86400)
            > d["settings"]["budget"]
        ):
            raise ValueError("预算不足")
        log = dict(id=id, time=time.time(), kind=provider, usd=rate)
        d["costs"].append(log)
    with httpx.Client(timeout=int(os.getenv("timeout", 35))) as client:
        result = completion(provider, os.environ["MODEL"], text, client)
    with state() as d:
        for row in d["costs"]:
            if row["time"] == log["time"]:
                row["usage"] = result.get("usage")
        for m in d["chats"].get(id, {}).get("messages", []):
            if m["mid"] == mid:
                m["translation"] = result["choices"][0]["message"]["content"]
