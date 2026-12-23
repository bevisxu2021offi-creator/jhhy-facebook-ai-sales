"""Model ranks safe follow-ups. It never controls delivery or writes arbitrary text."""

import json, os, time, math, httpx
from .engine import analyze, config, prompts
from .store import state
from .workflow import expired
from .adapters import completion


def eligible(c, mid):
    return (
        c["revision"] == mid
        and c["mode"] == "Copilot"
        and not c["human"]
        and not c["blocked"]
        and c["unread"]
        and not expired(c)
        and not c["stop"]
        and c["risk"] == "V3"
        and c["priority"] not in ("P0", "P1")
        and c["stage"] != "L7"
    )


def plan(id, mid):
    provider = os.environ.get("PROVIDER", "mock")
    model = os.environ.get("MODEL", "")
    if provider == "mock" or provider not in config("models") or not model:
        raise ValueError()
    rate = float(os.getenv("MODEL_CAP", "0"))
    with state() as d:
        c = d["chats"][id]
        if not eligible(c, mid):
            raise ValueError()
        a = analyze(c["profile"]["evidence"])
        f = a["profile"]
        allowed = a["question_ids"]
        if not allowed or a["blocked"]:
            raise ValueError()
        if (
            not math.isfinite(rate)
            or rate < 0
            or (provider != "ollama" and not rate)
            or rate
            + sum(row["usd"] for row in d["costs"] if row["time"] > time.time() - 86400)
            > d["settings"]["budget"]
        ):
            raise ValueError()
        stamp = time.time()
        d["costs"].append(dict(time=stamp, kind=provider + "/draft", usd=rate, id=id))
        payload = dict(
            language=f["language"],
            customer_type=f["customer_type"],
            products=f["product_interest"],
            questions={str(i): prompts["en"].split("|")[i] for i in allowed},
        )
        original = c["draft"]
    with httpx.Client(timeout=30) as client:
        response = completion(
            provider,
            model,
            json.dumps(payload),
            client,
            instruction="Rank the most useful missing sales questions for this customer. Return only a JSON array of 1 to 3 distinct integer question IDs from the supplied choices. Never add facts.",
        )
    with state() as d:
        for row in d["costs"]:
            if row["time"] == stamp:
                row["usage"] = response.get("usage")
    ids = json.loads(response["choices"][0]["message"]["content"])
    if (
        not isinstance(ids, list)
        or not 1 <= len(ids) <= 3
        or not all(type(i) == int and i in allowed for i in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError()

    def render(code):
        template = prompts[code].split("|")
        return " ".join(template[i] for i in [0] + ids)

    with state() as d:
        c = d["chats"][id]
        if not eligible(c, mid) or c["draft"] != original:
            raise ValueError()
        c.update(draft=render(f["language"]), zh=render("zh"), pending=None)
        c["history"].append(
            dict(time=time.time(), provider=provider, questions=ids, mid=mid)
        )
    return {"review": True}
