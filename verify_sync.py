#!/usr/bin/env python3
"""SHA-256 sync check: the résumé on pages.dev, github.io and the Bastion Fold nested
page must be the same content. Compares the résumé body + scripts (between the build
markers) after normalizing host names and asset paths, the shared résumé
styles, plus all 5 base and 3 compressed PDF/DOCX sets, all verified per-role PDF/DOCX sets, and the 3 legacy Bastion alias DOCXs.

    python3 verify_sync.py            # local files: _site, docs, ../bastion-fold/src/resume.njk
    python3 verify_sync.py --live     # the three live URLs (fetched concurrently)
Exits non-zero on any mismatch.
"""
import argparse, concurrent.futures, hashlib, os, re, socket, sys, time, urllib.parse, urllib.request
from compressed_content import COMPRESSED_DOC_STEMS
from lens_content import ROLES, prebuilt_role_variants

ROOT = os.path.dirname(os.path.abspath(__file__))
PAGES = "https://alexander-sorrell-resume.pages.dev/"
GITHUB = "https://alexander-sorrell-it.github.io/resume/"
BASTION = "https://www.bastion-fold-site.workers.dev/get-to-know-us/resume/"
BASTION_ASSETS = "https://www.bastion-fold-site.workers.dev/assets/downloads/"

PUBLIC_FILES = [
    "Alexander Sorrell Resume — Engineer",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)",
    "Alexander Sorrell Resume — Public (matrixbuilderops)",
    "Alexander Sorrell Resume — Creative",
    "Alexander Sorrell Resume — Engineer + Creative",
    *COMPRESSED_DOC_STEMS.values(),
]
SHARED_CSS = (("/* Top Navigation */", "/* Site Footer */"),
              ("/* ---- Lens / role view switch ---- */", "/* ---- end lens ---- */"))
ALIASES = {
    "Alexander Sorrell Resume — Engineer": "Alexander_Sorrell_Resume_Public_All",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)": "Alexander_Sorrell_Resume_Alexander_Sorrell_IT",
    "Alexander Sorrell Resume — Public (matrixbuilderops)": "Alexander_Sorrell_Resume_matrixbuilderops",
}
MARKS = (("<!--RESUME-BODY-START-->", "<!--RESUME-BODY-END-->"), ("<!--SCRIPTS-START-->", "<!--SCRIPTS-END-->"))


def sha(b): return hashlib.sha256(b).hexdigest()


def fetch(url):
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?=&%"), headers={"User-Agent": "sync-check"})
    return urllib.request.urlopen(req, timeout=30).read()


def core(html):
    out = ""
    for a, b in MARKS:
        if html.count(a) != 1 or html.count(b) != 1:
            return None
        out += html[html.index(a):html.index(b) + len(b)]
    out = out.replace("/assets/downloads/", "downloads/").replace('"/assets/', '"assets/')
    for h in ("alexander-sorrell-resume.pages.dev", "alexander-sorrell-it.github.io/resume"):
        out = out.replace(h, "HOST")
    for long, short in ALIASES.items():
        out = out.replace(short, long)
    return re.sub(r"\s+", " ", out)


def check_css(sheets):
    """The shared style blocks must be present and identical in every stylesheet."""
    hashes = {}
    for name, css in sheets.items():
        if isinstance(css, Exception):
            print(f"[FAIL] {name} style.css: {css}"); return False
        css = css.decode("utf-8")
        if any(css.count(a) != 1 or css.count(b) != 1 for a, b in SHARED_CSS):
            print(f"[FAIL] {name} style.css: shared style markers missing"); return False
        hashes[name] = sha("".join(css[css.index(a):css.index(b)] for a, b in SHARED_CSS).encode("utf-8"))
        print(f"[style] {name:10} {hashes[name][:16]}")
    if len(set(hashes.values())) > 1:
        print("[FAIL] résumé styles differ"); return False
    return True


# contact page, and every file of the 3D and Flat sites when they are switched on
EXTRA = ["contact.html"] + sorted(
    os.path.relpath(os.path.join(d, f), os.path.join(ROOT, "_site"))
    for part in ("explore", "flat") for d, _, files in os.walk(os.path.join(ROOT, "_site", part)) for f in files)


