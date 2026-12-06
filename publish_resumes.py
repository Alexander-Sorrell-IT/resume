#!/usr/bin/env python3
"""Publish freshly generated resumes to every site.

build_master_resume.py (repo-dossier) writes four resumes. Three are public
and belong on the sites; the fourth, "All Repos", covers private repositories
and must never reach a website. This script moves the public three into the
resume repository, rebuilds the static site, syncs the Bastion Fold copy, and
refuses to publish anything that names an account outside OWNED_ACCOUNTS.

    python3 publish_resumes.py --from ~/Desktop/job-hunt/resumes/current
    python3 publish_resumes.py --telemetry <package-stats dir>   # refresh numbers only
    python3 publish_resumes.py --from <dir> --telemetry <dir> --no-push
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

import docx

ROOT = os.path.dirname(os.path.abspath(__file__))
BASTION = os.path.normpath(os.path.join(ROOT, "..", "bastion-fold"))
BASTION_DOWNLOADS = os.path.join(BASTION, "src", "assets", "downloads")
BASTION_RESUME = os.path.join(BASTION, "src", "resume.njk")
NAV_MARKER = '<nav class="tabs-header-nav no-print">'
BASTION_FOOTER_MARKER = '<div class="no-print" style="margin-top:36px'
DOCS_DIR = os.path.join(ROOT, "docs")
GITHUB_URL = "https://alexander-sorrell-it.github.io/resume/"
SITE_DIR = os.path.join(ROOT, "_site")

OWNED_ACCOUNTS = {"Alexander-Sorrell-IT", "matrixbuilderops"}

# Published on every site.
PUBLIC_RESUMES = [
    "Alexander Sorrell Resume — Public",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)",
    "Alexander Sorrell Resume — Public (matrixbuilderops)",
]

# Derived lens variants generated from the Public resume; published alongside the three scopes.
EXTRA_PUBLIC_RESUMES = [
    "Alexander Sorrell Resume — Creative",
    "Alexander Sorrell Resume — Engineer + Creative",
]

# Covers private repositories. Stays on disk, never published, never committed.
PRIVATE_RESUME = "Alexander Sorrell Resume — All Repos"

# Legacy underscore filenames the Bastion Fold site still carries.
BASTION_ALIASES = {
    "Alexander Sorrell Resume — Public": "Alexander_Sorrell_Resume_Public_All.docx",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)":
        "Alexander_Sorrell_Resume_Alexander_Sorrell_IT.docx",
    "Alexander Sorrell Resume — Public (matrixbuilderops)":
        "Alexander_Sorrell_Resume_matrixbuilderops.docx",
}

OWNER_RX = re.compile(r"github\.com/([A-Za-z0-9_-]+)")
NO_TALK_RX = re.compile(r"\b(?:tierva|vortex|omnicli|scan4me|oracle|basilisk|code[\s_-]*crusher|bastion[\s_-]*fold|signalcore)\b", re.I)
DOSSIER_JUNK_RX = re.compile(r"see your land|did not have|28 written up|EVERY REPOSITORY, WRITTEN FROM ITS DOSSIER", re.I)
RESUME_JARGON_RX = re.compile(r"1st-harmonic|arctan2|dual-sine|transition-LLR|exact-cardinality|16×48\s+lossy|AUC\s+0\.5029", re.I)
EARLY_PKG_COUNT_RX = re.compile(r"\b(?:\d+|five)\s+(?:published\s+)?(?:npm\s+|PyPI\s+|PyPI/npm\s+)?packages?\b", re.I)


def docx_text(path):
    """Every paragraph and table cell of a .docx, as one string."""
    document = docx.Document(path)
    parts = [p.text for p in document.paragraphs]
    parts += [c.text for t in document.tables for r in t.rows for c in r.cells]
    return "\n".join(parts)


def audit(path):
    """Return the GitHub owners named in a resume that are not ours."""
    owners = set(OWNER_RX.findall(docx_text(path)))
    return sorted(owners - OWNED_ACCOUNTS)


def run(cmd, cwd):
    subprocess.run(cmd, cwd=cwd, check=True)


def stage(source_dir):
    """Copy the three public resumes in, after checking each one."""
    staged = []
    for name in PUBLIC_RESUMES:
        for ext in (".docx", ".pdf"):
            src = os.path.join(source_dir, name + ext)
            if not os.path.exists(src):
                raise SystemExit(f"missing generated file: {src}")

        foreign = audit(os.path.join(source_dir, name + ".docx"))
        if foreign:
            raise SystemExit(
                f"refusing to publish {name}.docx: names accounts that are not "
                f"yours: {', '.join(foreign)}. Fix the generator's "
                f"_OUTSIDE_CONTRIBUTIONS step, not the .docx."
            )

        for ext in (".docx", ".pdf"):
            shutil.copy2(os.path.join(source_dir, name + ext),
                         os.path.join(ROOT, name + ext))
        staged.append(name)
        print(f"[stage] {name}")

    private = os.path.join(source_dir, PRIVATE_RESUME + ".docx")
    if os.path.exists(private):
        print(f"[skip ] {PRIVATE_RESUME} — private, never published")
    return staged


def refresh_telemetry(tool_dir):
    """Live package numbers into all four resumes (the private one stays local), then PDFs."""
    every = [os.path.join(ROOT, n + ".docx") for n in PUBLIC_RESUMES + [PRIVATE_RESUME]]
    run([sys.executable, "refresh_telemetry.py", "--tool", tool_dir, *every], ROOT)
    import build
    for path in every:
        build.convert_docx_to_pdf(path, ROOT)
    print("[pdf  ] regenerated all four PDFs")


BODY_START = "<!--RESUME-BODY-START-->"
BODY_END = "<!--RESUME-BODY-END-->"
SCRIPTS_START = "<!--SCRIPTS-START-->"
SCRIPTS_END = "<!--SCRIPTS-END-->"
LENS_CSS_START = "/* ---- Lens / role view switch ---- */"
LENS_CSS_END = "/* ---- end lens ---- */"
BASTION_CSS = os.path.join(BASTION, "src", "style.css")


def sync_lens_css():
    """Keep the lens/role switch styles in the Bastion stylesheet identical to the resume's."""
    css = open(os.path.join(ROOT, "style.css"), encoding="utf-8").read()
    block = css[css.index(LENS_CSS_START):css.index(LENS_CSS_END) + len(LENS_CSS_END)]
    target = open(BASTION_CSS, encoding="utf-8").read()
    if LENS_CSS_START in target:
        target = target[:target.index(LENS_CSS_START)] + block + target[target.index(LENS_CSS_END) + len(LENS_CSS_END):]
    else:
        target = target.rstrip("\n") + "\n\n" + block + "\n"
    with open(BASTION_CSS, "w", encoding="utf-8") as handle:
        handle.write(target)
    print("[sync ] lens styles copied into the Bastion stylesheet")


