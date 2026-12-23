"""Direct Meta adapters. No credentials, transport or platform permissions are simulated."""

import hmac, hashlib, json, time, re, httpx
from dataclasses import dataclass
from .store import state, retrieve
from .workflow import receive, event, expired


@dataclass(frozen=True)
class Message:
    channel: str
    account: str
    peer: str
    mid: str
    ts: float
    text: str = ""
    name: str = ""
    kind: str = "text"
    status: str = ""

    @property
    def conversation(self):
        return f"{self.channel}:{self.account}:{self.peer}"


class BaseChannelAdapter:
    name = "base"

    def __init__(self, cfg, client=None):
        self.cfg = cfg
        self.client = client or httpx

    def unsupported(self, *args, **kw):
        return {"status": "unsupported"}

    connect = disconnect = health_check = receive_message = normalize_message = (
        send_message
    ) = get_message_status = can_send = verify_webhook = handoff = unsupported


class BrowserAssistantAdapter(BaseChannelAdapter):
    name = "browser"


class MockAdapter(BaseChannelAdapter):
    name = "demo"

    def health_check(self):
        return {"status": "demo"}


class Meta(BaseChannelAdapter):
    def ready(self):
        return bool(
            self.cfg.get("channel") == self.name
            and self.cfg.get("token")
            and re.fullmatch("v[0-9]{1,3}\\.[0-9]", self.cfg.get("graph", ""))
            and re.fullmatch("[0-9]+", self.cfg.get("account", ""))
        )

    def verify_webhook(self, raw, signature):
        key = self.cfg.get("secret")
        return bool(
            key
            and signature
            and hmac.compare_digest(
                "sha256=" + hmac.new(key.encode(), raw, "sha256").hexdigest(), signature
            )
        )

    def request(self, method, path="", **kw):
        if not self.ready():
            raise ValueError("未授权")
        return self.client.request(
            method,
            "https://graph.facebook.com/"
            + self.cfg["graph"]
            + "/"
            + self.cfg["account"]
            + path,
            headers={"Authorization": "Bearer " + self.cfg["token"]},
            timeout=12,
            follow_redirects=False,
            **kw,
        )

    def health_check(self):
        if not self.ready():
            return {"status": "unconfigured"}
        try:
            res = self.request("GET", params={"fields": "id"})
            if (
                res.status_code in (401, 403)
                or res.status_code == 400
                and res.json().get("error", {}).get("code") in (190, 10, 200)
            ):
                return {
                    "status": (
                        "expired"
                        if res.status_code == 401
                        or res.json().get("error", {}).get("code") == 190
                        else "denied"
                    )
                }
            res.raise_for_status()
            return {
                "status": (
                    "connected"
                    if str(res.json()["id"]) == self.cfg["account"]
                    else "failed"
                )
            }
        except Exception:
            return {"status": "failed"}

    connect = health_check

    def disconnect(self):
        self.cfg.update(send=False, auto=False, token="")
        return {"status": "disabled"}

    def receive_message(self, payload):
        now = time.time()
        for msg in self.normalize_message(payload):
            if (
                msg.account != self.cfg.get("account")
                or not msg.mid
                or not re.fullmatch("[0-9]{1,32}", msg.peer)
                or not (now - 604800 < msg.ts <= now + 60)
            ):
                continue
            yield msg

    def handoff(self, c):
        c.update(human=True, pending=None)
        return {"status": "local", "remote": "unsupported"}

    def get_message_status(self, c):
        return c.get("delivery", {"status": "unknown"})

    def can_send(self, c, rev, auto=False):
        ok = (
            self.ready()
            and self.cfg.get("send") is True
            and self.cfg.get("verified")
            and self.cfg.get("secret")
            and c.get("source") == self.name
            and c["id"] == f"{self.name}:{self.cfg['account']}:{c.get('peer')}"
            and c["revision"] == rev
            and not expired(c)
            and not c["stop"]
            and c["unread"]
            and c.get("delivery", {}).get("status")
            not in ("sending", "unknown", "failed")
            and not any(m.get("reply_to") == rev for m in c["messages"])
        )
        if auto:
            ok = (
                ok
                and self.cfg.get("auto") is True
                and c["mode"] == "Auto"
                and not c["human"]
                and not c["blocked"]
                and c["risk"] == "V3"
                and c["priority"] in ("P2", "P3")
                and c["stage"] not in ("L6", "L7", "L8")
                and c.get("streak", 0) < self.cfg.get("limit", 3)
                and time.time() - c.get("last_auto", 0) >= self.cfg.get("cooldown", 60)
            )
        return bool(ok)

    def send_message(self, peer, text):
        try:
            r = self.request("POST", "/messages", json=self.body(peer, text))
            if 400 <= r.status_code < 500:
                return {"status": "failed", "http": r.status_code}
            r.raise_for_status()
            mid = self.message_id(r.json())
            if not mid:
                raise ValueError()
            return {"status": "accepted", "mid": mid}
        except Exception:
            return {"status": "unknown"}


