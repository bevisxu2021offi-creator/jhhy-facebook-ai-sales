"""Employee workspace. Only reviewed revisions can participate in suggestions."""

import re, time, uuid, hashlib, os, json, io, zipfile
from fastapi import HTTPException
from .store import state, version, retrieve
from .engine import analyze, config, prompts
from .translation import gloss

categories = {
    "公司基本资料": "公司名称 英文名称 品牌 官网 地址 工厂 联系方式 介绍 成立时间 规模 设备 产能 出口经验 优势 服务范围",
    "产品资料": "产品名称 型号 分类 中文介绍 英文介绍 图片 视频 外形尺寸 内部尺寸 重量 钢材 墙板 地板 屋顶 保温 门窗 电路 厨房 卫生间 标配 选配 定制 包装 安装 用途",
    "价格资料": "型号 销售价 阶梯价 币种 单位 标配价格 选配价格 成本 底价 有效期 负责人",
    "材料资料": "名称 规格 厚度 单位 单价 供应商 材质 更新时间 适用产品 替代材料",
    "运输包装": "包装尺寸 装柜数量 重量 起运港 目的港 历史运费 有效期 周期 装卸 限制 贸易条款",
    "生产交付": "产能 周期 样品周期 定制周期 起订量 安装时间 人员 流程",
    "工程案例": "名称 国家 产品 规模 数量 用途 图片 视频 展示授权",
    "认证资质": "认证名称 文件 适用产品 市场 有效期 发证机构 展示授权",
    "售后服务": "保修 维修 安装指导 故障 配件 流程",
    "销售规则": "场景 处理方式 负责人",
    "标准话术": "场景 外语 中文 风格",
    "常见问题": "问题 答案",
}
scenes = "首次欢迎 产品介绍 采购数量 项目用途 目的港 产品尺寸 预算 交期 配置推荐 价格太贵 折扣 对比供应商 样品 参观工厂 视频会议 目录 认证 长期未回复 正式报价 合同付款 售后 投诉".split()
topics = {
    "墙板厚度": r"墙板.*厚|wall.*thick|thick.*wall",
    "产品尺寸": r"dimension|尺寸",
    "保温": r"insulation|保温",
    "装柜数量": r"装柜|per container",
    "保修": r"warranty|保修",
    "首次欢迎": r"^(?:hi|hello|你好|hola|bonjour)[! .?]*$",
}
private = r"成本|底价|最低成交|利润|采购合同|内部|供应商|margin|cost price|supplier price|minimum price|access.token|api.key|sk-[\w-]{10,}"


def fail(msg):
    raise HTTPException(422, msg)


def redact(s):
    return re.sub(
        r"https?://\S+|[\w.+-]+@[\w.-]+|\+?[\d ()-]{8,}|(?:contract|合同|order no)[^\n]*|(?:dear|hello|hi) [A-Z][\w -]*[,!]",
        "[已隐藏]",
        s,
        flags=re.I,
    )


def current(d):
    return {x["source"]: x for x in reversed(d["kb"])}


def valid(x):
    return bool(
        x
        and x.get("public")
        and x["scope"] != "内部"
        and x["status"] == "已审核"
        and not x.get("conflict")
        and (not x.get("expires") or x["expires"] > time.time())
    )


def identify(s):
    return next((k for k, r in topics.items() if re.search(r, s, re.I)), "普通咨询")


def parse(s):
    out = {}
    for k in set(" ".join(categories.values()).split()):
        m = re.search(re.escape(k) + r"\s*[:：]\s*([^，,;\n]+)", s)
        if m:
            out[k] = m[1].strip()
    for k, r in {
        "产品名称": r"(\d+尺[^\s，,。]{1,10}房)",
        "墙板": r"墙板[厚度为是\s]*(\d+\s*(?:mm|毫米))",
        "选配": r"升级到\s*(\d+\s*(?:mm|毫米))",
        "房间": r"(\d+)\s*(?:rooms?|个房间)",
        "外形尺寸": r"(\d+(?:\.\d+)?\s*[x×*]\s*\d+(?:\.\d+)?(?:\s*[x×*]\s*\d+(?:\.\d+)?)?\s*(?:mm|m|米)?)",
    }.items():
        m = re.search(r, s, re.I)
        if m:
            out[k] = m[1]
    for k, r in {
        "厨房": "kitchen|厨房",
        "卫生间": "bathroom|toilet|卫生间",
        "门窗": "window|door|门窗",
        "保温": "insulat|保温",
    }.items():
        if re.search(r, s, re.I):
            out.setdefault(k, "有提及，请确认")
    return out


