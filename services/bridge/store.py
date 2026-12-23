import os, json, sqlite3, threading, time, contextlib, pathlib, difflib
from .engine import config

lock = threading.RLock()


@contextlib.contextmanager
def state():
    with lock:
        if os.getenv("DATABASE_URL"):
            import psycopg

            conn = psycopg.connect(os.environ["DATABASE_URL"])
            marker = "%s"
        else:
            conn = sqlite3.connect(os.getenv("DB", "data/local.db"))
            marker = "?"
        try:
            conn.execute(open("database/migrations/001.sql").read())
            row = conn.execute(
                "SELECT payload FROM workspace WHERE id=1"
                + (" FOR UPDATE" if marker == "%s" else "")
            ).fetchone()
            d = (
                json.loads(row[0])
                if row
                else dict(
                    chats={},
                    reports=[],
                    kb=[],
                    events=[],
                    costs=[],
                    settings=dict(
                        cache=7, limit=20, budget=0, retention=90, auto=False
                    ),
                )
            )
            before = json.dumps(d) if row else ""
            yield d
            after = json.dumps(d)
            if before != after:
                conn.execute(
                    "INSERT INTO workspace VALUES(1,"
                    + marker
                    + ") ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                    (after,),
                )
            conn.commit()
        finally:
            conn.close()


def version(d, item):
    old = next((x for x in d["kb"] if x["source"] == item["source"]), None)
    if old:
        if item.get("crawl") and old.get("hash") == item["hash"]:
            return
        item["diff"] = "\n".join(
            difflib.unified_diff(
                old["content"].splitlines(), item["content"].splitlines()
            )
        )[:3000]
    item.update(version=1 + (old or {}).get("version", 0), updated=int(time.time()))
    d["kb"].insert(0, item)


def refresh(d):
    import hashlib

    sources = {p: p for p in pathlib.Path("knowledge").glob("*/*.json")}
    if os.getenv("JHHY_HOME") and os.getenv("TEST_MODE") != "1":
        base = pathlib.Path(os.environ["JHHY_HOME"])
        for p in (base / "knowledge").glob("*/*.json"):
            sources[p.relative_to(base)] = p
    for path in sorted(sources.values()):
        if path.parent.name == "internal":
            continue
        item = json.loads(path.read_text(encoding="utf8"))
        version(
            d,
            dict(
                item,
                crawl=True,
                hash=hashlib.sha256(item["content"].encode()).hexdigest(),
            ),
        )


def cosine(q, v):
    import math

    if not q or not v:
        return 0.0
    if os.getenv("DATABASE_URL"):
        import psycopg

        def literal(a):
            return "[" + ",".join(str(a[i]) for i in range(512)) + "]"

        with psycopg.connect(os.environ["DATABASE_URL"]) as db:
            return db.execute(
                "SELECT 1 - (%s::vector <=> %s::vector)", (literal(q), literal(v))
            ).fetchone()[0]
    return sum(q[i] * v[i] for i in q) / math.sqrt(
        sum(i * i for i in q.values()) * sum(i * i for i in v.values())
    )


def retrieve(d, text):
    import re, math, collections, hashlib

    def vector(s):
        words = re.findall("[a-z]{3,}|[一-鿿]", s.lower())
        return set(words), collections.Counter(
            int(hashlib.sha256(x.encode()).hexdigest(), 16) % 512
            for w in words
            for x in [w[i : i + 3] for i in range(max(1, len(w) - 2))]
        )

    keys, q = vector(text)
    seen = set()
    scores = []
    for x in d["kb"]:
        if x["source"] in seen:
            continue
        seen.add(x["source"])
        if (
            not x["public"]
            or x["status"] != "已审核"
            or x["scope"] == "内部"
            or x["expires"]
            and x["expires"] < time.time()
        ):
            continue
        k, v = vector(x["product"] + " " + x["content"])
        score = len(keys & k) + cosine(q, v)
        if score >= 1:
            scores.append((score, x))
    return [x for _, x in sorted(scores, key=lambda t: -t[0])[:3]]
