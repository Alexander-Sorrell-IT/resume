#!/usr/bin/env python3
"""Count Alexander's real public work on GitHub and write repo_snapshot.json.

Left out: forks, second copies of the same project (EXCLUDE), one-line make.fun entries,
libraries by other people, generated files, and any file already counted in another repo.
A line of code is a non-blank line in a source file. Private repos add totals only; no private
name is ever written to the snapshot. The site reads the same exclusion
rules from the snapshot, so its live repo count follows this one.

    python3 repo_count.py            # downloads every counted repo to a temp folder first
    python3 repo_count.py --dir D    # D holds owner_repo folders already downloaded
"""

import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import docx

ROOT = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = os.path.join(ROOT, "repo_snapshot.json")
PRIVATE_RULES = os.path.join(ROOT, "private_repo_rules.local.json")  # names private repos: never commit
OWNERS = ("Alexander-Sorrell-IT", "matrixbuilderops")
EXCLUDE = [  # same project under a second name or account
    "Alexander-Sorrell-IT/models4me-cli", "Alexander-Sorrell-IT/starreckon-core",
    "Alexander-Sorrell-IT/robotruth-core", "Alexander-Sorrell-IT/fleetcode",
    "Alexander-Sorrell-IT/cad-fea-pipeline", "Alexander-Sorrell-IT/matrixbuilderops",
]
EXCLUDE_PREFIX = "makefun-"
KEEP = ["makefun-token-radar"]
CODE = set(".py .js .mjs .cjs .ts .tsx .jsx .sh .html .css .sol .rs .go .c .h .cpp .lean .sql".split())
NOT_OURS = re.compile(
    r"(^|/)(node_modules|vendor|vendored|third_party|dist|build|out|_site|coverage|site-packages|venv|\.venv"
    r"|splunklib|forge-std|openzeppelin[^/]*|fixtures?|corpus|transcripts?|snapshots?)(/|$)"
    r"|\.min\.(js|css)$|\.bundle\.", re.I)
OLD_COPY = re.compile(r"(^|/)(old|og|archived?|backups?|version_\d+)(/|$)|backup|broken|_old\b", re.I)  # earlier versions kept in private repos
GENERATED = {"Alexander-Sorrell-IT/resume": re.compile(r"^docs/")}  # built by build.py
LANGUAGE = {".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript",
            ".tsx": "TypeScript", ".sh": "Shell", ".html": "HTML", ".css": "CSS", ".sol": "Solidity", ".rs": "Rust", ".go": "Go", ".c": "C",
            ".h": "C", ".cpp": "C++", ".lean": "Lean", ".sql": "SQL"}
TESTS = re.compile(r"^\s*(?:async )?def test_|\b(?:it|test)(?:\.\w+)?\(\s*['\"`]|^\s*function test\w*\(", re.M)


def run(*cmd, env=None):
    """Run a command and return its output, failing loudly."""
    return subprocess.run(cmd, check=True, capture_output=True, env=env).stdout.decode("utf-8", "replace")


def counted(repo):
    """Is this GitHub repo one of the real projects?"""
    name = repo["name"]
    return (not repo["fork"] and repo["full_name"] not in EXCLUDE
            and (name in KEEP or not name.startswith(EXCLUDE_PREFIX)))


def commits(full_name):
    """Commit days on the default branch, one entry per commit, leaving out the Pendo bot."""
    out = run("gh", "api", "--paginate", f"repos/{full_name}/commits?per_page=100", "-q",
              '.[]|select(.commit.author.name|test("novus";"i")|not)|.commit.author.date[:10]')
    return out.split()