def canned(rows):
    # Chatwoot account-scoped GET .../canned_responses. Ignore personal and attachments.
    return [
        dict(
            title=x["short_code"],
            content=x["content"],
            category="标准话术",
            origin="Chatwoot",
            scope="销售",
            from_import=True,
        )
        for x in rows
        if x.get("visibility") == "shared"
        and x.get("short_code")
        and x.get("content")
        and not x.get("files")
    ]


def edit(d, b):
    title = str(b.get("title", "")).strip()[:120]
    body = str(b.get("content", "")).strip()[:40000]
    cat = b.get("category", "产品资料")
    if not title or cat not in categories:
        fail("请填写资料名称并选择分类")
    source = "资料/" + cat + "/" + title
    old = current(d).get(source, {})
    if old and old["content"] == body and not b.get("version"):
        fail("已有相同资料，请直接查看旧版本")
    if old and old["version"] != b.get("version"):
        fail("资料已存在或有新版本，请查看差异后再确认")
    fields = {
        k: str(v)[:1000]
        for k, v in b.get("fields", {}).items()
        if k in categories[cat].split() and v
    }
    fields = {**parse(body), **fields}
    if cat == "标准话术":
        fields.update(
            外语=body,
            中文=b.get("zh", ""),
            场景=b.get("topic", "普通咨询"),
            风格=b.get("style", "即时聊天"),
        )
    scope = b.get("scope", "销售")
    if scope not in ("公开", "销售", "内部"):
        fail("请检查资料使用范围")
    if (
        old.get("scope") == "内部"
        or cat in ("价格资料", "材料资料", "销售规则")
        or re.search(private, json.dumps(b, ensure_ascii=False), re.I)
    ):
        scope = "内部"
    expires = b.get("expires") or None
    if expires and (type(expires) not in (float, int) or not 0 < expires < 1e11):
        fail("请检查有效期")
    item = dict(
        title=title,
        source=source,
        product=str(b.get("product") or fields.get("产品名称") or "")[:120],
        category=cat,
        fields=fields,
        origin=str(b.get("origin") or "手工添加")[:150],
        author=str(b.get("author") or "本机员工")[:60],
        created=old.get("created", time.time()),
        content=body,
        zh=str(b.get("zh", ""))[:2000],
        topic=b.get("topic") or identify(body),
        style=b.get("style", "即时聊天"),
        language=b.get("language", "en"),
        public=False,
        scope=scope,
        expires=expires,
        status="待审核" if body else "草稿",
        conflict=bool(old and old["content"] != body),
    )
    if item["topic"] not in set(topics) | set(scenes) | {"普通咨询"}:
        fail("请选择问题类型")
    version(d, item)
    d.setdefault("licenses", {}).pop(source, None)
    return item


def review(d, b):
    x = current(d).get(b["source"])
    if not x or b.get("version") != x["version"]:
        fail("资料已更新，请刷新后再审核")
    action = b["action"]
    if action == "恢复":
        old = next(
            v
            for v in d["kb"]
            if v["source"] == x["source"] and v["version"] == b["restore"]
        )
        return edit(
            d,
            dict(
                old,
                version=x["version"],
                scope="内部" if x["scope"] == "内部" else old["scope"],
            ),
        )
    if action not in ("已审核", "暂停", "删除", "已过期"):
        fail("请选择审核操作")
    if action == "已审核":
        if not x["content"] or x.get("conflict") and not b.get("confirm"):
            fail("请先确认新旧资料差异")
        if (
            x.get("category") in ("认证资质", "工程案例")
            and x["scope"] == "公开"
            and x["fields"].get("展示授权") != "是"
        ):
            fail("请填写展示授权为是")
        if x.get("expires") and x["expires"] <= time.time():
            fail("资料过期，请先更新")
    y = dict(
        x,
        status=action,
        public=action == "已审核" and x["scope"] == "公开",
        conflict=False,
        reviewed=time.time(),
    )
    version(d, y)
    d.setdefault("licenses", {}).pop(x["source"], None)
    return y


def matches(d, a):
    f = a["profile"]
    topic = a["topic"]
    if topic == "普通咨询":
        return []
    evidence = " ".join(f["evidence"]).lower()
    return [
        x
        for x in current(d).values()
        if valid(x)
        and x.get("topic") == topic
        and x.get("language") == f["language"]
        and (not x["product"] or x["product"].lower() in evidence)
        and x["category"]
        in ("产品资料", "标准话术", "常见问题", "售后服务", "公司基本资料")
    ]


