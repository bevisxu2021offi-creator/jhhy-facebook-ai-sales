from urllib.robotparser import RobotFileParser
import warnings
from bs4 import XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
import time, re, json, pathlib, os

base = "https://jhhycontainerhouse.com/"
r = RobotFileParser(base + "robots.txt")
import httpx

r.parse(httpx.get(base + "robots.txt").raise_for_status().text.splitlines())
paths = [
    "",
    "sitemap_index.xml",
    "about-us",
    "contact-us",
    "honor",
    "custom-service",
    "after-sales-service",
    "articlecategory/projects",
    "articlecategory/news",
    "articlecategory/faq",
    "jhhy-container-camp/shandong-shengli-oilfield-modular-living-camp-project352-units",
]
paths += [
    "category/" + x + "-container-house"
    for x in ["z-type-folding", "flat-pack", "detachable", "expandable"]
]
paths += [
    "product/" + x + "/"
    for x in [
        "20ft-z-type-folding-container-home-for-portable-project-housing",
        "detachable-prefabricated-container-house-for-site-offices",
        "20ft-40ft-expandable-modular-home-for-multi-room-accommodation",
    ]
]
from bs4 import BeautifulSoup

failed = 0
for i, p in enumerate(paths):
    u = base + p
    if not r.can_fetch("*", u):
        continue
    time.sleep(1.5)
    try:
        import httpx

        a = httpx.get(u, timeout=18)
        if a.is_redirect and a.next_request and str(a.next_request.url) == u + "/":
            a = httpx.get(u + "/", timeout=18)
        a.raise_for_status()
        s = BeautifulSoup(a.content, "html.parser")
        for e in s.select("nav,footer,header,script,style"):
            e.decompose()
        t = "\n".join(
            dict.fromkeys(x.strip() for x in s.stripped_strings if len(x) > 3)
        )
        if p.startswith("product/"):
            photos = [
                node.get("content", "")
                for node in s.select('meta[property="og:image"]')
            ]
            photos += [
                node.get("href", "")
                for node in s.select(".woocommerce-product-gallery a[href]")
            ]
            photos = list(
                dict.fromkeys(
                    url
                    for url in photos
                    if url.startswith(base + "wp-content/uploads/") and not "?" in url
                )
            )[:5]
            if photos:
                t += "\nProduct images (official source)\n" + "\n".join(photos)
        print(p, len(t), flush=True)
        if len(t) > 60:
            f = pathlib.Path(
                "knowledge/"
                + (
                    "products"
                    if "/" in p and p.startswith(("category", "product"))
                    else "company"
                )
                + f"/{i}.json"
            )
            if os.getenv("JHHY_HOME"):
                f = pathlib.Path(os.environ["JHHY_HOME"]) / f
            f.parent.mkdir(exist_ok=True, parents=True)
            if f.exists() and json.loads(f.read_text(encoding="utf8"))["content"] == t:
                continue
            f.write_text(
                json.dumps(
                    dict(
                        source=u,
                        product=s.title.get_text(strip=True) if s.title else p,
                        content=t,
                        updated=int(time.time()),
                        scope="参考",
                        public=False,
                        status="待审核",
                        expires=None,
                    ),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf8",
            )
    except Exception as e:
        failed += 1
        print(p, type(e).__name__)
if failed:
    raise SystemExit(2)