def measure(folder, repos):
    """Return total code lines and named tests, counting identical files once."""
    seen, lines, tests, per_repo, langs = set(), 0, 0, collections.Counter(), collections.Counter()
    for repo in repos:
        path = os.path.join(folder, repo.replace("/", "_"))
        for name in run("git", "-C", path, "ls-files", "-z").split("\0"):
            full = os.path.join(path, name)
            if (os.path.splitext(name)[1].lower() not in CODE or NOT_OURS.search(name) or not os.path.isfile(full)
                    or os.path.islink(full) or (repo in GENERATED and GENERATED[repo].search(name))):
                continue
            with open(full, "rb") as handle:
                raw = handle.read()
            digest = hashlib.sha256(raw).digest()
            if digest in seen:
                continue
            seen.add(digest)
            text = raw.decode("utf-8", "replace")
            count = sum(1 for line in text.split("\n") if line.strip())
            if count and len(text) / count > 400:  # packed data or a bundle, not written by hand
                continue
            lines += count
            per_repo[repo] += count
            langs[LANGUAGE[os.path.splitext(name)[1].lower()]] += count
            tests += len(TESTS.findall(text))
    return lines, tests, per_repo, langs


def private_repos():
    """Every private repo the two accounts own (no forks), as {full name: created date}."""
    found = {}
    for owner in OWNERS:
        rows = run("gh", "api", "--paginate", "user/repos?per_page=100&affiliation=owner&visibility=private",
                   "-q", ".[]|select(.fork|not)|[.full_name,.created_at[:10]]|@tsv", env=login(owner))
        found.update(line.split("\t") for line in rows.splitlines())
    return found


def login(owner):
    """Environment that uses this owner's saved gh login without switching the active one."""
    token = run("gh", "auth", "token", "-u", owner).strip()
    return {**os.environ, "GH_TOKEN": token, "GIT_TERMINAL_PROMPT": "0"}


def fetch_private(folder, repo):
    """Download a private repo's files, leaving out anything over 600 KB (data, not hand-written code)."""
    path = os.path.join(folder, repo.replace("/", "_"))
    if not os.path.isdir(path):
        run("git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential", "clone", "-q", "--depth", "1",
            "--no-checkout", "--filter=blob:limit=600k", f"https://github.com/{repo}.git", path, env=login(repo.split("/")[0]))
    return path


def private_files(path):
    """Yield (blob id, name, bytes) for every downloaded file at HEAD."""
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1"}
    if not run("git", "-C", path, "ls-remote", "--heads", ".").strip() and not os.path.exists(os.path.join(path, ".git", "packed-refs")):
        return
    missing = {x[1:] for x in run("git", "-C", path, "rev-list", "--objects", "--missing=print", "HEAD", env=env).split("\n") if x[:1] == "?"}
    files = []
    for entry in run("git", "-C", path, "ls-tree", "-r", "-z", "HEAD", env=env).split("\0"):
        if entry:
            meta, name = entry.split("\t", 1)
            mode, kind, blob = meta.split()
            if kind == "blob" and mode != "120000":
                files.append((blob, name))
    have = [f for f in files if f[0] not in missing]
    data = subprocess.run(["git", "-C", path, "cat-file", "--batch"], input="".join(b + "\n" for b, _ in have).encode(),
                          check=True, capture_output=True, env=env).stdout
    at = 0
    for blob, name in have:
        end = data.index(b"\n", at)
        size = int(data[at:end].split()[2])
        yield blob, name, data[end + 1:end + 1 + size]
        at = end + 2 + size