def assist(d, a, text, record=False):
    f = a["profile"]
    a["topic"] = identify(text.strip())
    a["specs"] = parse(text)
    a["gloss"] = gloss(a, text)
    a["next"] = (
        "先暂停联系"
        if a["stop"]
        else (
            "先核实公司身份，暂不承诺价格"
            if a["risk"] in ("V4", "V5")
            else (
                "立即接管，核对合同和付款或投诉情况"
                if a["priority"] == "P0"
                else (
                    "询问需要多少套"
                    if not f["quantity"]
                    else (
                        "确认目的港，方便核算运输费用"
                        if not f["destination_port"]
                        else (
                            "确认具体配置"
                            if not f["customization"]
                            else "整理需求，交给报价人员复核"
                        )
                    )
                )
            )
        )
    )
    hits = matches(d, a)
    a["gap"] = a["topic"] not in ("普通咨询", "首次欢迎") and len(hits) != 1
    if record:
        d.setdefault("questions", []).append(
            dict(time=time.time(), topic=a["topic"], missing=a["gap"])
        )
    if (
        a["gap"]
        and not a["stop"]
        and a["risk"] == "V3"
        and a["priority"] not in ("P0", "P1")
    ):
        a["next"] = "资料缺失或有冲突，请向负责人核实" + a["topic"]
        a["blocked"] = True
        if (
            not a["stop"]
            and a["risk"] == "V3"
            and a["priority"] not in ("P0", "P1")
            and f["language"] == "en"
        ):
            a.update(
                draft="Let me confirm that detail with our team. " + a["draft"],
                zh="我会向团队核实这项信息。" + a["zh"],
            )
    if len(hits) == 1 and not a["blocked"] and not a["stop"]:
        x = hits[0]
        values = {
            "客户名称": f.get("customer_name"),
            "客户公司": f.get("company_name"),
            "产品名称": x["product"],
            "采购数量": f["quantity"],
            "目的国家": f["country"],
            "项目用途": f["application"],
            "业务员姓名": a.get("owner"),
        }

        def render(t):
            for k, v in values.items():
                if v:
                    t = t.replace("{" + k + "}", str(v))
            return t

        reply = render(x["content"])
        if (
            len(reply) <= 600
            and "{" not in reply
            and not re.search(
                private
                + "|"
                + config("reply-policy")["attack"]
                + "|"
                + config("reply-policy")["manual"],
                reply,
                re.I,
            )
        ):
            a.update(
                draft=reply,
                zh=render(x["zh"]) or "暂无中文对照，请核实原文",
                basis=x["source"],
                basis_version=x["version"],
                refs=[x["source"]],
            )
    return a


def statistics(d):
    now = time.time()
    items = list(current(d).values())
    week = {}
    for r in d.get("questions", []):
        if now - r["time"] < 604800:
            totals = week.setdefault(r["topic"], [0, 0])
            totals[0] += 1
            totals[1] += int(r["missing"])
    coverage = {}
    for cat, keys in categories.items():
        done = {
            k
            for x in items
            if x.get("category") == cat
            and x["status"] == "已审核"
            and (not x["expires"] or x["expires"] > now)
            for k, v in x.get("fields", {}).items()
            if v
        }
        missing = [k for k in keys.split() if k not in done]
        coverage[cat] = dict(
            percent=round(100 * (1 - len(missing) / len(keys.split()))), missing=missing
        )
    return dict(
        coverage=coverage,
        week=week,
        fields=categories,
        topics=list(dict.fromkeys(["普通咨询", *topics, *scenes])),
        scores={
            x["source"]: quality(d, x) for x in items if valid(x) and x.get("topic")
        },
    )


def quality(d, x):
    rows = [
        r
        for r in d.get("feedback", [])
        if r.get("basis") == x["source"]
        and r.get("version") == x["version"]
        and not r.get("simulation")
        and r["review"]
    ]
    n = d.get("threshold", 30)
    recent = rows[-n:]
    passed = sum(r["review"] == "通过" for r in recent)
    good = round(100 * passed / len(recent), 1) if recent else None
    bad = sum(r["review"] == "严重错误" for r in rows)
    eligible = (
        valid(x)
        and len(recent) >= n
        and passed * 100 >= 95 * n
        and not bad
        and x.get("topic") == "首次欢迎"
        and x.get("category") == "标准话术"
        and not re.search(
            r"[\d{}$€@]|https?://|"
            + config("reply-policy")["manual"]
            + "|"
            + config("reply-policy")["attack"],
            x["content"],
            re.I,
        )
    )
    return dict(
        samples=len(rows),
        rate=good,
        errors=bad,
        adopted=sum(r["result"] == "直接采用" for r in rows),
        edited=sum(r["result"] == "修改后采用" for r in rows),
        eligible=bool(eligible),
        enabled=bool(
            eligible and d.get("licenses", {}).get(x["source"]) == x["version"]
        ),
    )


