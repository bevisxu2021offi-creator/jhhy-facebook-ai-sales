import time, io, os, json, pytest, httpx
from services.bridge import business as b
from services.bridge.workflow import receive
from services.bridge.store import state
from services.bridge.channels import Message, ingest, dispatch, adapter
from fastapi import HTTPException


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DB", str(tmp_path / "sales.db"))


def approve(d, x):
    return b.review(d, dict(x, action="已审核", confirm=True))


def test_seven_stages(isolated):
    with state() as d:
        ask = "What is the wall panel thickness for folding houses?"
        c = receive(d, "a", "Test", ask, "01", source="paste")
        assert c["gap"] and "50" not in c["draft"]
        assert b.statistics(d)["week"]["墙板厚度"] == [1, 1]
        assert (
            b.parse("模拟20尺折叠房，标准墙板厚度是50毫米，可升级到75毫米")["墙板"]
            == "50毫米"
        )
        x = b.edit(
            d,
            dict(
                title="模拟参数",
                product="folding",
                topic="墙板厚度",
                scope="公开",
                content="The demo wall panel is 50 mm thick.",
                zh="测试墙板为50毫米。",
            ),
        )
        assert not b.valid(x)
        x = approve(d, x)
        c = receive(d, "b", "Test", ask, "02", source="paste")
        assert c["draft"] == x["content"] and not c["gap"]
        b.feedback(
            d,
            c,
            dict(
                revision="02",
                result="修改后采用",
                final="The sample panel is 50 mm.",
                suggest=True,
            ),
        )
        assert d["kb"][0]["status"] == "待审核" and not d["kb"][0]["public"]
        t = approve(
            d,
            b.edit(
                d,
                dict(
                    title="模拟首次接待",
                    category="标准话术",
                    scope="公开",
                    topic="首次欢迎",
                    content="Hello! Which house do you need?",
                    zh="您好，需要什么房型？",
                ),
            ),
        )
        for i in range(30):
            c = receive(
                d, "t" + str(i), "Fixture", "Hello", "a" + str(i), source="paste"
            )
            assert c["draft"] == t["content"]
            row = b.feedback(
                d, c, dict(revision=c["revision"], result="直接采用", final=c["draft"])
            )
            if i == 29:
                assert not b.quality(d, t)["eligible"]
            b.command(d, "verifyreply", dict(id=row["id"], review="通过"))
        assert b.quality(d, t)["eligible"] and not b.quality(d, t)["enabled"]
        b.command(d, "approveauto", dict(t, confirm=True))
        assert b.quality(d, t)["enabled"]
    calls = []

    def handle(req):
        if req.method == "GET":
            return httpx.Response(200, json={"id": "123"})
        calls.append(json.loads(req.content)["text"]["body"])
        return httpx.Response(200, json={"messages": [{"id": "out"}]})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        a = adapter(
            dict(
                governed=True,
                channel="whatsapp",
                account="123",
                token="fixture",
                secret="fixture",
                graph="v27.0",
                verified=True,
                send=True,
                auto=True,
            ),
            client,
        )
        for i in ["1", "2"]:
            m = Message("whatsapp", "123", i, i, time.time(), "Hello")
            with state() as d:
                ingest(d, m)
                c = d["chats"][m.conversation]
                c.update(mode="Auto", pending=time.time() - 2)
                if i == "2":
                    b.review(d, dict(t, action="已过期"))
            assert dispatch(a, m.conversation, m.mid, auto=True)["status"] == (
                "accepted" if i == "1" else "blocked"
            )
        assert calls == [t["content"]]


def test_import_and_versions(isolated):
    with state() as d:
        rows = b.canned(
            [
                dict(short_code="q", content="Hello", visibility=v)
                for v in ("shared", "personal")
            ]
        )
        assert len(rows) == 1
        b.command(d, "importpack", dict(items=rows))
        assert not b.package(d)["items"]
        x = approve(
            d,
            b.edit(d, dict(title="成本表", content="supplier price 100", scope="公开")),
        )
        assert x["scope"] == "内部" and not b.package(d)["items"]
        x = approve(d, b.edit(d, dict(title="说明", content="A", scope="公开")))
        assert b.package(d)["items"][0]["content"] == "A"
        with pytest.raises(HTTPException):
            b.edit(d, dict(title="说明", content="B"))
        y = b.edit(d, dict(x, content="B"))
        with pytest.raises(HTTPException):
            b.review(d, dict(y, action="已审核"))
        z = b.review(d, dict(y, action="恢复", restore=x["version"]))
        assert z["content"] == "A" and not z["public"]


def test_files():
    import openpyxl, docx

    f = io.BytesIO()
    w = openpyxl.Workbook()
    w.create_sheet("Sheet2")
    w.worksheets[1].append(["标题"])
    w.worksheets[1].append(["数量", "产品"])
    w.worksheets[1].append([100, "折叠房"])
    w.save(f)
    assert "数量：100" in b.preview(f.getvalue(), "q.xlsx", 1, 2)["text"]
    f = io.BytesIO()
    doc = docx.Document()
    doc.add_paragraph("folding")
    doc.save(f)
    assert "folding" in b.preview(f.getvalue(), "q.docx")["text"]
    assert "100" in b.preview(b"units\n100", "q.csv")["text"]
    with pytest.raises(HTTPException):
        b.preview(b"bad", "q.exe")


@pytest.mark.parametrize(
    "provider", ["deepseek", "openai", "openrouter", "ollama", "custom"]
)
def test_probe_boundary(provider, isolated, monkeypatch):
    from services.bridge import desk
    from services.bridge import desktop

    with state() as d:
        d["settings"]["budget"] = 0.01
    monkeypatch.setattr(
        desktop,
        "cfg",
        dict(
            PROVIDER=provider,
            MODEL="fixture",
            MODEL_CAP=0.01,
            endpoint="https://model.example/v1",
            MODEL_KEY="fixture",
        ),
    )
    monkeypatch.setenv("endpoint", "https://model.example/v1")

    def handle(req):
        assert req.url.path.endswith("chat/completions")
        return httpx.Response(
            200,
            json=dict(
                model="fixture",
                usage={"total_tokens": 25},
                choices=[
                    {
                        "message": {
                            "content": json.dumps(
                                dict(
                                    quantity=100,
                                    country="Saudi Arabia",
                                    product="container houses",
                                    application="construction camp",
                                    reply="What port?",
                                    zh="目的港？",
                                )
                            )
                        }
                    }
                ],
            ),
        )

    cls = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: cls(transport=httpx.MockTransport(handle), **kwargs),
    )
    assert desk.probe("probe")["passed"]
    with pytest.raises(HTTPException):
        desk.probe("probe")
    with state() as d:
        assert d["costs"][0]["usage"]["total_tokens"] == 25
    monkeypatch.setattr(desktop, "cfg", {})
    with pytest.raises(HTTPException):
        desk.probe("probe")


def test_isolated_replay(isolated):
    with state() as d:
        out = b.command(
            d,
            "replay",
            dict(items=[dict(text="I need 8 units", reply="Test only")] * 20),
        )
        assert (
            len(out["rows"]) == 20
            and not d["chats"]
            and not d["reports"]
            and not d["costs"]
        )


def test_sensitive_excluded(isolated):
    with state() as d:
        x = approve(
            d,
            b.edit(
                d,
                dict(
                    category="标准话术",
                    scope="公开",
                    content="Good day",
                    title="test",
                    zh="最低成交价",
                    topic="首次欢迎",
                ),
            ),
        )
        assert not b.valid(x)
        assert b.package(d)["items"] == []
