import time, uuid, re, os, httpx
from .store import state, retrieve
from .engine import analyze, config
from .adapters import research


def event(d, id, msg):
    d["events"].insert(0, dict(id=id, msg=msg, time=time.time()))


def quick(profile):
    site = (
        (profile.get("company_website") or "")
        .split("://")[-1]
        .removeprefix("www.")
        .lower()
    )
    email = (profile.get("business_email") or "").split("@")[-1].lower()
    same = site and email and (email == site or email.endswith("." + site))
    return dict(
        来源="客户自述，未经独立核实",
        主体=profile.get("company_name"),
        官网=site,
        国家=profile.get("country"),
        客户类型=profile.get("customer_type"),
        用途=profile.get("application"),
        产品=profile.get("product_interest"),
        邮箱域名="与官网一致" if same else "待确认",
        建议="确认项目规模与收货港口，核对企业登记名称",
    )


def queue(d, company, url=None, level=1, force=False):
    now = time.time()
    for x in d["reports"]:
        if (
            (x["company"].lower(), x["url"]) == (company.lower(), url)
            and x["level"] >= level
            and (
                x["status"] == "排队中"
                or x["status"] == "调查中"
                or not force
                and x["status"]
                not in ("额度不足", "预算不足", "背调服务尚未配置", "暂未完成")
                and x["time"] > now - d["settings"]["cache"] * 86400
            )
        ):
            return x["id"]
    cap = sum(x["time"] > now - 86400 for x in d["reports"]) >= d["settings"]["limit"]
    x = dict(
        id=uuid.uuid4().hex,
        company=company,
        url=url,
        level=level,
        status="额度不足" if cap else "排队中",
        time=now,
        confidence="未核实",
        sources=[url] if url else [],
        summary="未核实登记、规模、项目、采购及财务。建议确认公司主体和项目地点。",
    )
    d["reports"].insert(0, x)
    return x["id"]