def regenerate_nested_resume():
    """Rebuild the Bastion Fold copy of the resume page from the fresh build.

    The page is the Bastion header and back-links around the resume site's own
    body (lens switch, tabs, sheets) and scripts, with paths pointed at the
    Bastion asset folder. The standalone sites never link to Bastion Fold; the
    back-navigation exists only here.
    """
    page = open(BASTION_RESUME, encoding="utf-8").read()
    site = open(os.path.join(SITE_DIR, "index.html"), encoding="utf-8").read()
    for marker in (BODY_START, BODY_END, SCRIPTS_START, SCRIPTS_END):
        if site.count(marker) != 1:
            raise SystemExit(f"expected one {marker!r} in the built site")
    if page.count(BASTION_FOOTER_MARKER) != 1:
        raise SystemExit(f"expected one {BASTION_FOOTER_MARKER!r} marker in {BASTION_RESUME}")
    body = site[site.index(BODY_START):site.index(BODY_END) + len(BODY_END)] + "\n"
    body = body.replace('href="downloads/', 'href="/assets/downloads/').replace('src="assets/', 'src="/assets/')
    scripts = site[site.index(SCRIPTS_START):site.index(SCRIPTS_END) + len(SCRIPTS_END)]
    # first run: the page predates the markers, so cut at the tabs nav instead
    cut = BODY_START if BODY_START in page else NAV_MARKER
    prefix = page[:page.index(cut)]
    foot_end = page.index(SCRIPTS_START) if SCRIPTS_START in page else page.rindex("<script>")
    footer = page[page.index(BASTION_FOOTER_MARKER):foot_end]
    with open(BASTION_RESUME, "w", encoding="utf-8") as handle:
        handle.write(prefix + body + "\n" + footer + scripts + "\n")
    print("[sync ] Bastion Fold nested resume page regenerated")


