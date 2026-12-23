import re, yaml, json
from pydantic import create_model
from langdetect import detect, DetectorFactory

DetectorFactory.seed = 0


def config(name):
    import os

    data = yaml.safe_load(open("config/" + name + ".yaml", encoding="utf8"))
    if name == "priority" and os.getenv("JHHY_MINUTES"):
        data["minutes"] = json.loads(os.environ["JHHY_MINUTES"])
    return data


fields = "customer_name company_name company_website business_email country city language customer_type product_interest quantity application dimensions customization delivery_country destination_port purchase_timeline budget currency decision_role project_status purchase_intent missing_information evidence".split()
Inquiry = create_model(
    "Inquiry",
    **{
        k: (
            (list[str] | None, [])
            if k
            in ["product_interest", "customization", "missing_information", "evidence"]
            else (int | None, None) if k == "quantity" else (str | None, None)
        )
        for k in fields
    }
)


def language(s):
    for code, pat in [
        ("zh", "[一-鿿]"),
        ("ar", "[؀-ۿ]"),
        ("ru", "[а-я]"),
        ("es", "hola|necesito|precio|quisiera"),
        ("fr", "bonjour|besoin|prix"),
        ("pt", "olá|preciso|preço"),
        ("en", "how much|we |need|pay|units|company|hello|hi\\b"),
    ]:
        if re.search(pat, s, re.I):
            return code
    try:
        return detect(s) if detect(s) in prompts else "en"
    except:
        return "en"


prompts = {
    "en": "Thanks for reaching out!|Which type of house do you need?|How many units?|What will they be used for?|Which destination country?|Which port?|Any layout or insulation preferences?|What is your company name?|Which market do you serve?|When do you need them?|Our team can review the details with you.",
    "zh": "您好，感谢咨询！|需要哪款房屋？|预计采购多少套？|主要用途是什么？|发往哪个国家？|目的港是哪里？|户型和保温有什么要求？|方便告知公司名称吗？|主要销售市场在哪里？|预计何时需要？|销售同事可以和您进一步确认细节。",
    "es": "¡Gracias por escribirnos!|¿Qué tipo de casa busca?|¿Cuántas unidades necesita?|¿Para qué uso?|¿A qué país?|¿Qué puerto?|¿Qué distribución prefiere?|¿Cómo se llama su empresa?|¿En qué mercado vende?|¿Para cuándo?|Nuestro equipo puede revisar los detalles con usted.",
    "fr": "Merci pour votre message !|Quel type de maison cherchez-vous ?|Combien d’unités ?|Pour quel usage ?|Quel pays de destination ?|Quel port ?|Quel aménagement souhaitez-vous ?|Quel est le nom de votre entreprise ?|Quel marché ciblez-vous ?|Pour quelle date ?|Notre équipe peut étudier les détails avec vous.",
    "ar": "شكراً لتواصلكم!|ما نوع المنزل المطلوب؟|كم وحدة تحتاجون؟|ما الاستخدام؟|ما بلد الوجهة؟|ما ميناء الوصول؟|ما التصميم المطلوب؟|ما اسم شركتكم؟|ما السوق المستهدف؟|متى تحتاجونها؟|يمكن لفريقنا مراجعة التفاصيل معكم.",
    "pt": "Obrigado pelo contato!|Que tipo de casa procura?|Quantas unidades precisa?|Para qual uso?|Qual o país de destino?|Qual porto?|Qual configuração deseja?|Qual o nome da empresa?|Qual o mercado alvo?|Para quando?|Nossa equipe pode revisar os detalhes com você.",
    "ru": "Спасибо за обращение!|Какой тип дома вам нужен?|Сколько единиц?|Для каких целей?|В какую страну?|Какой порт?|Какая планировка нужна?|Как называется ваша компания?|Какой рынок вас интересует?|К какому сроку?|Наша команда может обсудить детали с вами.",
}