class FacebookAdapter(Meta):
    name = "facebook"

    def body(self, peer, text):
        return {
            "recipient": {"id": peer},
            "messaging_type": "RESPONSE",
            "message": {"text": text},
        }

    def message_id(self, b):
        return b["message_id"]

    def normalize_message(self, b):
        if b.get("object") != "page":
            return
        for entry in b.get("entry", []):
            account = str(entry["id"])
            for e in entry.get("messaging", []):
                ts = e["timestamp"] / 1000
                peer = str(e["sender"]["id"])
                if "delivery" in e:
                    for mid in e["delivery"].get("mids", []):
                        yield Message(
                            self.name, account, peer, mid, ts, status="delivered"
                        )
                m = e.get("message")
                if not m or not m.get("mid"):
                    continue
                if m.get("is_echo"):
                    if peer == account:
                        yield Message(
                            self.name,
                            account,
                            str(e["recipient"]["id"]),
                            m["mid"],
                            ts,
                            m.get("text", ""),
                            kind="echo",
                        )
                elif str(e["recipient"]["id"]) == account:
                    kind = "attachment" if m.get("attachments") else "text"
                    yield Message(
                        self.name,
                        account,
                        peer,
                        m["mid"],
                        ts,
                        m.get("text") or "[附件待人工查看]",
                        kind=kind,
                    )


class WhatsAppAdapter(Meta):
    name = "whatsapp"

    def body(self, peer, text):
        return {
            "messaging_product": "whatsapp",
            "to": peer,
            "type": "text",
            "text": {"body": text},
        }

    def message_id(self, b):
        return b["messages"][0]["id"]

    def normalize_message(self, b):
        if b.get("object") != "whatsapp_business_account":
            return
        for entry in b.get("entry", []):
            for change in entry.get("changes", []):
                v = change["value"]
                account = str(v.get("metadata", {}).get("phone_number_id", ""))
                names = {
                    x.get("wa_id"): x.get("profile", {}).get("name", "")
                    for x in v.get("contacts", [])
                }
                for m in v.get("messages", []):
                    peer = m["from"]
                    kind = m["type"]
                    part = m.get(kind, {})
                    text = (
                        part.get("body")
                        if kind == "text"
                        else "["
                        + kind
                        + " · 请人工查看] "
                        + (part.get("caption") or part.get("filename") or "")
                    )
                    yield Message(
                        self.name,
                        account,
                        peer,
                        m["id"],
                        float(m["timestamp"]),
                        text or "[空消息]",
                        names.get(peer, ""),
                        kind,
                    )
                for m in v.get("message_echoes", []):
                    yield Message(
                        self.name,
                        account,
                        m["to"],
                        m["id"],
                        float(m["timestamp"]),
                        m.get("text", {}).get("body", ""),
                        kind="echo",
                    )
                for s in v.get("statuses", []):
                    yield Message(
                        self.name,
                        account,
                        s["recipient_id"],
                        s["id"],
                        float(s["timestamp"]),
                        status=s["status"],
                    )


def adapter(cfg, client=None):
    return {
        "facebook": FacebookAdapter,
        "whatsapp": WhatsAppAdapter,
        "browser": BrowserAssistantAdapter,
        "demo": MockAdapter,
    }.get(cfg.get("channel"), BaseChannelAdapter)(cfg, client)


def ingest(d, msg):
    id = msg.conversation
    c = d["chats"].get(id)
    if msg.status or msg.kind == "echo":
        if not c:
            return
        sent = next(
            (m for m in c["messages"] if m["mid"] == msg.mid and m["out"]), None
        )
        if sent:
            if msg.status in ("accepted", "sent", "delivered", "read", "failed"):
                ranks = {
                    "accepted": 0,
                    "sent": 1,
                    "delivered": 2,
                    "read": 3,
                    "failed": 4,
                }
                if ranks.get(sent.get("status"), -1) >= ranks[msg.status]:
                    return
                sent["status"] = msg.status
                if c.get("delivery", {}).get("mid") == msg.mid:
                    c["delivery"]["status"] = msg.status
                if msg.status == "failed":
                    c.update(human=True, pending=None, unread=max(1, c["unread"]))
                    event(d, id, "平台返回发送失败，请核对")
        elif msg.kind == "echo":
            c.update(human=True, pending=None, streak=0)
            if msg.ts >= c["last"]:
                c.update(unread=0, draft="", zh="")
            c["messages"].append(
                dict(mid=msg.mid, out=True, text=msg.text, time=msg.ts)
            )
            event(d, id, "外部回复，已转人工")
        return
    if c and any(m["mid"] == msg.mid for m in c["messages"]):
        return
    c = receive(
        d, id, msg.name or msg.peer, msg.text[:4000], msg.mid, msg.ts, msg.channel
    )
    c["peer"] = msg.peer
    if msg.kind != "text":
        c.update(human=True, pending=None, blocked=True)
        event(d, id, "附件需人工查看")
    if c["priority"] in ("P0", "P1"):
        c.update(follow=True, remind=time.time(), ack=False)