RESUMES_ALIASES = {
    "Alexander Sorrell Resume — Public": "Alexander_Sorrell_Resume_Public_All.docx",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)": "Alexander_Sorrell_Resume_Alexander_Sorrell_IT.docx",
    "Alexander Sorrell Resume — Public (matrixbuilderops)": "Alexander_Sorrell_Resume_matrixbuilderops.docx",
    PRIVATE_RESUME: "Alexander_Sorrell_Resume_All_Repos.docx",  # gitignored; local only
}


def sync_resumes_folder():
    """Keep the resumes/ copies identical to the root resumes."""
    for name, alias in RESUMES_ALIASES.items():
        shutil.copy2(os.path.join(ROOT, name + ".docx"), os.path.join(ROOT, "resumes", alias))
    print("[sync ] resumes/ copies")


RESUME_FOLDER = os.path.normpath(os.path.join(ROOT, "..", "Alexander Sorrell Resumes"))


def sync_resume_folder():
    """Local folder holding all resumes (public + lens variants + per-role + private), DOCX and PDF. Never in git, never published."""
    os.makedirs(RESUME_FOLDER, exist_ok=True)
    for name in PUBLIC_RESUMES + EXTRA_PUBLIC_RESUMES + [PRIVATE_RESUME]:
        for ext in (".docx", ".pdf"):
            src = os.path.join(ROOT, name + ext)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(RESUME_FOLDER, name + ext))
    roles_src = os.path.join(ROOT, "roles_resumes")
    if os.path.isdir(roles_src):
        roles_dst = os.path.join(RESUME_FOLDER, "By Role")
        shutil.rmtree(roles_dst, ignore_errors=True)
        os.makedirs(roles_dst, exist_ok=True)
        for fname in os.listdir(roles_src):
            if fname.endswith((".docx", ".pdf")):
                shutil.copy2(os.path.join(roles_src, fname), os.path.join(roles_dst, fname))
    print(f"[sync ] {RESUME_FOLDER}")


def sync_bastion():
    if not os.path.isdir(BASTION_DOWNLOADS):
        print(f"[warn ] no Bastion Fold checkout at {BASTION}; skipping")
        return False
    for name in PUBLIC_RESUMES + EXTRA_PUBLIC_RESUMES:
        for ext in (".docx", ".pdf"):
            shutil.copy2(os.path.join(ROOT, name + ext),
                         os.path.join(BASTION_DOWNLOADS, name + ext))
        if name in BASTION_ALIASES:
            shutil.copy2(os.path.join(ROOT, name + ".docx"),
                         os.path.join(BASTION_DOWNLOADS, BASTION_ALIASES[name]))
    roles_src = os.path.join(SITE_DIR, "downloads", "roles")
    if os.path.isdir(roles_src):
        roles_dst = os.path.join(BASTION_DOWNLOADS, "roles")
        shutil.rmtree(roles_dst, ignore_errors=True)
        shutil.copytree(roles_src, roles_dst)
    shutil.copy2(os.path.join(ROOT, "assets", "starreckon-qr.png"),  # the header QR the nested page shows
                 os.path.join(BASTION, "src", "assets", "starreckon-qr.png"))
    print("[sync ] Bastion Fold downloads (incl. per-role PDFs/DOCXs) and header QR")
    return True