def work():
    with state() as d:
        x = next((a for a in d["reports"] if a["status"] == "排队中"), None)
        if not x:
            return
        x["status"] = "调查中"
        budget = d["settings"]["budget"]
        cost = float(os.getenv("RESEARCH_CAP", "0"))
        direct = bool(os.getenv("JHHY_HOME") and os.getenv("TEST_MODE") != "1")
        demo = not direct or os.environ.get("SALES_CHANNEL") == "demo"
        fast = not demo and x["level"] == 1 and os.getenv("TAVILY_API_KEY")
        live = not demo and os.getenv("RESEARCH_URL") and x["level"] == 2
        if not direct:
            live = os.getenv("RESEARCH_URL") and x["level"] == 2
        if not demo and not (live or fast):
            x.update(
                status="背调服务尚未配置",
                sources=[],
                summary="仅有客户自述，未进行网络调查",
            )
            return
        if live or fast:
            if (
                cost <= 0
                or cost
                + sum(a["usd"] for a in d["costs"] if a["time"] > time.time() - 86400)
                > budget
            ):
                x["status"] = "预算不足"
                return
            d["costs"].append(
                dict(time=time.time(), usd=cost, kind="背调预留", id=x["id"])
            )
    try:
        if fast:
            if not re.fullmatch(r"[\w .&-]{2,100}", x["company"]):
                raise ValueError()
            result = (
                httpx.post(
                    "https://api.tavily.com/search",
                    headers={"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]},
                    json={
                        "query": x["company"]
                        + " company construction projects industry official profile",
                        "max_results": 5,
                        "search_depth": "basic",
                    },
                    timeout=12,
                )
                .raise_for_status()
                .json()
            )
            rows = [
                a for a in result["results"] if a.get("url", "").startswith("https://")
            ]
            x.update(
                status="公开信息待核实" if rows else "无法确认",
                summary="公开搜索摘要，身份及注册未确认。请核对项目所在地和公司主体。\n"
                + "\n".join(a["content"][:500] for a in rows),
                sources=[a["url"] for a in rows],
            )
        elif live:
            with httpx.Client(
                base_url=os.environ["RESEARCH_URL"],
                timeout=15,
                headers=(
                    {"Authorization": "Bearer " + os.environ["RESEARCH_TOKEN"]}
                    if os.getenv("RESEARCH_TOKEN")
                    else {}
                ),
            ) as client:

                def progress(status):
                    value = {
                        "pending": "等待执行",
                        "processing": "正在调查",
                        "completed": "已生成报告",
                        "failed": "调查失败",
                    }.get(status, "等待报告")
                    if x.get("progress") == value:
                        return
                    x["progress"] = value
                    with state() as live_data:
                        for report in live_data["reports"]:
                            if report["id"] == x["id"]:
                                report["progress"] = value

                summary = str(research(x["company"], x["url"], client, progress))[
                    :30000
                ]
            x.update(
                status="报告待核实",
                summary=summary,
                sources=re.findall(r"https?://[^\s)]+", summary)[:20],
            )
        else:
            x.update(
                status="模拟完成",
                summary="模拟 · "
                + x["company"]
                + " ｜ "
                + ("已提供网址，主体待确认。" if x["url"] else "请索取企业官网。")
                + x["summary"],
            )
    except Exception:
        x["status"] = "暂未完成"
    with state() as d:
        for a in d["reports"]:
            if a["id"] == x["id"]:
                a.update(x)
                a.update(
                    unverified=["注册", "规模", "信用", "采购记录"],
                    advice="核实企业主体和项目地址后再报价",
                    checked=time.time(),
                )
                for chat in d["chats"].values():
                    if chat.get("report") == a["id"]:
                        chat["research_status"] = a["status"]
                        chat["research_time"] = a["checked"]


def receive(d, id, name, text, mid, ts=None, source="mock"):
    now = time.time()
    ts = now if ts is None else ts
    c = d["chats"].setdefault(
        id,
        dict(
            id=id,
            name=name,
            source=source,
            created=now,
            messages=[],
            history=[],
            mode=d.get("default_mode", "Copilot"),
            human=False,
            owner="",
            unread=0,
        ),
    )
    if any(m["mid"] == mid for m in c["messages"]):
        return c
    c["messages"].append(dict(mid=mid, text=text, time=ts, out=False))
    c["messages"].sort(key=lambda m: m["time"])
    inputs = [m for m in c["messages"] if not m["out"]]
    if inputs[-1]["mid"] != mid:
        return c
    a = analyze([m["text"] for m in inputs])
    if c.get("stage") == "L7":
        a.update(stage="L7", blocked=True)
    c.update(
        a,
        last=ts,
        revision=mid,
        unread=c["unread"] + 1,
        due=ts + a["minutes"] * 60,
        pending=now + config("reply-policy")["debounce"],
        escalated=False,
    )
    c["history"].append(
        {
            k: a[k]
            for k in "grade score coverage detail priority stage risk reason".split()
        }
        | dict(time=now, mid=mid)
    )
    f = c["profile"]
    f["customer_name"] = name
    c["quick"] = quick(f)
    c.update(ack=False)
    if c["priority"] in ("P0", "P1"):
        c.update(ack=False, follow=True, remind=now)
    if c["priority"] in ["P0", "P1"] or c["risk"] != "V3":
        event(d, id, c["priority"] + " " + c["risk"] + " 请人工处理")
    if (
        source != "paste"
        and f["company_name"]
        and f["company_website"]
        and c["risk"] == "V3"
    ):
        c["report"] = queue(
            d,
            f["company_name"],
            f["company_website"],
            2 if c["grade"] in ("A", "S") and os.getenv("JHHY_DEEP") == "1" else 1,
        )
    else:
        c.pop("report", None)
    refs = retrieve(d, " ".join(f["product_interest"]) or text)
    c["refs"] = [x["source"] for x in refs]
    from .translation import gloss

    inputs[-1]["gloss"] = gloss(analyze([text]), text)
    if f["language"] == "en" and not c["blocked"] and f["product_interest"]:
        for ref in refs:
            # Only approved, short English sales copy may enter a reviewed draft.
            if (
                ref["scope"] == "销售"
                and f["product_interest"][0].lower() in ref["product"].lower()
                and re.fullmatch("[a-zA-Z ,.!?-]{10,180}", ref["content"])
                and not re.search(
                    config("reply-policy")["manual"]
                    + "|"
                    + config("reply-policy")["attack"],
                    ref["content"],
                    re.I,
                )
            ):
                c["draft"] = ref["content"] + " " + c["draft"]
                c["blocked"] = True
                break
    from .business import assist

    c.pop("basis", None)
    c.pop("basis_version", None)
    assist(d, c, text, record=True)
    c.update(
        human_followup_required=bool(c.get("follow")),
        human_followup_completed=bool(c.get("ack")),
        followup_deadline=c["due"],
        next_followup_at=c.get("remind"),
        last_human_reply_at=c.get("last_human_reply_at"),
    )
    if c["mode"] == "Manual" or c["human"] or a["stop"]:
        c["pending"] = None
    if c["mode"] == "Manual":
        c.update(draft="", zh="")
    return c


def expired(c):
    return (
        time.time() - c["last"] >= config("reply-policy")["window"]
        or c["last"] > time.time() + 60
    )


def outgoing(d, c, text, auto=False):
    if (
        expired(c)
        or c["stop"]
        or not c["unread"]
        or c["source"] != "mock"
        or not text.strip()
    ):
        raise ValueError("窗口已过期、渠道只读、客户拒联或已处理")
    now = time.time()
    c["messages"].append(
        dict(
            mid=uuid.uuid4().hex,
            text=text,
            time=now,
            out=True,
            auto=auto,
            seconds=now - c["last"],
        )
    )
    if not auto:
        c["last_human_reply_at"] = now
    c.update(human=not auto, pending=None, unread=0, draft="", zh="")
    event(d, c["id"], "模拟自动回复" if auto else "人工接管 · 模拟回复")


def tick(d):
    now = time.time()
    if not os.getenv("JHHY_HOME") or d["settings"].get("retention_confirmed"):
        d["reports"] = [
            a
            for a in d["reports"]
            if a["time"] > now - 86400 * d["settings"]["retention"]
        ]
    for c in list(d["chats"].values()):
        if (
            not os.getenv("JHHY_HOME") or d["settings"].get("retention_confirmed")
        ) and now - c["last"] > 86400 * d["settings"]["retention"]:
            purge(d, c["id"])
            continue
        if c["unread"] and now > c["due"] and not c["escalated"]:
            event(d, c["id"], "已超时，请升级跟进")
            c["escalated"] = True
        if c["risk"] in ("V4", "V5") or c["priority"] in ("P0", "P1"):
            c["pending"] = None
        if c["source"] in ("whatsapp", "facebook"):
            continue
        if not c["pending"] or now < c["pending"]:
            continue
        c["pending"] = None
        if (
            c["mode"] == "Auto"
            and d["settings"]["auto"]
            and not c["blocked"]
            and not c["human"]
            and not expired(c)
            and c["source"] == "mock"
            and c["unread"]
            and c["refs"]
            and not any(m.get("auto") for m in c["messages"])
            and re.fullmatch(
                "(?:hello|hi|expandable|detachable|folding|flat pack|container house)[ !.?]*",
                c["messages"][-1]["text"],
                re.I,
            )
            and retrieve(d, c["messages"][-1]["text"])
        ):
            outgoing(d, c, c["draft"], True)


def purge(d, id):
    import hashlib

    c = d["chats"].pop(id)
    ids = {
        hashlib.sha256((id + "|" + m["mid"]).encode()).hexdigest()
        for m in c["messages"]
    }
    d["feedback"] = [r for r in d.get("feedback", []) if r["id"] not in ids]
    d["events"] = [a for a in d["events"] if a["id"] != id]
    linked = {x.get("report") for x in d["chats"].values()}
    d["reports"] = [
        a
        for a in d["reports"]
        if a["id"] in linked
        or (
            a["id"] != c.get("report")
            and a["company"] != c["profile"].get("company_name")
        )
    ]