def dispatch(a, id, rev, text=None, auto=False):
    with state() as d:
        c = d["chats"].get(id)
        if not isinstance(a, Meta) or not c or not a.can_send(c, rev, auto):
            return {"status": "blocked"}
        if auto:
            if not c.get("pending") or c["pending"] > time.time():
                return {"status": "blocked"}
            c["pending"] = None
            last = next(m for m in c["messages"] if m["mid"] == rev and not m["out"])
            if last["out"] or not re.fullmatch(
                r"(?:hi|hello|expandable|detachable|folding|flat pack|container house|你好|hola|bonjour)[ !.?]*",
                last["text"],
                re.I,
            ):
                return {"status": "blocked"}
            from .business import auto_text

            if a.cfg.get("governed"):
                text = auto_text(d, c)
                if not text:
                    return {"status": "blocked"}
            refs = retrieve(d, last["text"])
            if (
                not a.cfg.get("governed")
                and not refs
                or not c["refs"]
                or not a.cfg.get("governed")
                and not any(x["source"] in c["refs"] for x in refs)
            ):
                return {"status": "blocked"}
            from .engine import analyze

            if not a.cfg.get("governed"):
                text = analyze(c["profile"]["evidence"])["draft"]
        if not isinstance(text, str) or not 0 < len(text.strip()) <= 1800:
            return {"status": "blocked"}
        c["delivery"] = dict(status="sending", revision=rev, time=time.time())
        c["pending"] = None
        peer = c["peer"]
    if a.cfg.get("governed") and a.health_check()["status"] != "connected":
        a.cfg.update(verified=False, send=False, auto=False)
        with state() as d:
            chat = d["chats"].get(id)
            if chat:
                chat.update(
                    delivery=dict(status="cancelled", revision=rev),
                    human=True,
                    pending=None,
                )
                event(d, id, "无法确认账号授权，已暂停发送，请负责人检查网络及授权")
        return {"status": "cancelled"}
    # Commit a reservation before the network call. Ambiguous outcomes are never retried.
    with state() as d:
        c = d["chats"].get(id)
        if (
            not c
            or not a.can_send(dict(c, delivery={}), rev, auto)
            or auto
            and a.cfg.get("governed")
            and auto_text(d, c) != text
            or c.get("delivery", {}).get("status") != "sending"
        ):
            if c:
                c["delivery"] = {"status": "cancelled"}
            return {"status": "cancelled"}
        sender = adapter(dict(a.cfg), a.client)
        if not sender.can_send(dict(c, delivery={}), rev, auto):
            c["delivery"] = {"status": "cancelled"}
            return c["delivery"]
    result = sender.send_message(peer, text)
    with state() as d:
        c = d["chats"].get(id)
        if not c:
            return result
        c["delivery"] = dict(result, revision=rev, time=time.time())
        if result["status"] == "accepted":
            if not any(m["mid"] == result["mid"] for m in c["messages"]):
                c["messages"].append(
                    dict(
                        mid=result["mid"],
                        text=text,
                        out=True,
                        auto=auto,
                        reply_to=rev,
                        status="accepted",
                        time=time.time(),
                        seconds=time.time() - c["last"],
                    )
                )
            if c["revision"] == rev:
                c.update(unread=0, draft="", zh="")
            if auto:
                c.update(streak=c.get("streak", 0) + 1, last_auto=time.time())
            else:
                a.handoff(c)
                c["last_human_reply_at"] = time.time()
                c["streak"] = 0
        else:
            a.handoff(c)
        if result["status"] != "accepted" and a.cfg.get("governed"):
            a.cfg["auto"] = False
            if result.get("http") in (401, 403):
                a.cfg.update(verified=False, send=False)
        event(d, id, "官方消息 · " + result["status"])
    return result
