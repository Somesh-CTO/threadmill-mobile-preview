"""Build a static preview of threadmillhomelinen.com with the mobile CSS applied.

Usage:  python build.py --offline          rebuild from pages already in raw/
        python build.py --import FOLDER    add pages saved from a browser
                                           (Ctrl+S, "Webpage, HTML only"), then build
        python build.py                    try to fetch missing pages, then build

Output goes to docs/ (served by GitHub Pages):
  docs/index.html             phone-frame viewer (before / after toggle)
  docs/store/...              static copies of the store pages
  docs/assets/threadmill-mobile.css
"""
import os, re, sys, time, shutil, posixpath, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "docs")  # GitHub Pages serves /docs
STORE = "https://threadmillhomelinen.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")

# (path on the store, label in the viewer's page picker or None to hide)
PAGES = [
    ("/", "Homepage"),
    ("/collections/sheets", "Sheets collection"),
    ("/collections/blankets-coverlets", "Blankets & coverlets"),
    ("/collections/blankets", None),
    ("/collections/pillowcases", "Pillowcases"),
    ("/collections/jacquard-sheets", None),
    ("/collections/fitted-sheets", None),
    ("/collections/bath-home", None),
    ("/collections/shop-by-thread-count", None),
    ("/collections/shop-by-fiber", None),
    ("/collections/400-tc", None),
    ("/products/threadmill-luxury-supima-cotton-sheets-1200-thread-count-soft-100-cotton-4-pc-bed-sheets-set-king-size-5-star-hotel-quality-with-elasticized-deep-pocket", "Product: 1200 TC Supima sheets"),
    ("/products/threadmill-coverlet", "Product: Coverlet"),
    ("/products/threadmill-800-tc-cotton-sheets", "Product: 800 TC sateen sheets"),
    ("/products/threadmill-100-cotton-blankets", "Product: Cotton blanket"),
    ("/products/threadmill-1000-thread-count-supima-cotton-sheets", None),
    ("/products/threadmill-button-waffle-parent", None),
    ("/products/threadmill-bed-pillows", None),
    ("/products/threadmill-organic-cotton-300-thread-count-sheets", None),
    ("/pages/bedding", "Bedding page"),
    ("/pages/cotton-sheets", None),
    ("/pages/supima", None),
    ("/pages/egyptian-cotton", None),
    ("/pages/organic-cotton-sheet", None),
    ("/pages/bamboo-sheet-sets", None),
    ("/pages/bundles", None),
    ("/pages/bed-pillows", None),
    ("/pages/about-us", "About us"),
    ("/pages/contact-us", None),
    ("/blogs/news", "Journal"),
    ("/cart", "Cart"),
]
MIRRORED = set()
DELAY = 45  # seconds between page requests

# Scripts that send analytics / marketing data. Removed so the preview
# doesn't count fake visits in the client's reports.
TRACKING = re.compile(
    r"googletagmanager|gtag\(|klaviyo|wpmLoader|web-pixels|trekkie|monorail|"
    r"perf-kit|shop\.app|checkouts/internal/preloads|shopify_pay|"
    r"origin_trials|fbq\(|ttq\.|pintrk|clarity\.ms|hotjar|loop-returns|"
    r"shop-js/modules|load_feature|standard-actions\.js",
    re.I,
)
SCRIPT = re.compile(r"<script\b[^>]*>.*?</script>", re.S | re.I)


def out_file(path):
    """Store path -> file under site/store/ (directory-style URLs)."""
    p = path.strip("/")
    return posixpath.join("store", p, "index.html") if p else "store/index.html"


def raw_file(path):
    return os.path.join(RAW, (path.strip("/").replace("/", "__") or "home") + ".html")


def fetch(path):
    """Fetch with curl; back off politely if the store rate-limits (429)."""
    import subprocess
    for attempt in range(3):
        r = subprocess.run(
            ["curl", "-s", "-w", "\n%{http_code}", "-A", UA,
             "-H", "Accept: text/html", "-H", "Accept-Language: en-US",
             STORE + path], capture_output=True)
        body, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
        if code == "200":
            return body
        if code != "429":
            return None
        wait = 60 * (attempt + 1)
        print(f"   {path}: HTTP {code}, waiting {wait}s", flush=True)
        time.sleep(wait)
    return None


def rel(from_file, target_file):
    """Relative link from one output file to another (as a directory URL)."""
    target_dir = posixpath.dirname(target_file)
    r = posixpath.relpath(target_dir, posixpath.dirname(from_file))
    return (r + "/") if r != "." else "./"