def measure_private(folder, private, public_folder, public):
    """Code lines and repo count that the private repos add on top of the public ones.

    A file that matches one already counted adds nothing. A changed version of a file already
    counted (same file name) adds only the lines that are new.
    """
    with open(PRIVATE_RULES, encoding="utf-8") as handle:
        rules = json.load(handle)
    seen, known, names = set(), collections.defaultdict(set), {r.split("/")[1].lower() for r in public}
    for repo in public:
        path = os.path.join(public_folder, repo.replace("/", "_"))
        for name in run("git", "-C", path, "ls-files", "-z").split("\0"):
            full = os.path.join(path, name)
            if os.path.splitext(name)[1].lower() in CODE and os.path.isfile(full) and not os.path.islink(full):
                with open(full, "rb") as handle:
                    raw = handle.read()
                seen.add(hashlib.sha256(raw).digest())
                known[os.path.basename(name)].update(x.strip() for x in raw.split(b"\n"))
    lines, counted_repos, report = 0, 0, []
    for repo in sorted(private):
        total = code = new = added = 0
        only = rules["only"].get(repo)
        for _, name, raw in private_files(os.path.join(folder, repo.replace("/", "_"))):
            total += 1
            top = name.split("/")[0] if "/" in name else "."
            if (repo in rules["not_mine"] or os.path.splitext(name)[1].lower() not in CODE or NOT_OURS.search(name)
                    or OLD_COPY.search(name) or name.startswith(tuple(rules["skip"].get(repo, ()))) or (only and top not in only)):
                continue
            code += 1
            digest = hashlib.sha256(raw).digest()
            if digest in seen:
                continue
            seen.add(digest)
            new += 1
            rows = [x.strip() for x in raw.split(b"\n") if x.strip()]
            if not rows or len(raw) / len(rows) > 400:
                continue
            before = known[os.path.basename(name)]
            added += sum(1 for x in rows if x not in before)
            before.update(rows)
        copy = repo.split("/")[1].lower() in names or (code and new <= code * 0.05)
        real = total > 1 and not copy and repo not in rules["not_mine"]
        names.add(repo.split("/")[1].lower())
        lines += added
        counted_repos += real
        report.append((added, repo, total, "counted" if real else "copy" if copy else "not mine/empty"))
    return lines, counted_repos, report


def restamp(text, old, new):
    """Swap one scope's saved totals for the new ones wherever they are written out."""
    for pattern, key in ((r"\b{}(?= public (?:repo|\"\n)| repos\b)", "repos"), (r"(?<=\(){}(?= repositories)", "repos"),
                         (r"\b{}(?=`? lines|</strong><span>Lines)", "lines"), (r"\b{}(?=`? (?:[Nn]amed )?[Tt]est)", "tests"),
                         (r"\b{}(?=`? commits on)", "commits"), (r"(?<=[ `]){}(?=`? active days)", "active_days")):
        text = re.sub(pattern.format(re.escape(f"{old[key]:,}")), f"{new[key]:,}", text)
    return re.sub(r"(active days, \d{4}-\d\d-\d\d → )\d{4}-\d\d-\d\d", rf"\g<1>{new['counted']}", text)