def same_extra(rel, got):
    """The same bytes on all three sites?"""
    bad = {k: str(v) for k, v in got.items() if isinstance(v, Exception)}
    same = not bad and len({sha(v.replace(b'href="/assets/downloads/', b'href="../../downloads/').replace(b'data-files="/assets/downloads/', b'data-files="../downloads/')) for v in got.values()}) == 1
    if not same:
        print(f"[FAIL] {rel} {bad or 'differs'}")
    return same


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--live", action="store_true")
    live = ap.parse_args().live

    # Every downloadable relative path under downloads/
    rel_downloads = []
    for base in PUBLIC_FILES:
        for ext in (".pdf", ".docx"):
            rel_downloads.append(base + ext)
    for slug, lens, stem in prebuilt_role_variants(ROLES):
        for ext in (".pdf", ".docx"):
            rel_downloads.append("roles/" + stem + ext)

    ok = True
    if live:
        # Force IPv4 + HTTP keep-alive session (avoids IPv6 / TLS handshake stalls)
        orig_gai = socket.getaddrinfo
        socket.getaddrinfo = lambda h, p, f=0, t=0, pr=0, fl=0: orig_gai(h, p, socket.AF_INET, t, pr, fl)
        try:
            import requests
            sess = requests.Session()
            sess.headers.update({"User-Agent": "sync-check"})
            def fetch_one(url):
                for attempt in range(4):
                    try:
                        r = sess.get(url, timeout=20)
                        r.raise_for_status()
                        return r.content
                    except Exception as e:
                        if attempt == 3:
                            return e
                        time.sleep(1.2)
        except ImportError:
            def fetch_one(url):
                for attempt in range(4):
                    try:
                        req = urllib.request.Request(url, headers={"User-Agent": "sync-check"})
                        return urllib.request.urlopen(req, timeout=25).read()
                    except Exception as e:
                        if attempt == 3:
                            return e
                        time.sleep(1.2)

        tasks = {
            "page:pages.dev": PAGES,
            "page:github.io": GITHUB,
            "page:bastion": BASTION,
            "css:pages.dev": PAGES + "style.css",
            "css:github.io": GITHUB + "style.css",
            "css:bastion": urllib.parse.urljoin(BASTION, "/style.css"),
        }
        for rel in rel_downloads:
            enc = urllib.parse.quote(rel, safe="/")
            tasks[f"dl:pages.dev:{rel}"] = PAGES + "downloads/" + enc
            tasks[f"dl:github.io:{rel}"] = GITHUB + "downloads/" + enc
            tasks[f"dl:bastion:{rel}"] = BASTION_ASSETS + enc
        for rel in EXTRA:
            for site, base in (("pages.dev", PAGES), ("github.io", GITHUB), ("bastion", BASTION)):
                tasks[f"extra:{site}:{rel}"] = base + rel.replace("index.html", "")
        for long, short in ALIASES.items():
            tasks[f"alias:{short}"] = BASTION_ASSETS + urllib.parse.quote(short + ".docx")

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            fetched = dict(ex.map(lambda kv: (kv[0], fetch_one(kv[1])), tasks.items()))
        ok &= check_css({n: fetched[f"css:{n}"] for n in ("pages.dev", "github.io", "bastion")})

        hashes = {}
        for name in ("pages.dev", "github.io", "bastion"):
            raw = fetched[f"page:{name}"]
            if isinstance(raw, Exception):
                print(f"[FAIL] {name}: {raw}"); ok = False; continue
            c = core(raw.decode("utf-8"))
            if c is None:
                print(f"[FAIL] {name}: build markers missing"); ok = False; continue
            hashes[name] = sha(c.encode("utf-8"))
            print(f"[page ] {name:10} {hashes[name][:16]}")
        if len(set(hashes.values())) > 1:
            print("[FAIL] résumé page content differs"); ok = False

        for rel in EXTRA:
            got = {site: fetched[f"extra:{site}:{rel}"] for site in ("pages.dev", "github.io", "bastion")}
            ok &= same_extra(rel, got)

        dl_ok = 0
        for rel in rel_downloads:
            got = {}
            for site in ("pages.dev", "github.io", "bastion"):
                raw = fetched[f"dl:{site}:{rel}"]
                got[site] = f"ERR:{raw}" if isinstance(raw, Exception) else sha(raw)
            same = len(set(got.values())) == 1 and not next(iter(got.values())).startswith("ERR:")
            if same:
                dl_ok += 1
            else:
                print(f"[FAIL] {rel}  " + str({k: v[:18] for k, v in got.items()}))
            ok &= same
        print(f"[{'ok  ' if dl_ok == len(rel_downloads) else 'FAIL'}] {dl_ok}/{len(rel_downloads)} PDF & DOCX downloads match across all 3 sites")

        for long, short in ALIASES.items():
            a = fetched[f"dl:bastion:{long}.docx"]
            b = fetched[f"alias:{short}"]
            same = (not isinstance(a, Exception)) and (not isinstance(b, Exception)) and sha(a) == sha(b)
            if not same:
                print(f"[FAIL] bastion legacy alias {short}.docx")
            ok &= same
        print(f"[{'ok  ' if ok else 'FAIL'}] 3 legacy Bastion aliases verified")
    else:
        rd = lambda p: open(p, encoding="utf-8").read()
        ok &= check_css({n: open(os.path.join(ROOT, *p), "rb").read() for n, p in (
            ("pages.dev", ("_site", "style.css")), ("github.io", ("docs", "style.css")),
            ("bastion", ("..", "bastion-fold", "src", "style.css")))})
        pages = rd(os.path.join(ROOT, "_site", "index.html"))
        github = rd(os.path.join(ROOT, "docs", "index.html"))
        bastion = rd(os.path.join(ROOT, "..", "bastion-fold", "src", "resume.njk"))
        hashes = {}
        for name, html in (("pages.dev", pages), ("github.io", github), ("bastion", bastion)):
            c = core(html)
            if c is None:
                print(f"[FAIL] {name}: build markers missing"); ok = False; continue
            hashes[name] = sha(c.encode("utf-8"))
            print(f"[page ] {name:10} {hashes[name][:16]}")
        if len(set(hashes.values())) > 1:
            print("[FAIL] résumé page content differs"); ok = False

        for rel in EXTRA:
            got = {}
            for site, base in (("pages.dev", "_site"), ("github.io", "docs"), ("bastion", os.path.join("..", "bastion-fold", "resume-extra"))):
                path = os.path.join(ROOT, base, rel)
                got[site] = open(path, "rb").read() if os.path.exists(path) else FileNotFoundError(path)
            ok &= same_extra(rel, got)

        dl_ok = 0
        for rel in rel_downloads:
            paths = {
                "pages.dev": os.path.join(ROOT, "_site", "downloads", rel),
                "github.io": os.path.join(ROOT, "docs", "downloads", rel),
                "bastion": os.path.join(ROOT, "..", "bastion-fold", "src", "assets", "downloads", rel),
            }
            got = {k: sha(open(p, "rb").read()) if os.path.exists(p) else "MISSING" for k, p in paths.items()}
            same = len(set(got.values())) == 1 and not next(iter(got.values())).startswith("MISSING")
            if same:
                dl_ok += 1
            else:
                print(f"[FAIL] {rel}  " + str({k: v[:12] for k, v in got.items()}))
            ok &= same
        print(f"[{'ok  ' if dl_ok == len(rel_downloads) else 'FAIL'}] {dl_ok}/{len(rel_downloads)} PDF & DOCX downloads match across all 3 sites")

        for long, short in ALIASES.items():
            d = os.path.join(ROOT, "..", "bastion-fold", "src", "assets", "downloads")
            same = sha(open(os.path.join(d, long + ".docx"), "rb").read()) == sha(open(os.path.join(d, short + ".docx"), "rb").read())
            if not same:
                print(f"[FAIL] bastion legacy alias {short}.docx")
            ok &= same
        print(f"[{'ok  ' if ok else 'FAIL'}] 3 legacy Bastion aliases verified")

    print("IN SYNC" if ok else "OUT OF SYNC")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