def transform(html, path):
    me = out_file(path)

    # 1. Drop tracking scripts.
    html = SCRIPT.sub(lambda m: "" if TRACKING.search(m.group(0)) else m.group(0), html)
    html = re.sub(r'<link[^>]+(googletagmanager|klaviyo)[^>]*>', "", html, flags=re.I)

    # 2. Root-relative asset URLs -> absolute on the live store CDN.
    html = re.sub(r'(?<![\w/.:%-])/(cdn|checkouts|apps|services)/', STORE + r"/\1/", html)

    # 3. Links to pages: local copy if mirrored, otherwise the live store.
    def link(m):
        attr, quote, url = m.group(1), m.group(2), m.group(3)
        u = url
        if u.startswith(STORE):
            u = u[len(STORE):] or "/"
        elif u.startswith("//threadmillhomelinen.com"):
            u = u[len("//threadmillhomelinen.com"):] or "/"
        if not u.startswith("/") or u.startswith("//"):
            return m.group(0)
        clean = re.split(r"[?#]", u)[0].rstrip("/") or "/"
        rest = u[len(re.split(r"[?#]", u)[0]):]
        rest = rest[rest.find("#"):] if "#" in rest else ""
        if clean in MIRRORED:
            return f"{attr}={quote}{rel(me, out_file(clean))}{rest}{quote}"
        return f"{attr}={quote}{STORE}{u}{quote}"

    html = re.sub(r'(href|action)=(["\'])([^"\']*)\2', link, html)

    # 4. Head additions: no search indexing, the mobile CSS, before/after switch.
    css_href = posixpath.relpath("assets/threadmill-mobile.css", posixpath.dirname(me))
    js_href = posixpath.relpath("assets/threadmill-bb.js", posixpath.dirname(me))
    head_add = (
        '<meta name="robots" content="noindex,nofollow">\n'
        f'<link id="tm-mobile-css" rel="stylesheet" href="{css_href}">\n'
        '<script>/* preview: ?v=before shows the live design without the new CSS */\n'
        '(function(){var b=/[?&]v=before/.test(location.search);if(!b)return;\n'
        'var l=document.getElementById("tm-mobile-css");if(l)l.disabled=true;\n'
        'document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[href]");\n'
        'if(!a||a.origin!==location.origin)return;var u=new URL(a.href);\n'
        'u.searchParams.set("v","before");a.href=u.toString();},true);})();</script>\n'
        f'<script src="{js_href}" defer></script>\n'
    )
    html = html.replace("</head>", head_add + "</head>", 1)
    return html


def main():
    offline = "--offline" in sys.argv
    os.makedirs(RAW, exist_ok=True)
    if os.path.isdir(os.path.join(OUT, "store")):
        shutil.rmtree(os.path.join(OUT, "store"))

    # Pages saved from a browser: work out which store page each one is
    # from its canonical link, so file names don't matter.
    if "--import" in sys.argv:
        folder = sys.argv[sys.argv.index("--import") + 1]
        for name in sorted(os.listdir(folder)):
            if not name.lower().endswith((".html", ".htm")):
                continue
            html = open(os.path.join(folder, name), encoding="utf-8", errors="replace").read()
            m = re.search(r'<link[^>]+rel="canonical"[^>]+href="https?://[^/"]+(/[^"?#]*)', html)
            if not m:
                print(f"skip {name}: no canonical link (save as 'Webpage, HTML only')")
                continue
            path = m.group(1).rstrip("/") or "/"
            if "Shopify" not in html[:200000]:
                print(f"skip {name}: doesn't look like the store page")
                continue
            open(raw_file(path), "w", encoding="utf-8").write(html)
            print(f"imported {name} -> {path}")
        offline = True

    # Fetch pages not cached yet (one at a time, slowly). Stop at the first
    # refusal: the store's bot protection decides, we don't push past it.
    if not offline:
        for path, _ in PAGES:
            rf = raw_file(path)
            if os.path.exists(rf):
                continue
            html = fetch(path)
            if html is None or "Verifying your connection" in html[:3000]:
                print(f"stopped: store refused {path}; building with cached pages")
                break
            open(rf, "w", encoding="utf-8").write(html)
            print(f"fetched {path}", flush=True)
            time.sleep(DELAY)

    # Only pages we actually have become local; other links go to the live store.
    have = [(p, lab) for p, lab in PAGES if os.path.exists(raw_file(p))]
    known = {raw_file(p) for p, _ in PAGES}
    for f in sorted(os.listdir(RAW)):            # extra pages someone saved
        full = os.path.join(RAW, f)
        if f.endswith(".html") and full not in known:
            path = "/" + f[:-5].replace("__", "/")
            t = re.search(r"<title>\s*(.*?)\s*</title>", open(full, encoding="utf-8").read(), re.S)
            label = (t.group(1).split("–")[0].split("|")[0].strip()[:40] if t else path)
            have.append((path, label))
    MIRRORED.clear()
    MIRRORED.update(p for p, _ in have)
    for path, _ in have:
        rf = raw_file(path)
        html = open(rf, encoding="utf-8").read()
        dest = os.path.join(OUT, out_file(path))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, "w", encoding="utf-8").write(transform(html, path))
        print(f"ok  {path}  ({os.path.getsize(dest)//1024} KB)")

    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    shutil.copy(os.path.join(ROOT, "threadmill-mobile.css"),
                os.path.join(OUT, "assets", "threadmill-mobile.css"))
    shutil.copy(os.path.join(ROOT, "threadmill-bb.js"),
                os.path.join(OUT, "assets", "threadmill-bb.js"))

    # Page list for the viewer.
    import json
    picker = [{"label": lab, "url": rel("index.html", out_file(p))}
              for p, lab in have if lab]
    open(os.path.join(OUT, "pages.js"), "w", encoding="utf-8").write(
        "window.TM_PAGES = " + json.dumps(picker, indent=1) + ";\n")
    open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    print("done")


if __name__ == "__main__":
    main()
