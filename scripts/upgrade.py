import json, urllib.request, hashlib, zipfile, shutil, sys, subprocess, tempfile, re
from pathlib import Path

URL = "https://api.github.com/repos/bevisxu2021offi-creator/jhhy-facebook-ai-sales/releases/latest"


def latest():
    import httpx

    r = httpx.get(URL, timeout=12)
    if r.status_code == 404:
        return {"status": "暂无稳定发行版"}
    b = r.raise_for_status().json()
    if (
        b["draft"]
        or b["prerelease"]
        or not re.fullmatch(r"v\d+\.\d+\.\d+", b["tag_name"])
    ):
        raise ValueError("非稳定版本")
    return dict(
        status="stable",
        version=b["tag_name"],
        notes=b["body"][:3000],
        asset=next((a for a in b["assets"] if a["name"] == "jhhy-desktop.zip"), None),
    )


def deploy(m, folder):
    m.stop()
    try:
        saved = m.backup()
    except Exception:
        m.start(m.prepare())
        raise
    cfg = m.CONF.read_bytes()
    try:
        subprocess.check_call(
            [sys.executable, str(folder / "scripts/local.py"), "activate"]
        )
        if not m.rpc("health"):
            raise RuntimeError("新版健康检查失败")
    except BaseException:
        m.stop()
        shutil.copy2(saved, m.DB)
        m.CONF.write_bytes(cfg)
        m.ACTIVE.write_text(str(m.ROOT), encoding="utf8")
        m.start(m.prepare())
        raise


def update(m):
    py = m.prepare(extract=False)
    subprocess.check_call([str(py), str(m.ROOT / "scripts/upgrade.py"), "apply"])


if __name__ == "__main__":
    import local as m, httpx

    data = latest()
    print(data.get("version", ""), data.get("notes", ""), data["status"])
    if not data.get("asset"):
        sys.exit()
    from packaging.version import Version

    if Version(data["version"]) <= Version(m.VERSION):
        sys.exit("已是最新版本")
    asset = data["asset"]
    if not asset.get("digest", "").startswith("sha256:") or not asset[
        "browser_download_url"
    ].startswith(
        "https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/releases/download/"
    ):
        raise ValueError("缺少可靠校验摘要")
    blob = (
        httpx.get(asset["browser_download_url"], timeout=90, follow_redirects=True)
        .raise_for_status()
        .content
    )
    if "sha256:" + hashlib.sha256(blob).hexdigest() != asset["digest"]:
        raise ValueError("文件不一致")
    target = Path(tempfile.mkdtemp(dir=m.HOME, prefix="release-"))
    import io

    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for item in z.namelist():
            if not (target / item).resolve().is_relative_to(target):
                raise ValueError("非法路径")
        z.extractall(target)
    if (target / "VERSION").read_text().strip() != data["version"][1:]:
        raise ValueError("版本不一致")
    deploy(m, target)