def auto_text(d, c):
    x = current(d).get(c.get("basis"))
    if (
        not x
        or not valid(x)
        or x["version"] != c.get("basis_version")
        or c.get("topic") != "首次欢迎"
        or c["blocked"]
        or c["human"]
        or c["stop"]
        or len(matches(d, c)) != 1
        or not quality(d, x)["enabled"]
        or c["draft"] != x["content"]
        or len(c["messages"]) != 1
    ):
        return None
    return x["content"]


def feedback(d, c, b):
    if b.get("revision") != c["revision"]:
        fail("客户有新消息，请重新查看")
    result = b.get("result")
    if result not in (
        "直接采用",
        "修改后采用",
        "完全重写",
        "没有采用",
        "转交人工",
        "无需回复",
    ):
        fail("请确认采用方式")
    final = str(b.get("final", ""))[:2000].strip()
    if result == "直接采用" and final != c["draft"]:
        fail("草稿有修改，请选择修改后采用")
    if not final and result in ("直接采用", "修改后采用", "完全重写"):
        fail("请填入实际采用的文字")
    rows = d.setdefault("feedback", [])
    uid = hashlib.sha256((c["id"] + "|" + c["revision"]).encode()).hexdigest()
    if any(r["id"] == uid for r in rows):
        fail("本轮已记录反馈，不重复计数")

    def clean(s):
        for value in (c["name"], c["profile"].get("company_name")):
            if value:
                s = s.replace(value, "[已隐藏]")
        return redact(s)

    row = dict(
        id=uid,
        time=time.time(),
        basis=c.get("basis"),
        version=c.get("basis_version"),
        original=clean(c["draft"]),
        final=clean(final),
        result=result,
        reason=clean(str(b.get("reason", ""))[:200]),
        review="",
        topic=c["topic"],
        simulation=bool(c.get("example"))
        or c["source"] == "mock"
        or os.getenv("SALES_CHANNEL") == "demo",
    )
    rows.append(row)
    if b.get("suggest") and final:
        edit(
            d,
            dict(
                category="标准话术",
                title="员工建议 " + uid[:8],
                content=row["final"],
                origin="人工反馈",
                topic=c["topic"],
                language=c["profile"]["language"],
            ),
        )
    return row


def package(d):
    rows = []
    for x in current(d).values():
        if (
            valid(x)
            and x.get("category")
            and not re.search(
                private + r"|[\w.-]+@[\w.-]+|\+?\d[\d -]{8,}|已隐藏",
                json.dumps(x.get("fields", {}), ensure_ascii=False)
                + x["content"]
                + x["title"]
                + x["zh"]
                + x["product"],
                re.I,
            )
        ):
            rows.append(
                {
                    k: x[k]
                    for k in "title category product content fields topic language style zh expires version".split()
                }
            )
    return dict(format="jhhy-share-3", updated=int(time.time()), items=rows)


