import json, os, time, hashlib, hmac, httpx, pytest
from fastapi.testclient import TestClient
from services.bridge import desktop as desk
from services.bridge.channels import adapter, ingest, Message, dispatch
from services.bridge.workflow import state, work, queue
from services.bridge.engine import analyze
from services.bridge.store import version


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    for k in [
        "DATABASE_URL",
        "RESEARCH_URL",
        "TAVILY_API_KEY",
        "SALES_CHANNEL",
        "JHHY_MINUTES",
    ]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        desk,
        "cfg",
        dict(
            account="123",
            channel="whatsapp",
            graph="v27.0",
            send=True,
            auto=False,
            token="fixture",
            secret="fixture",
            verified=True,
            verify="fixture",
        ),
    )
    monkeypatch.setattr(desk, "checks", {})


def sample(ch="whatsapp", ts=None, peer="77", mid="id1", text="hello"):
    ts = int(ts or time.time())
    if ch == "whatsapp":
        return {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": "123"},
                                "messages": [
                                    {
                                        "type": "text",
                                        "id": mid,
                                        "timestamp": str(ts),
                                        "from": peer,
                                        "text": {"body": text},
                                    }
                                ],
                            }
                        }
                    ]
                }
            ],
        }
    return {
        "object": "page",
        "entry": [
            {
                "id": "123",
                "messaging": [
                    {
                        "timestamp": ts * 1000,
                        "sender": {"id": peer},
                        "recipient": {"id": "123"},
                        "message": {"mid": mid, "text": text},
                    }
                ],
            }
        ],
    }


def signed(client, b):
    raw = json.dumps(b).encode()
    return client.post(
        "/webhook",
        content=raw,
        headers={
            "x-hub-signature-256": "sha256="
            + hmac.new(b"fixture", raw, "sha256").hexdigest()
        },
    )


@pytest.mark.parametrize("ch", ["facebook", "whatsapp"])
def test_webhook(ch):
    desk.cfg["channel"] = ch
    with TestClient(desk.hooks) as c:
        assert c.get("/api/state").status_code == 404
        assert (
            c.get(
                "/webhook?hub.mode=subscribe&hub.verify_token=fixture&hub.challenge=hi"
            ).text
            == "hi"
        )
        assert c.post("/webhook", json=sample(ch)).status_code == 403
        assert signed(c, sample(ch, time.time() - 8 * 86400)).json()["received"] == 0
        for _ in range(10):
            assert signed(c, sample(ch)).is_success
        assert signed(c, sample(ch, peer="88", mid="id2")).is_success
        assert (
            signed(c, sample("facebook" if ch == "whatsapp" else "whatsapp")).json()[
                "received"
            ]
            == 0
        )
    with state() as d:
        assert len(d["chats"]) == 2
        assert all(
            len(x["messages"]) == len(x["history"]) == 1 for x in d["chats"].values()
        )


@pytest.mark.parametrize("ch", ["facebook", "whatsapp"])
@pytest.mark.parametrize("outcome", ["accepted", "unknown", "failed"])
def test_send(ch, outcome):
    desk.cfg["channel"] = ch
    calls = []

    def handler(r):
        calls.append(r)
        body = json.loads(r.content)
        assert r.url.path == "/v27.0/123/messages"
        assert (body["recipient"]["id"] if ch == "facebook" else body["to"]) == "77"
        if outcome == "unknown":
            raise httpx.ReadTimeout("fixture")
        return httpx.Response(
            400 if outcome == "failed" else 200,
            json={"message_id": "out1", "messages": [{"id": "out1"}]},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        a = adapter(desk.cfg, client)
        m = next(a.receive_message(sample(ch)))
        with state() as d:
            ingest(d, m)
        assert dispatch(a, m.conversation, "wrong", "draft")["status"] == "blocked"
        assert dispatch(a, m.conversation, m.mid, "draft")["status"] == outcome
        assert dispatch(a, m.conversation, m.mid, "draft")["status"] == "blocked"
        assert len(calls) == 1
        with state() as d:
            c = d["chats"][m.conversation]
            assert c["human"]
            if outcome == "accepted":
                ingest(
                    d, Message(ch, "123", "77", "out1", time.time(), status="delivered")
                )
                assert a.get_message_status(c)["status"] == "delivered"


def test_restart():
    with state() as d:
        m = next(adapter(desk.cfg).receive_message(sample()))
        ingest(d, m)
        d["chats"][m.conversation]["delivery"] = dict(status="sending")
    desk.recover()
    with state() as d:
        c = d["chats"][m.conversation]
        assert c["human"] and not c["pending"] and c["delivery"]["status"] == "unknown"


def test_auto():
    desk.cfg.update(auto=True, limit=2, cooldown=10)
    calls = []

    def mock(r):
        calls.append(r)
        return httpx.Response(
            200, json={"messages": [{"id": "sent" + str(len(calls))}]}
        )

    with httpx.Client(transport=httpx.MockTransport(mock)) as client:
        a = adapter(desk.cfg, client)
        for i in range(3):
            m = next(a.receive_message(sample(mid=str(i), text="Expandable")))
            with state() as d:
                if not i:
                    version(
                        d,
                        dict(
                            product="Expandable",
                            source="web",
                            content="Expandable",
                            scope="公开",
                            status="已审核",
                            public=True,
                            expires=None,
                        ),
                    )
                ingest(d, m)
                c = d["chats"][m.conversation]
                c.update(mode="Auto", pending=time.time() - 1, last_auto=0)
            dispatch(a, m.conversation, m.mid, auto=True)
    assert len(calls) == 2


def test_follow():
    with state() as d:
        m = next(
            adapter(desk.cfg).receive_message(sample(text="One unit, ready to pay"))
        )
        ingest(d, m)
        d["chats"][m.conversation]["unread"] = 0
    desk.pulse()
    with state() as d:
        c = d["chats"][m.conversation]
        assert c["follow"] and not c["ack"] and c["remind"] > time.time()


def test_research_missing(monkeypatch):
    monkeypatch.setenv("JHHY_HOME", "fixture")
    monkeypatch.setenv("SALES_CHANNEL", "whatsapp")
    monkeypatch.delenv("TEST_MODE", raising=False)
    with state() as d:
        queue(d, "Demo LLC")
    work()
    with state() as d:
        assert d["reports"][0]["status"] == "背调服务尚未配置"


def test_correct():
    a = analyze(
        [
            "We need 50 units, expandable and flat pack for 2027-02-01",
            "Actually 20 units, USD or EUR, 2027-04-12",
        ]
    )
    f = a["profile"]
    assert (
        f["quantity"] == 20
        and f["currency"] == "USD/EUR"
        and f["purchase_timeline"] == "2027-04-12"
        and len(f["product_interest"]) == 2
    )


def test_context(monkeypatch):
    from services.bridge import planner

    monkeypatch.setenv("PROVIDER", "ollama")
    monkeypatch.setenv("MODEL", "test")
    with state() as d:
        m = next(adapter(desk.cfg).receive_message(sample()))
        ingest(d, m)

    def response(provider, model, text, client, instruction):
        assert "turns" in text and "known" in text
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            dict(
                                intent="project",
                                ids=[2],
                                draft="How many units?",
                                zh="需要多少套？",
                            )
                        )
                    }
                }
            ]
        }

    monkeypatch.setattr(planner, "completion", response)
    assert planner.plan(m.conversation, m.mid, True)["review"]
    with state() as d:
        assert d["chats"][m.conversation]["draft"] == "How many units?"
