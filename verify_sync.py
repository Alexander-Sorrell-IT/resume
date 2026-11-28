#!/usr/bin/env python3
"""SHA-256 sync check: the résumé on pages.dev, github.io and the Bastion Fold nested
page must be the same content. Compares the résumé body + scripts (between the build
markers) after normalizing host names and asset paths, plus all 5 public PDF/DOCX sets
and the 3 legacy Bastion alias DOCXs.

    python3 verify_sync.py            # local files: _site, docs, ../bastion-fold/src/resume.njk
    python3 verify_sync.py --live     # the three live URLs
Exits non-zero on any mismatch.
"""
import argparse, hashlib, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
PAGES = "https://alexander-sorrell-resume.pages.dev/"
GITHUB = "https://alexander-sorrell-it.github.io/resume/"
BASTION = "https://www.bastion-fold-site.workers.dev/get-to-know-us/resume/"
BASTION_ASSETS = "https://www.bastion-fold-site.workers.dev/assets/downloads/"

PUBLIC_FILES = [
    "Alexander Sorrell Resume — Public",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)",
    "Alexander Sorrell Resume — Public (matrixbuilderops)",
    "Alexander Sorrell Resume — Creative",
    "Alexander Sorrell Resume — Engineer + Creative",
]
ALIASES = {  # Bastion still serves legacy underscore names for the 3 Engineer scopes
    "Alexander Sorrell Resume — Public": "Alexander_Sorrell_Resume_Public_All",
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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--live", action="store_true")
    live = ap.parse_args().live
    rd = lambda p: open(p, encoding="utf-8").read()
    if live:
        pages = fetch(PAGES).decode(); github = fetch(GITHUB).decode(); bastion = fetch(BASTION).decode()
    else:
        pages = rd(os.path.join(ROOT, "_site", "index.html")); github = rd(os.path.join(ROOT, "docs", "index.html"))
        bastion = rd(os.path.join(ROOT, "..", "bastion-fold", "src", "resume.njk"))
    ok = True
    hashes = {}
    for name, html in (("pages.dev", pages), ("github.io", github), ("bastion", bastion)):
        c = core(html)
        if c is None:
            print(f"[FAIL] {name}: build markers missing (not yet republished)"); ok = False; continue
        hashes[name] = sha(c.encode()); print(f"[page ] {name:10} {hashes[name][:16]}")
    if len(set(hashes.values())) > 1: print("[FAIL] résumé page content differs"); ok = False
    for long in PUBLIC_FILES:
        for ext in (".pdf", ".docx"):
            if live:
                srcs = {"pages.dev": PAGES + "downloads/" + long + ext, "github.io": GITHUB + "downloads/" + long + ext,
                        "bastion": BASTION_ASSETS + long + ext}
                got = {}
                for k, u in srcs.items():
                    try: got[k] = sha(fetch(u))
                    except Exception as e: got[k] = f"ERR {e}"
            else:
                paths = {"pages.dev": os.path.join(ROOT, "_site", "downloads", long + ext),
                         "github.io": os.path.join(ROOT, "docs", "downloads", long + ext),
                         "bastion": os.path.join(ROOT, "..", "bastion-fold", "src", "assets", "downloads", long + ext)}
                got = {k: sha(open(p, "rb").read()) if os.path.exists(p) else "MISSING" for k, p in paths.items()}
            same = len(set(got.values())) == 1 and not next(iter(got.values())).startswith(("ERR", "MISSING"))
            print(f"[{'ok  ' if same else 'FAIL'}] {long + ext}  " + ("" if same else str({k: v[:12] for k, v in got.items()})))
            ok &= same
    for long, short in ALIASES.items():
        if live:
            same = sha(fetch(BASTION_ASSETS + long + ".docx")) == sha(fetch(BASTION_ASSETS + short + ".docx"))
        else:
            d = os.path.join(ROOT, "..", "bastion-fold", "src", "assets", "downloads")
            same = sha(open(os.path.join(d, long + ".docx"), "rb").read()) == sha(open(os.path.join(d, short + ".docx"), "rb").read())
        print(f"[{'ok  ' if same else 'FAIL'}] bastion legacy alias {short}.docx"); ok &= same
    print("IN SYNC" if ok else "OUT OF SYNC"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
