"""Create a static OpenAPI projection using only upstream route signatures."""

import ast, json
from pathlib import Path
from fastapi import FastAPI
from pydantic import create_model

source = Path("upstream/company-research-agent/application.py")
tree = ast.parse(source.read_text())
app = FastAPI(title="Static projection of company research routes")
for node in tree.body:
    if isinstance(node, ast.ClassDef) and node.name == "ResearchRequest":
        fields = {
            x.target.id: ((str, None if x.value else ...))
            for x in node.body
            if isinstance(x, ast.AnnAssign)
        }
        model = create_model("ResearchRequest", **fields)


def post(data: model):
    pass


def job(job_id: str):
    pass


def pdf(filename: str):
    pass


for node in tree.body:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        continue
    for d in node.decorator_list:
        if (
            isinstance(d, ast.Call)
            and isinstance(d.func, ast.Attribute)
            and d.func.attr in ["get", "post"]
            and d.args
        ):
            path = ast.literal_eval(d.args[0])
            if path.startswith("/research"):
                app.add_api_route(
                    path,
                    post if path == "/research" else pdf if "filename" in path else job,
                    methods=[d.func.attr.upper()],
                )
assert len(app.routes) >= 9
Path("docs/research-openapi-static.json").write_text(
    json.dumps(app.openapi(), indent=2)
)
