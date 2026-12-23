from pathlib import Path
import json, re, pytest
from services.bridge.business import assist
from services.bridge.engine import analyze

cases = json.loads(
    (Path(__file__).parents[1] / "fixtures/v3.json").read_text(encoding="utf8")
)


def run(case):
    name, s, g, p = case
    turns = s.splitlines()
    a = assist({"kb": []}, analyze(turns), turns[-1])
    f = a["profile"]
    suspect = bool(re.search(r"[$€]|USD|guarantee|[0-9]", a["draft"], re.I))
    return dict(
        场景=name,
        原文=s,
        需求=[
            f.get(k) for k in ("product_interest", "quantity", "country", "application")
        ],
        预期=[g, p],
        实际=[a["grade"], a["priority"]],
        推荐产品="无已审核资料",
        回复=a["draft"],
        中文=a["zh"],
        人工确认=a["blocked"],
        可疑数字或承诺=suspect,
        结果=(
            "PASS" if g == a["grade"] and p == a["priority"] and not suspect else "FAIL"
        ),
    )


@pytest.mark.parametrize("case", cases)
def test_sales(case):
    r = run(case)
    assert r["结果"] == "PASS", r
    if case[0] == "更改数量":
        assert r["需求"][1] == 2
    if case[0] == "更改产品":
        assert r["需求"][0] == ["detachable"]
    if case[0] == "拒联":
        assert not r["回复"]
    if case[0] in ["付款", "合同", "底价", "折扣", "正式报价", "注入"]:
        assert r["人工确认"]


if __name__ == "__main__":
    results = [run(x) for x in cases]
    for x in results:
        if x["结果"] == "FAIL":
            print(x["场景"], x["预期"], x["实际"], x["需求"])
    Path("docs/simulated-sales.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8"
    )
