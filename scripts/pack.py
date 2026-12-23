import shutil, hashlib, zipfile, subprocess, os
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
subprocess.run(
    [
        "npm.cmd" if os.name == "nt" else "npm",
        "--prefix",
        "apps/dashboard",
        "run",
        "build",
    ],
    check=True,
)
# Invoke the local build tools directly. Windows bash.exe may be the WSL stub.
extension = Path("apps/chrome-extension")
dist = extension / "dist"
dist.mkdir(exist_ok=True)
npm = "npm.cmd" if os.name == "nt" else "npm"
if not Path("node_modules/esbuild").is_dir():
    subprocess.run([npm, "ci"], check=True)
subprocess.run(
    [
        "node",
        "-e",
        "require('esbuild').buildSync({entryPoints:process.argv.slice(1),bundle:true,outdir:'apps/chrome-extension/dist'})",
        *map(str, sorted(extension.glob("*.ts"))),
    ],
    check=True,
)
for src in [
    extension / "manifest.json",
    extension / "panel.html",
    Path("node_modules/tesseract.js/dist/worker.min.js"),
    Path("node_modules/tesseract.js-core/tesseract-core-lstm.wasm.js"),
    *[
        Path(
            f"node_modules/@tesseract.js-data/{code}/4.0.0_best_int/{code}.traineddata.gz"
        )
        for code in "eng chi_sim fra spa ara por rus".split()
    ],
]:
    shutil.copyfile(src, dist / src.name)
p = Path("bundle/desktop.zip")
p.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
    for name, base in [
        ("dashboard", "apps/dashboard/dist"),
        ("extension", "apps/chrome-extension/dist"),
    ]:
        for f in sorted(Path(base).rglob("*")):
            if f.is_file() and (
                (name == "dashboard" and f.suffix in (".js", ".css", ".html"))
                or (
                    name == "extension"
                    and f.name
                    in {
                        "content.js",
                        "panel.js",
                        "panel.html",
                        "worker.js",
                        "manifest.json",
                        *[
                            f"{code}.traineddata.gz"
                            for code in "eng chi_sim fra spa ara por rus".split()
                        ],
                        "worker.min.js",
                        "tesseract-core-lstm.wasm.js",
                    }
                )
            ):
                z.write(f, name + "/" + str(f.relative_to(base)).replace(os.sep, "/"))
    for f in Path("node_modules/@tesseract.js-data").glob("*/LICENSE*"):
        z.write(f, "notices/" + f.as_posix())
    for base in [Path("node_modules"), Path("apps/dashboard/node_modules")]:
        for f in base.glob("*/LICENSE*"):
            if f.is_file():
                z.write(f, "notices/" + f.as_posix())
Path("bundle/desktop.sha256").write_text(hashlib.sha256(p.read_bytes()).hexdigest())
