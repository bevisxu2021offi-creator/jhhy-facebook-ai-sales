import pytest, json, hmac, hashlib, time, io
from fastapi.testclient import TestClient
from services.bridge.main import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    for k, v in dict(
        ADMIN_KEY="admin",
        STAFF_KEY="staff",
        BOT_SECRET="demo",
        INBOX_ID="3",
        ACCOUNT_ID="7",
        SEED="0",
        DB=str(tmp_path / "api.db"),
    ).items():
        monkeypatch.setenv(k, v)
    with TestClient(app, headers={"x-local": "1", "x-key": "admin"}) as c:
        yield c


def test_agent(client):
    b = dict(
        event="message_created",
        account={"id": 7},
        conversation={"id": 13, "inbox_id": 3},
        message_type="incoming",
        id=42,
        content="Hi",
        sender={"type": "contact", "name": "Fixture"},
        created_at=time.time(),
    )
    assert client.post("/agentbot", json=b).status_code == 403

    def send():
        raw = json.dumps(b).encode()
        assert (
            client.post(
                "/agentbot",
                content=raw,
                headers={
                    "x-bridge-signature": hmac.new(b"demo", raw, "sha256").hexdigest()
                },
            ).status_code
            == 200
        )

    for _ in range(10):
        send()

    def chat():
        return client.get("/api/state").json()["chats"]["cw-7-13"]

    assert len(chat()["messages"]) == len(chat()["history"]) == 1
    assert (
        client.post(
            "/api/action", json=dict(op="send", id="cw-7-13", revision="42", text="No")
        ).status_code
        == 409
    )
    b.update(message_type="outgoing", id=43, sender={"type": "user"})
    send()
    assert chat()["human"] and not chat()["pending"]


def test_roles(client):
    assert client.get("/api/state", headers={"x-key": "no"}).status_code == 401
    assert client.post(
        "/api/import", files={"file": ("price.csv", b"internal,123")}
    ).is_success
    assert (
        "internal,123" not in client.get("/api/state", headers={"x-key": "staff"}).text
    )
    assert (
        client.post(
            "/api/action",
            headers={"x-key": "staff"},
            json={"op": "settings", "settings": {}},
        ).status_code
        == 403
    )
    assert client.get("/api/reports.xlsx").content[:2] == b"PK"


def test_stale(client):
    for i in ["old", "new"]:
        client.post("/api/action", json=dict(op="in", id="a", mid=i, text="hello"))
    assert (
        client.post(
            "/api/action", json=dict(op="send", id="a", revision="old", text="ok")
        ).status_code
        == 409
    )
    assert client.post("/api/action", json=dict(op="delete", id="a")).is_success
    assert not client.get("/api/state").json()["chats"]


def test_import_isolation(client):
    assert client.post(
        "/api/import?internal=false", files={"file": ("prices.csv", b"cost price,100")}
    ).is_success
    assert client.post(
        "/api/import?internal=false", files={"file": ("prices.csv", b"test,100")}
    ).is_success
    assert client.get("/api/state").json()["kb"][0]["scope"] == "内部"