def restamp_synthesis(work):
    """Rewrite the totals table on the Synthesis tab."""
    path = os.path.join(ROOT, "synthesis", "06_Idea_to_Artifact_Throughput.md")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    for label, value in (("Public repositories", f"{work['repos']} since May 2026"), ("Lines written", f"{work['lines']:,}"),
                         ("Named tests", f"{work['tests']:,}"), ("Commits", f"{work['commits']:,}"), ("Active days", str(work["active_days"]))):
        text, hits = re.subn(rf"(?m)^(\| *{label} *\| *)[^|]*?( *\|)", rf"\g<1>{value}\g<2>", text)
        if hits != 1:
            raise SystemExit(f"{path}: expected one '{label}' row, found {hits}")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def restamp_all(old, new):
    """Update the resume sources and the three base documents."""
    for name in ("build.py", "projects_catalog.py", "lens_content.py", "generate_lens_resumes.py", "lens.js",
                 *(os.path.join("redteam", f) for f in os.listdir(os.path.join(ROOT, "redteam")) if f.endswith(".md"))):
        path = os.path.join(ROOT, name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        changed = restamp(text, old["public"], new["public"])
        if changed != text:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(changed)
            print("[stamp]", name)
    for scope, name in (("public", "Engineer"), ("alexander-sorrell-it", "Public (Alexander-Sorrell-IT)"), ("matrixbuilderops", "Public (matrixbuilderops)")):
        path = os.path.join(ROOT, f"Alexander Sorrell Resume — {name}.docx")
        document = docx.Document(path)
        hits = 0
        for run_ in (r for p in document.paragraphs for r in p.runs):
            changed = restamp(run_.text, old[scope], new[scope])
            if changed != run_.text:
                run_.text = changed
                hits += 1
        for p in document.paragraphs:
            if len(p.runs) > 2 and p.runs[1].text == "By language:":
                p.runs[2].text = " " + ", ".join(f"{k} {v:,}" for k, v in new[scope]["languages"].items()) + " lines."
                hits += 1
        document.save(path)
        print("[stamp]", os.path.basename(path), hits, "runs")


def main():
    """Count everything and write the snapshot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir")
    parser.add_argument("--private-dir")
    parser.add_argument("--skip-private", action="store_true", help="keep the last private count; only recount public repos")
    args = parser.parse_args()
    private_folder = args.private_dir or tempfile.mkdtemp(prefix="repo_count_private_")
    folder = args.dir or tempfile.mkdtemp(prefix="repo_count_")
    listed = []
    for owner in OWNERS:
        listed += json.loads(run("gh", "api", "--paginate", f"users/{owner}/repos?per_page=100"))
    repos = {r["full_name"]: r["created_at"][:10] for r in listed if counted(r)}

    def fetch(repo):
        path = os.path.join(folder, repo.replace("/", "_"))
        if not os.path.isdir(path):
            run("git", "clone", "-q", "--depth", "1", f"https://github.com/{repo}.git", path)
        return commits(repo)

    with ThreadPoolExecutor(6) as pool:
        days = dict(zip(repos, pool.map(fetch, repos)))
        private = {} if args.skip_private else private_repos()
        list(pool.map(lambda repo: fetch_private(private_folder, repo), private))
    with open(SNAPSHOT, encoding="utf-8") as handle:
        saved = json.load(handle)
    scopes, all_scopes = {}, {}
    for scope, owners in (("public", OWNERS), ("alexander-sorrell-it", OWNERS[:1]), ("matrixbuilderops", OWNERS[1:])):
        mine = sorted(r for r in repos if r.split("/")[0] in owners)
        lines, tests, per_repo, langs = measure(folder, mine)
        stamps = [d for r in mine for d in days[r]]
        scopes[scope] = {"repos": len(mine), "since": min(repos[r] for r in mine), "lines": lines, "tests": tests,
                         "commits": len(stamps), "active_days": len(set(stamps)), "languages": dict(langs.most_common())}
        if args.skip_private:
            before = saved["scopes"][scope]
            all_scopes[scope] = {**saved["all_scopes"][scope]}
            for key in ("repos", "lines"):
                all_scopes[scope][key] += scopes[scope][key] - before[key]
            report = []
        else:
            hidden = {r: d for r, d in private.items() if r.split("/")[0] in owners}
            extra_lines, extra_repos, report = measure_private(private_folder, hidden, folder, mine)
            all_scopes[scope] = {"repos": len(mine) + extra_repos, "since": min([scopes[scope]["since"], *hidden.values()]),
                                 "lines": lines + extra_lines}
        print(scope, scopes[scope], per_repo.most_common(3), all_scopes[scope])
        if scope == "public":
            print("\n".join(f"{n:>7} {files:>6} files  {why:<15} {repo}" for n, repo, files, why in sorted(report, reverse=True)))
    today = datetime.date.today().isoformat()
    for scope in scopes.values():
        scope["counted"] = today
    restamp_all(saved["scopes"], scopes)
    restamp_synthesis(scopes["public"])
    data = {"counted": datetime.date.today().isoformat(), "owners": OWNERS, "exclude": EXCLUDE,
            "exclude_prefix": EXCLUDE_PREFIX, "keep": KEEP, "scopes": scopes, "all_scopes": all_scopes}
    with open(SNAPSHOT, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