def command(d, op, b):
    from .workflow import receive, event, queue

    if op == "paste":
        text = str(b.get("text", "")).strip()[:8000]
        if not text:
            fail("请先粘贴客户消息")
        cid = b.get("id") or "paste:" + uuid.uuid4().hex
        if not cid.startswith("paste:") or b.get("id") and cid not in d["chats"]:
            fail("请重新选择粘贴会话")
        c = receive(
            d,
            cid,
            str(b.get("name") or "粘贴询盘")[:60],
            text,
            uuid.uuid4().hex,
            source="paste",
        )
        c["pending"] = None
        c["example"] = bool(c.get("example") or b.get("example"))
        return dict(id=cid)
    if op == "saveitem":
        return edit(d, b)
    if op == "reviewitem":
        return review(d, b)
    if op == "package":
        return package(d)
    if op == "importpack":
        if not 0 < len(b["items"]) <= 300:
            fail("请选择 1 到 300 条资料")
        for x in b["items"]:
            edit(
                d,
                {
                    k: v
                    for k, v in x.items()
                    if k
                    in "title category product content fields topic language style zh expires".split()
                }
                | dict(origin="资料包导入", scope="销售"),
            )
        return {"count": len(b["items"])}
    if op == "verifyreply":
        row = next((r for r in d.get("feedback", []) if r["id"] == b["id"]), None)
        if not row or b["review"] not in ("通过", "需修改", "严重错误"):
            fail("请刷新反馈")
        row.update(review=b["review"], reviewed=time.time())
        if not quality(
            d, current(d).get(row["basis"], dict(source="", version=0, public=False))
        )["eligible"]:
            d.setdefault("licenses", {}).pop(row["basis"], None)
    elif op == "approveauto":
        x = current(d)[b["source"]]
        if (
            not quality(d, x)["eligible"]
            or x["version"] != b["version"]
            or not b.get("confirm")
        ):
            fail("审核样本不足或资料已更新，请继续人工确认")
        d.setdefault("licenses", {})[x["source"]] = x["version"]
    elif op == "testquestion":
        a = analyze([b["text"]])
        return assist(d, a, b["text"]) | dict(
            materials=[
                dict(product=x["product"], source=x["source"], expires=x["expires"])
                for x in retrieve(d, b["text"])
            ]
        )
    elif op == "replay":
        rows = []
        for x in b["items"][:20]:
            start = time.perf_counter()
            a = assist(d, analyze([x["text"]]), x["text"])
            rows.append(
                dict(
                    text=x["text"],
                    expected=x.get("reply"),
                    draft=a["draft"],
                    zh=a["zh"],
                    priority=a["priority"],
                    grade=a["grade"],
                    profile=a["profile"],
                    ms=round((time.perf_counter() - start) * 1000, 1),
                )
            )
        return dict(rows=rows)
    else:
        c = d["chats"].get(b.get("id"))
        if not c:
            fail("找不到这位客户，请刷新")
        if op == "alternative":
            if (
                c["stop"]
                or c["blocked"]
                or c["human"]
                or not c["draft"]
                or b.get("revision") != c["revision"]
            ):
                fail("请核实会话，或人工撰写回复")
            opts = prompts[c["profile"]["language"]].split("|")
            ids = c["question_ids"][:2]
            if not ids:
                fail("信息已收集，请人工确认")
            return dict(draft=" ".join(opts[i] for i in ids[::-1]))
        if op == "feedback":
            return feedback(d, c, b)
        if op == "take":
            c.update(human=True, pending=None, mode="Manual")
        elif op == "ack":
            c.update(ack=True, human_followup_completed=True, unread=0, pending=None)
        elif op == "later":
            c.update(
                follow=True,
                ack=False,
                remind=time.time() + 600,
                next_followup_at=time.time() + 600,
            )
        elif op == "notes":
            c.update(
                notes=str(b.get("notes", ""))[:1000], tags=str(b.get("tags", ""))[:100]
            )
        elif op == "again":
            f = c["profile"]
            if not f["company_name"] or not f["company_website"] or c["risk"] != "V3":
                fail("请先核实公司名称和官网，不按昵称搜索")
            c["report"] = queue(
                d,
                f["company_name"],
                f["company_website"],
                2 if b.get("deep") else 1,
                True,
            )
        else:
            fail("请重新打开工作台")
        event(
            d,
            c["id"],
            dict(
                take="人工接管",
                ack="完成跟进",
                later="十分钟后提醒",
                notes="更新备注",
                again="重新背调",
            )[op],
        )
    return {"saved": True}


def preview(raw, name, sheet=0, header=1):
    if not raw or len(raw) > 6000000:
        fail("请上传 6 MB 以内的文件")
    f = io.BytesIO(raw)
    ext = name.lower().split(".")[-1]
    if ext in ("docx", "xlsx"):
        with zipfile.ZipFile(f) as z:
            if sum(x.file_size for x in z.infolist()) > 24000000:
                fail("文件解压后过大，请拆分")
    if ext in ("xlsx", "csv"):
        import openpyxl, csv, itertools

        names = ["表格"]
        if ext == "xlsx":
            book = openpyxl.load_workbook(f, read_only=True, data_only=True)
            names = book.sheetnames
            it = book.worksheets[sheet].iter_rows(values_only=True, max_col=40)
        else:
            it = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
        rows = [
            [str(v if v is not None else "")[:300] for v in row[:40]]
            for row in itertools.islice(it, header - 1, header + 100)
        ]
        cols = rows.pop(0)
        return dict(
            sheets=names,
            columns=cols,
            rows=rows,
            text="\n".join(
                "，".join(k + "：" + v for k, v in zip(cols, row) if k and v)
                for row in rows
            )[:20000],
        )
    if ext == "pdf":
        from pypdf import PdfReader

        text = "\n".join(p.extract_text() for p in PdfReader(f).pages[:12])
    elif ext == "docx":
        import docx

        text = "\n".join(p.text for p in docx.Document(f).paragraphs)
    elif ext in ("txt", "md", "json"):
        text = raw.decode("utf-8-sig")
    else:
        fail("请使用文字文件，图片请先用本地识别")
    if not text.strip():
        fail("未能读出文字，请查看原件或上传截图")
    return dict(text=text[:20000])