def analyze(messages):
    s = "\n".join(messages)

    def matches(p):
        return re.findall(p, s, re.I)

    def get(p):
        a = matches(p)
        return a[-1].strip() if a else None

    c = config("scoring")
    u = config("priority")
    r = config("reply-policy")
    n = get(
        r"(?<![\d.])(\d{1,8}|one|一)\s*(?:container|houses?|units?|sets?|套|个|unidades|maisons|وحد|casas|модул|expandable|folding|flat pack)"
    )
    q = 1 if n in ("一", "one", "One") else int(n) if n and n.isdigit() else None
    if (
        not q
        and len(messages) > 1
        and re.fullmatch(r"[1-9]\d{0,4}", messages[-1].strip())
    ):
        q = int(messages[-1])
    corrected = get(
        r"(?:actually|make it|change (?:it|quantity) to|correction|改成|更改为|改为|改到|数量改为)[,:： ]*(\d{1,6})(?![\d-])"
    )
    for turn in reversed(messages):
        correction = re.search(
            r"(?:actually|make it|change (?:it|quantity) to|correction|改成|更改为|改为|数量改为)[,:： ]*(\d{1,6})(?![\d-])",
            turn,
            re.I,
        )
        if correction:
            q = int(correction.group(1))
            break
        if re.search(
            r"(?:\d+|one|一)\s*(?:container|houses?|units?|sets?|套|个|unidades|maisons|وحد|casas|модул|expandable|folding|flat pack)",
            turn,
            re.I,
        ):
            break
    companies = matches(
        r"(?:company(?: name)?(?: is|:)|公司(?:名称)?[：:]|we are )\s*([\w &-]{2,65}?(?: LLC| Ltd| Inc| Corp|有限公司|(?=[.,;\n]|$)))"
    )
    companies = [
        x.strip()
        for x in companies
        if not re.match("a |an |looking|interested", x, re.I)
    ]
    urls = matches(r"https?://[a-z0-9.-]+\.[a-z]{2,}")
    country = get(
        "Saudi Arabia|Chile|Brazil|France|Mexico|UAE|Kenya|Australia|Canada|Spain|沙特|智利|巴西|法国"
    )
    product = get(
        "z-type folding|expandable|detachable|flat pack|folding|折叠房|扩展房"
    ) or get("container house|集装箱房")
    app = get(
        "construction camp|construction project|school project|mining camp|site office|temporary office|worker accommodation|dormitory|建筑营地|宿舍|办公室"
    )
    role = next(
        (
            k
            for k in [
                "Distributor",
                "Contractor",
                "Developer",
                "Trading Company",
                "Procurement Agent",
                "Government Project",
                "Individual Buyer",
                "End User",
            ]
            if matches(k)
        ),
        None,
    )
    if matches("经销商"):
        role = "Distributor"
    repeat = get("every month|monthly|annually|每月|每年")
    f = Inquiry(
        city=get(r"(?:city: |城市[：:])([\w -]+)"),
        project_status=get(
            "under construction|planning stage|approved project|已立项|在建"
        ),
        company_name=companies[-1] if companies else None,
        company_website=urls[-1] if urls else None,
        business_email=get(r"[\w.+-]+@[\w.-]+\.\w+"),
        country=country,
        delivery_country=(
            country if matches("camp in|project in|ship to|delivery to|发往") else None
        ),
        language=language(
            next(
                (m for m in reversed(messages) if re.search("[a-zA-Z一-鿿؀-ۿа-я]", m)),
                messages[-1],
            )
        ),
        customer_type=role,
        product_interest=[product] if product else [],
        quantity=q,
        application=app,
        dimensions=get(r"\d+\s*(?:ft|feet|米)"),
        customization=matches("kitchen|bathroom|insulation|厨房|卫生间"),
        destination_port=get(r"(?:port of |port: |目的港[：:])([\w -]+)"),
        purchase_timeline=get(
            r"today|every month|monthly|next month|\d{4}-\d\d-\d\d|今天|每月"
        ),
        decision_role=get("decision maker|owner|决策人"),
        purchase_intent=get("need|purchase|ready to pay|quotation|采购|需要"),
        budget=get(r"(?:budget|预算)[:： ]+([\d,]+)"),
        currency=get("USD|EUR|CNY"),
        evidence=messages,
    ).model_dump()
    variants = list(
        dict.fromkeys(
            x.lower()
            for x in matches(
                "z-type folding|expandable|detachable|flat pack|folding|折叠房|扩展房"
            )
        )
    )
    if variants:
        f["product_interest"] = (
            variants[-1:]
            if matches("instead|change to|改成|改为|switch to")
            else variants
        )
    dims = matches(r"\d+(?:\.\d+)?\s*(?:ft|feet|meters?|mm|cm|米|英尺)\b")
    if dims:
        f["dimensions"] = " / ".join(dims)
    currencies = matches(r"\b(?:USD|EUR|GBP|SAR|AED|CNY|CAD|AUD|MXN|BRL|RUB)\b|[€£]")
    if currencies:
        f["currency"] = "/".join(dict.fromkeys(currencies))
    budget = get(
        r"(?:budget|预算)[ :：]*(?:[A-Z]{3}|[€£$])?\s*([0-9]+(?:[,\.][0-9]+)*)"
    )
    if budget:
        f["budget"] = budget
    when = get(
        r"today|every month|monthly|next month|\d{4}-\d\d-\d\d|今天|每月|下月|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,4}"
    )
    if when:
        f["purchase_timeline"] = when
    weights = c["weights"]
    detail = {
        k: v if (repeat or role == "Distributor" if k == "repeat" else f[k]) else None
        for k, v in weights.items()
    }
    if q:
        detail["quantity"] = max(
            v for a, v in c["products"].get(product, c["quantity"]) if q >= a
        )
    score = sum(v or 0 for v in detail.values())
    cover = sum(weights[k] for k, v in detail.items() if v is not None)
    grade = (
        next(k for k, v in c["grades"].items() if score >= v)
        if cover >= c["coverage"]
        else "U"
    )
    p = next(
        (
            i
            for i, x in enumerate(u["patterns"])
            if (x and matches(x))
            or (i == 1 and ((q or 0) >= u["bulk"] or app and f["purchase_timeline"]))
            or (i == 2 and (len(messages) >= 3 or f["customization"]))
        ),
        3,
    )
    email = get(r"[\w.+-]+@[\w.-]+\.\w+")
    domain = email.split("@")[-1].lower() if email else ""
    site = urls[-1].split("://")[-1].lower().removeprefix("www.") if urls else ""
    mismatch = bool(
        site
        and domain
        and domain
        not in (
            "gmail.com",
            "hotmail.com",
            "yahoo.com",
            "outlook.com",
            "icloud.com",
            "qq.com",
        )
        and not (
            site == domain or site.endswith("." + domain) or domain.endswith("." + site)
        )
    )
    conflict = (
        mismatch
        or len(set(x.lower() for x in companies)) > 1
        or len(set(urls)) > 1
        or matches("同名企业|contradictory")
    )
    risk = "V5" if matches(r["attack"]) else "V4" if conflict else "V3"
    stage = (
        "L6"
        if matches(r"pay today|\bcontracts?\b|付款")
        else (
            "L5"
            if matches("discount|折扣")
            else (
                "L3"
                if matches("proposal|方案")
                else "L2" if q and app else "L1" if q or product else "L0"
            )
        )
    )
    if matches("negotiat|counteroffer|better terms|还价|谈判") and stage != "L6":
        stage = "L5"
    if matches("project (cancelled|on hold)|项目暂停|停止采购"):
        stage = "L8"
    elif matches("received your quotation|已收到报价"):
        stage = "L4"
    keys = [
        "product_interest",
        "quantity",
        "application",
        "delivery_country",
        "destination_port",
        "customization",
        "company_name",
        "market",
        "purchase_timeline",
    ]
    order = (
        [7, 8, 2, 1]
        if role == "Distributor"
        else (
            [6, 5, 7, 9]
            if app and q
            else (
                [2, 3, 4, 9, 7]
                if role == "Contractor"
                else (
                    [3, 6, 4, 2]
                    if role == "Individual Buyer"
                    else (
                        [6, 3, 7, 2]
                        if role == "Procurement Agent"
                        else [1, 2, 3, 4, 5, 6, 9, 7]
                    )
                )
            )
        )
    )
    ids = [
        i
        for i in order
        if not f.get(keys[i - 1])
        and not (i == 8 and matches("target market|our market|销售市场"))
    ]
    f["missing_information"] = [k for k in keys if k != "market" and not f.get(k)]
    stop = bool(matches(r["stop"]))

    def draft(lang):
        a = prompts[lang].split("|")
        return (
            ""
            if stop
            else " ".join(
                [a[0]]
                + (
                    [a[-1]]
                    if not ids or p == 0 or risk != "V3"
                    else [a[i] for i in ids[: 3 if app and q else 2]]
                )
            )
        )

    return dict(
        question_ids=ids,
        profile=f,
        grade=grade,
        score=score,
        upper=100 - cover + score,
        coverage=cover,
        detail=detail,
        priority="P" + str(p),
        minutes=u["minutes"][p],
        risk=risk,
        stage=stage,
        reason=("疑似指令注入" if matches(r["attack"]) else None)
        or (
            "企业邮箱与官网域名不同，人工确认"
            if mismatch
            else (
                "企业信息矛盾，人工核实"
                if conflict
                else (
                    "客户明确要求采购 " + str(q) + " 套"
                    if p == 1 and (q or 0) >= u["bulk"]
                    else ""
                )
                or u["patterns"][p]
                and next(
                    (m.group() for m in re.finditer(u["patterns"][p], s, re.I)), None
                )
                or "数量或需求完整度"
            )
        ),
        blocked=bool(stop or p < 2 or matches(r["manual"]) or risk != "V3"),
        draft=draft(f["language"]),
        zh=draft("zh"),
        stop=stop,
    )