def verify_published():
    """Nothing served anywhere may name an outside account, a no-talk project, or the private file."""
    for base in (SITE_DIR, DOCS_DIR, BASTION_DOWNLOADS):
        if not os.path.isdir(base):
            continue
        for folder, _, files in os.walk(base):
            for name in files:
                fpath = os.path.join(folder, name)
                if PRIVATE_RESUME in name:
                    raise SystemExit(f"private resume reached a published folder: {fpath}")
                if name.endswith(".docx"):
                    txt = docx_text(fpath)
                    foreign = sorted(set(OWNER_RX.findall(txt)) - OWNED_ACCOUNTS)
                    if foreign:
                        raise SystemExit(f"{fpath} names outside accounts: {', '.join(foreign)}")
                    banned = sorted({m.group(0).lower() for m in NO_TALK_RX.finditer(txt)})
                    if banned:
                        raise SystemExit(f"{fpath} names no-talk project(s): {', '.join(banned)}")
                    junk = sorted({m.group(0) for m in DOSSIER_JUNK_RX.finditer(txt)})
                    if junk:
                        raise SystemExit(f"{fpath} has stale dossier fragment(s): {', '.join(junk)}")
                    jargon = sorted({m.group(0) for m in RESUME_JARGON_RX.finditer(txt)})
                    if jargon:
                        raise SystemExit(f"{fpath} has dense lab-note jargon belonging in Red-Teaming & Audits: {', '.join(jargon)}")
                    above_bottom = txt.split("SHIPPED TOOLING")[0]
                    early_pkg = sorted({m.group(0) for m in EARLY_PKG_COUNT_RX.finditer(above_bottom)})
                    if early_pkg:
                        raise SystemExit(f"{fpath} repeats package count outside bottom section: {', '.join(early_pkg)}")
                    if "Alexander-Sorrell-IT" in name and "touchstone" in txt.lower():
                        raise SystemExit(f"{fpath} must not include matrixbuilderops private repo touchstone")
                elif name.endswith(".html"):
                    txt = open(fpath, encoding="utf-8").read()
                    banned = sorted({m.group(0).lower() for m in NO_TALK_RX.finditer(txt)})
                    if banned:
                        raise SystemExit(f"{fpath} names no-talk project(s): {', '.join(banned)}")
                    junk = sorted({m.group(0) for m in DOSSIER_JUNK_RX.finditer(txt)})
                    if junk:
                        raise SystemExit(f"{fpath} has stale dossier fragment(s): {', '.join(junk)}")
    if os.path.exists(BASTION_RESUME):
        txt = open(BASTION_RESUME, encoding="utf-8").read()
        if BODY_START in txt and BODY_END in txt:
            txt = txt[txt.index(BODY_START):txt.index(BODY_END)]
        banned = sorted({m.group(0).lower() for m in NO_TALK_RX.finditer(txt)})
        if banned:
            raise SystemExit(f"{BASTION_RESUME} names no-talk/company term(s): {', '.join(banned)}")
    print("[check] no outside accounts, no no-talk/company terms, no private resume in any published folder")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="source",
                        help="folder build_master_resume.py wrote the resumes to")
    parser.add_argument("--telemetry", metavar="DIR",
                        help="package-stats folder; refresh live package numbers before building")
    parser.add_argument("--sync-only", action="store_true",
                        help="rebuild and sync all three sites from the current repo resumes")
    parser.add_argument("--no-push", action="store_true",
                        help="stage and build, but do not commit or push")
    args = parser.parse_args()

    if not args.source and not args.telemetry and not args.sync_only:
        raise SystemExit("nothing to do: give --from, --telemetry, or --sync-only")
    if args.source:
        source_dir = os.path.expanduser(args.source)
        if not os.path.isdir(source_dir):
            raise SystemExit(f"no such folder: {source_dir}")
        stage(source_dir)
    if args.telemetry:
        refresh_telemetry(os.path.expanduser(args.telemetry))
    if args.source or args.telemetry:
        run([sys.executable, "generate_lens_resumes.py"], ROOT)

    sync_resumes_folder()
    prod_env = {**os.environ, "CI": "1"}
    subprocess.run([sys.executable, "build.py"], cwd=ROOT, check=True, env=prod_env)
    # github.io copy: same build, but its canonical / og:url must be the github.io address
    # (the Cloudflare .dev address is not accepted by LinkedIn).
    shutil.rmtree(DOCS_DIR, ignore_errors=True)
    subprocess.run([sys.executable, "build.py"], cwd=ROOT, check=True,
                   env={**prod_env, "SITE_OUT": DOCS_DIR, "SITE_URL": GITHUB_URL})
    open(os.path.join(DOCS_DIR, ".nojekyll"), "a").close()
    print("[build] site rebuilt and docs/ synced")

    have_bastion = sync_bastion()
    if have_bastion:
        sync_lens_css()
        regenerate_nested_resume()
        run(["npm", "run", "build"], BASTION)

    verify_published()
    run([sys.executable, "verify_sync.py"], ROOT)
    sync_resume_folder()

    if args.no_push:
        print("[done ] staged only (--no-push)")
        return

    message = "Publish regenerated resumes\n\nGenerated by repo-dossier; published by publish_resumes.py."
    for repo, remotes in ((ROOT, ["origin", "personal"]), (BASTION, ["origin"])):
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode == 0:
            print(f"[push ] {os.path.basename(repo)}: nothing changed")
            continue
        run(["git", "commit", "-q", "-m", message], repo)
        for remote in remotes:
            run(["git", "push", remote, "main"], repo)
        print(f"[push ] {os.path.basename(repo)}: pushed to {', '.join(remotes)}")


if __name__ == "__main__":
    main()
