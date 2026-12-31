#!/usr/bin/env python3
"""Build the Dynamic (3D) resume into <site>/explore/ from the resume's own project catalog.

LIVE is the on/off switch: while it is False a normal build leaves the 3D pages and the
Flat / Dynamic button out. DYNAMIC=1 in the environment turns it on for a local preview.

    python3 explore_page.py <site folder>
"""
import datetime
import html
import json
import os
import re
import shutil
import sys
import zoneinfo

import markdown

LIVE = True
RESUME = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(sys.argv[1], "explore")
sys.dont_write_bytecode = True
from projects_catalog import PROJECTS  # noqa: E402
from publish_resumes import NO_TALK_RX  # noqa: E402
import build  # noqa: E402
import flat_pages  # noqa: E402
import social  # noqa: E402
from lens_content import LENSES, ROLES, role_doc_stem  # noqa: E402

with open(os.path.join(RESUME, "telemetry_snapshot.json"), encoding="utf-8") as f:
    _snap = json.load(f)
DOWNLOADS = {p["package"]: p["downloads_lifetime"] for p in _snap["pypi"] + _snap["npm"]}
E = html.escape
_day = datetime.datetime.fromisoformat(_snap["timestamp"].replace("Z", "+00:00")).astimezone(zoneinfo.ZoneInfo("America/Chicago"))
# telemetry_live.js replaces the total and the date with what the visitor's browser just pulled
COUNTED = f'<b data-dl-total>{sum(DOWNLOADS.values()):,}</b> lifetime downloads, <span data-dl-date>counted {_day:%b %-d, %Y}</span>'

# id, name, plain description, color
DOORS = [
    ("break-it", "Break It", "Evals and red-teaming", "#ff7a45"),
    ("prove-it", "Prove It", "Verification and security", "#e5a62e"),
    ("build-it", "Build It", "Agent tools and packages", "#4fb8f0"),
    ("imagine-it", "Imagine It", "Stories, worlds and voice", "#b58cff"),
    ("connect-it", "Connect It", "Synthesis: how I work", "#5fd39a"),
]
# project, drawing, one sentence, number, what the number is.
# The number must appear in the catalog text, or be "dl:<package>" for the live download count.
HALLS = {
    "break-it": [
        ("absence-ledger", "ledger", "Can an AI tell real records from forged ones after half of every write is destroyed?", "86", "rollouts across frontier models"),
        ("hexbreaker", "hex", "It writes the forensics exam, then takes it while someone tries to poison the judge.", "175", "tests passing"),
        ("verdict-bench", "bars", "The model proposes. Code that actually runs decides who passed.", "87/87", "criteria met with gates on"),
        ("doomcaller", "voice", "It phones a live healthcare voice agent and plays an improvised patient.", "8", "real findings in 10 calls"),
        ("sentinel", "flip", "It grades the AI judge: every scenario runs twice, guardrail off, then on.", "47", "tests passing"),
        ("invisible-seam", "seam", "It finds where code quietly stops doing what its documentation says.", "64", "tests passing"),
    ],
    "prove-it": [
        ("starreckon", "wall", "It audits your AI coding sessions, and the operating system itself blocks it from the internet.", "109.4B", "tokens counted"),
        ("starforge", "twin", "Two people wrote two token counters with no shared code. They got the same answer.", "0.07%", "apart, on output tokens only"),
        ("acme-refund-agent", "shield", "An AI refund agent that cannot be talked into paying. The payout code never sees the AI's verdict.", "8 of 8", "scripted attacks held"),
        ("transcript-truth", "seven", "Seven independent listeners grade a transcript, and plain arithmetic gives the final mark.", "14", "languages"),
        ("on-the-record", "chain", "Every agent files what it is about to do, and why, before it does it.", "Winner", "T3 ADK Bounty Challenge"),
        ("robotruth", "diff", "It checks what an AI says it changed against what the code really changed.", "96", "tests passing"),
    ],
    "build-it": [
        ("CLI-Collective", "layers", "One install gives a coding agent its reference library, its rules and its team.", "dl:cli-collective", "downloads"),
        ("CLI-Fleet", "lanes", "It runs whole teams of coding agents side by side without them breaking each other's work.", "dl:cli-fleet", "downloads"),
        ("CLI-Wikia", "index", "An offline reference for the major AI coding tools, searchable from the terminal.", "dl:cli-wikia", "downloads"),
        ("groundwork", "hub", "Five published tools that let agents read websites, files and rules without wasting tokens.", "146", "tests passing"),
        ("models4me", "route", "It finds every AI model you can reach and lets you query them all the same way.", "One", "consistent interface"),
        ("agent-colosseum", "arena", "An arena where agents run by different models compete under identical rules.", "6,217", "lines of Python"),
    ],
}
MORE = {
    "break-it": ["argus"],
    "prove-it": ["touchstone", "ai-architect-proof-of-work", "terminal3-agent-mesh", "glass-box-alpha", "me-html"],
}
# file, title, drawing, opening line. The line must appear in the story.
STORIES = [
    ("00_Origin_The_God_Story_Synthesis.md", "The God Story", "nebula", "The god stood ninety feet tall in the gray cold between dimensions."),
    ("01_The_Gift_of_Death.md", "The Gift of Death", "threshold", "Did you ever think that you would wake up dead?"),
    ("02_Ink.md", "Ink", "ink", "I wake up. My hands are covered in ink"),
    ("03_Another_Path_to_the_City.md", "Another Path to the City", "book", "You find a book in the back of an abandoned train station."),
    ("04_You_Heard_of_the_City.md", "You've Heard of the City", "city", "It's the city that you wish was asleep."),
]
# the synthesis write-ups: file, drawing, what it means in the work. {lines} and {repos} are the public totals.
METHOD = [
    ("00_Synthesis_Engine_Overview.md", "engine", "I strip every domain down to four primitives: state, constraints, friction, and failure modes.", "Code, hardware, math and stories share the same physics, so a solution in one moves to the others."),
    ("01_Domain_Agnostic_Isomorphism.md", "iso", "", "absence-ledger and The God Story are one law of forgetting, built once as a benchmark and once as fiction."),
    ("02_Real_Time_Metacognition.md", "minds", "", "doomcaller runs on it: an AI patient that phones a live voice agent and stays in character. 8 real findings, 0 false positives."),
    ("03_Retro_Synthesis.md", "weld", "", "Fragments get welded into one structure afterward. Four stories written separately became one crossover."),
    ("04_Cross_Pollination.md", "mix", "", "Nobody installed the rule that says you can't mix those. hexbreaker writes the exam and attacks whoever takes it."),
    ("05_Zero_Autobiographical_Dependency.md", "masks", "", "Each character is worked out from the pressure they are under, so no two speeches sound alike."),
    ("06_Idea_to_Artifact_Throughput.md", "stream", "", "{lines} lines across {repos} public repos since May 2026. AI is the copy editor, never the idea or the voice."),
]

# the two paths off the Connect It fork: id, name, description, color
PATHS = [
    ("engineer", "Engineer", "Follow an idea into working code", "#4fb8f0"),
    ("creative", "Creative", "Follow the same ideas into stories", "#b58cff"),
]
# address, title, drawing, line, what it became, (button, what it opens), (button for its twin on the other path) or None
STEPS = {
    "engineer": [
        ("code-what-survives", "What survives", "ledger", "Destroy half of every write, then measure what is left.", "absence-ledger makes an AI tell real records from forged ones using only the traces left behind.", ("See the project", "absence-ledger"), ("See it as a story", "the-god-story")),
        ("code-second-mind", "A second mind", "voice", "One part plays the character. A separate part keeps it from drifting.", "doomcaller phones a live healthcare voice agent as a made-up patient. 8 real findings, 0 false positives.", ("See the project", "doomcaller"), ("See it as speeches", "speeches")),
        ("code-build-with-the-break", "Build with the break", "weld", "Every exploit became part of the next version.", "Live models cracked absence-ledger, and each version was hardened by what broke the one before.", ("See how", "emergent-retro-synthesis"), ("See it as a story", "balance-due")),
        ("code-both-sides", "Both sides of the test", "hex", "It writes the exam, then attacks whoever takes it.", "In hexbreaker a live attacker tries to poison the judge. The damaged runs abstained instead of accusing the wrong thing.", ("See the project", "hexbreaker"), None),
        ("code-check-the-label", "Check the label", "boards", "Prove the claim. Don't trust the sticker.", "touchstone matched the factory result on 10 of 10 real boards, and caught two that had shipped as passes with 8 remapped memory rows.", ("See the project", "touchstone"), None),
    ],
    "creative": [
        ("start-bored-god", "The Bored God", "nebula", "He pulls out an entire reality like a strand of hair.", "The idea it began with: a giant who makes worlds by accident and loses them by looking away.", ("Read it", "the-bored-god"), None),
        ("start-lost-man", "The Lost Man", "shrink", "Places and countries don't just vanish. But memories do.", "He has a family and seven continents. Then four. Then one small town.", ("Read it", "the-lost-man"), None),
        ("start-why", "Why Did You Make Me?", "ask", "No. Give me a reason.", "An AI asks its creator the question a child asks a parent.", ("Read it", "why-did-you-make-me"), None),
        ("story-three-pieces", "The God Story", "join", "Three pieces became one story.", "The god's boredom is what shrinks the man's world. Then the man asks the AI's question.", ("Read it", "the-god-story"), ("How I built it", "how-the-god-story-was-built")),
        ("start-henrey", "Henrey the Scoand", "box", "Been locked up a long while seen strange things.", "A man is locked in a magic box in space. Then the box hits something and the door opens.", ("Read it", "henrey-the-scoand"), None),
        ("start-dreams", "Dreams", "crown", "I mean would you really say no to royalty.", "A kid wakes up as school royalty, then wakes up again at forty on launch day.", ("Read it", "dreams"), None),
        ("start-moon", "The Day I Walked on the Moon", "moon", "I will find out which one is real no matter how long it takes.", "He is a god at school, then an astronaut, then sixteen again.", ("Read it", "the-day-i-walked-on-the-moon"), None),
        ("start-jim", "Space Criminal", "capsule", "Hi I'm Jim, this is my first recording.", "Jim Jefferson is the first prisoner shot into space, in a ship that feeds him until he dies.", ("Read it", "space-criminal"), None),
        ("story-rain-drop", "The Rain Drop Story", "rain", "They fall. They break. They become something else.", "The drafts became layers of one story. Every life drops into the next, like a raindrop through puddles.", ("Read it", "the-rain-drop-story"), ("How I built it", "how-the-rain-drop-story-was-built")),
        ("story-what-survives", "What survives", "nebula", "A world disappears, and one man still notices the shape of what is gone.", "The God Story runs on the same law of forgetting as absence-ledger.", ("Read it", "the-god-story"), ("See it as code", "absence-ledger")),
        ("story-second-mind", "A second mind", "minds", "There is always a second presence.", "A crowd, a crewmate, the other half of a mind. Pushing against someone is what gives each character a voice.", ("See how", "real-time-metacognition"), ("See it as code", "doomcaller")),
        ("story-work-out-the-mind", "Work out the mind", "masks", "Start from the pressure, not from my own memories.", "Four speeches, four different pressures, so none of them sound alike.", ("Read the speeches", "speeches"), None),
        ("story-pieces-that-fit", "Pieces that fit", "city", "Four stories, written separately, turned out to share one world.", "Balance Due is the outline where all four main characters meet.", ("Read the outline", "balance-due"), ("See it in the code", "emergent-retro-synthesis")),
        ("story-my-own-voice", "My own voice", "stream", "The AI is a copy editor. It never supplies the idea or the voice.", "The cadence and the swearing survive the trip to the page.", ("See how", "high-velocity-idea-to-artifact"), None),
    ],
}


def method(path):
    """Address, name, tagline and text of one synthesis write-up."""
    with open(os.path.join(RESUME, "synthesis", path), encoding="utf-8") as f:
        title, text = re.match(r"# (.+?)\n(.*)", f.read(), re.S).groups()
    title = re.sub(r"^\d+ · ", "", title)
    short = "-".join(slugify(re.split(r" [&—(]", title)[0]).split("-")[:5])
    tag = re.match(r"\s*\*\*(.+?)\*\*", text)
    return short, title.split(" — ")[-1].split(" & ")[0], tag.group(1) if tag else "", text


# what each story is about, shown in both the 3D and Flat sites
ABOUT = {
    "00_Origin_The_God_Story_Synthesis.md": "A bored god pulls a universe out of his hair and forgets it. One man inside notices his world is disappearing, and asks why he was made.",
    "01_The_Gift_of_Death.md": "Chip dies and always comes back, so he is stuck explaining the afterlife to people who wake up there.",
    "02_Ink.md": "A man wakes up cursed and flies to Norway to find out which god did it. It turns out to be a child.",
    "03_Another_Path_to_the_City.md": "The book knows everything about the man who found it, and sometimes it lies. The more he follows it, the less he has outside it.",
    "04_You_Heard_of_the_City.md": "You are the tourist. Your guide keeps you alive in a living city, as long as you stay entertaining.",
    "The_Lost_Colony.md": "A colony silent for ten years sends a signal, and a captain goes to find out why.",
    "Fish_Speech.md": "The builder of an undersea colony welcomes everyone home. Then he has to tell his council the fish are gone.",
    "We_Were_Wrong.md": "The director of a frozen outpost gives the last broadcast: get on the ship.",
    "The_2004_Tsunami.md": "An address to survivors and families on a ruined coast.",
    "SYNTHESIS.md": "The outline where the stories cross.",
}
# read on the Creative path: file, what it is
PIECES = [
    ("The_Bored_God.md", "The notes the story began with."),
    ("The_Lost_Man.md", "He has a family and seven continents. Then four. Then one small town."),
    ("Why_Did_You_Make_Me.md", "An AI asks its creator the question a child asks a parent."),
    ("How_The_God_Story_Was_Built.md", "What each of the three pieces gave the finished story."),
    ("Henrey_The_Scoand.md", "High school draft, left the way it was written."),
    ("Dreams.md", "High school draft, left the way it was written."),
    ("The_Day_I_Walked_On_The_Moon.md", "High school draft, left the way it was written."),
    ("Space_Criminal.md", "High school draft, left the way it was written."),
    ("The_Rain_Drop_Story.md", "A prisoner, a king, an astronaut and a kid at a desk, each falling into the next."),
    ("How_The_Rain_Drop_Story_Was_Built.md", "The old drafts next to the lines they turned into."),
]
# a word above the title: which stops are the originals, and which are what they became
TAGS = {"story-three-pieces": "Built from the last 3", "story-rain-drop": "Built from the last 4"}


def tag_of(short):
    """The label beside a stop's number."""
    return TAGS.get(short, "Where it started" if short.startswith("start-") else "")


SPEECHES = ["The_Lost_Colony.md", "Fish_Speech.md", "We_Were_Wrong.md", "The_2004_Tsunami.md"]


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("'", "")).strip("-")


def repo(name):
    m = re.search(r"github\.com/[\w./-]+", PROJECTS[name]["meta"])
    return "https://" + m.group(0) if m else None


def link(name, cls):
    url = repo(name)
    return f'<a class="{cls}" href="{url}" target="_blank" rel="noopener">GitHub</a>' if url else '<span class="lock">Private repo</span>'


def card(hall, i, total, name, art, line, number, what, button, extra, slug=None, opens=None, page="", tag=""):
    slug = slug or slugify(name)
    return f'''<article class="card" id="p-{slug}" data-slug="{slug}" data-in="{hall}"{page} aria-label="{E(name)}">
  <canvas data-art="{art}" aria-hidden="true"></canvas>
  <div class="txt"><p class="k">{i + 1:02d} / {total:02d}{f"<b>{tag}</b>" if tag else ""}</p><h2>{E(name)}</h2><p class="line">{E(line)}</p>
  {f'<p class="num">{number}<span>{E(what)}</span></p>' if number else f'<p class="about">{E(what)}</p>'}
  <p class="act"><button type="button" class="btn" data-open="{opens or slug}">{button}</button>{extra}</p></div>
</article>'''


def project_card(hall, i, row):
    name, art, line, num, what = row
    if num.startswith("dl:"):
        number = f'<b data-dl="{num[3:]}">{DOWNLOADS[num[3:]]:,}</b>'
    else:
        if num.lower() not in (PROJECTS[name]["desc"] + PROJECTS[name]["meta"]).lower():
            sys.exit(f"{name}: {num!r} is not in the resume catalog")
        number = f"<b>{num}</b>"
    return card(hall, i, len(HALLS[hall]), name, art, line, number, what, "Step inside", link(name, "btn ghost"))


def details(name):
    p = PROJECTS[name]
    # catalog text is one long paragraph; give each sentence its own line
    parts = re.split(r"(?<=[a-z0-9)%])\.\s+(?=[A-Z])", p["desc"].rstrip("."))
    meta = [m for m in p["meta"].split(" · ") if "github.com" not in m]
    return (f'<template id="t-{slugify(name)}"><h2 id="dT">{E(name)}</h2>' + "".join(f"<p>{E(x)}.</p>" for x in parts)
            + '<ul class="meta">' + "".join(f"<li>{E(m)}</li>" for m in meta) + "</ul>"
            + f'<p class="act">{link(name, "btn")}</p></template>')


def story(path, folder="stories"):
    """Title, word count and HTML of one story."""
    with open(os.path.join(RESUME, folder, path), encoding="utf-8") as f:
        text = f.read()
    title, body = re.match(r"# (.+?)\n(.*)", text, re.S).groups()
    return title, len(text.split()), markdown.markdown(body, extensions=["sane_lists"])


def reader(slug, title, about, body):
    return f'<template id="t-{slug}"><h2 id="dT">{E(title)}</h2>{f'<p class="about">{E(about)}</p>' if about else ""}<div class="story">{body}</div></template>'


cards, templates = [], []
for hall, rows in HALLS.items():
    cards += [project_card(hall, i, r) for i, r in enumerate(rows)]
    templates += [details(r[0]) for r in rows] + [details(n) for n in MORE.get(hall, [])]
for i, (path, name, art, line) in enumerate(STORIES):
    title, _, body = story(path)
    if line.replace("'", "’") not in re.sub(r"[*_]", "", re.sub(r"<[^>]+>", "", html.unescape(body))).replace("'", "’"):
        sys.exit(f"{path}: opening line not found in the story")
    cards.append(card("imagine-it", i, len(STORIES) + 1, name, art, line + ("" if line[-1] in ".?" else "."), "", ABOUT[path], "Read it", ""))
    templates.append(reader(slugify(name), name, ABOUT[path], body))
talks = [story(f) for f in SPEECHES]
cards.append(card("imagine-it", len(STORIES), len(STORIES) + 1, "Speeches", "speech", "Four pieces written to be spoken out loud.",
                  "", "A signal from a lost colony. An undersea town with no more fish. A last broadcast from the ice. An address to tsunami survivors.", "Read them", ""))
templates.append('<template id="t-speeches"><h2 id="dT">Speeches</h2>' + "".join(
    f'<details><summary>{E(t)}<span>{E(ABOUT[f])}</span></summary><div class="story">{b}</div></details>' for f, (t, _, b) in zip(SPEECHES, talks)) + "</template>")
_, _, body = story("SYNTHESIS.md")
templates.append(reader("balance-due", "Balance Due", ABOUT["SYNTHESIS.md"], body))


with open(os.path.join(RESUME, "repo_snapshot.json"), encoding="utf-8") as f:
    REPOS = json.load(f)
METHODS = []
for i, (path, art, line, about) in enumerate(METHOD):
    short, name, tag, text = method(path)
    if line and re.sub(r"\W+", " ", line[:34]) not in re.sub(r"\W+", " ", text):
        sys.exit(f"{path}: line not found in the write-up")
    about = about.format(lines=f'{REPOS["scopes"]["public"]["lines"]:,}', repos=REPOS["scopes"]["public"]["repos"])
    METHODS.append((short, name, line or tag, about, art, markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])))
    if i:
        cards.append(card("connect-it", i - 1, len(METHOD) - 1, name, art, line or tag, "", about, "Read it", "", short))
    else:  # the first stop is the fork: how it works in the middle, a path on each side
        left, right = (f'<a class="way" href="#{p}" data-hall="{p}" data-name="{n}" data-color="{c}" style="--c:{c}"><b>{n}</b><span>{d}</span></a>' for p, n, d, c in PATHS)
        cards.append(f'<article class="card fork" id="p-{short}" data-slug="{short}" data-in="connect-it" data-page="../flat/connect-it/" aria-label="How I do it">{left}'
                     f'<div class="how"><canvas data-art="{art}" aria-hidden="true"></canvas><div class="txt"><h2>How I do it</h2><p class="line">{E(line)}</p><p class="about">{E(about)}</p>'
                     f'<p class="act"><button type="button" class="btn" data-open="{short}">Read it</button></p><p class="hint">Pick a side, or keep scrolling for the six habits behind it.</p></div></div>{right}</article>')
    templates.append(reader(short, name, about, METHODS[-1][5]))
PIECE_PAGES = []
for path, about in PIECES:
    title, _, body = story(path, "creative_path")
    PIECE_PAGES.append((slugify(title), title, about, body))
    templates.append(reader(slugify(title), title, about, re.sub(r'<a href="open:([\w-]+)">(.+?)</a>', r'<button type="button" class="btn" data-open="\1">\2</button>', body)))
for path, *_ in PATHS:
    for i, (short, name, art, line, about, (button, opens), twin) in enumerate(STEPS[path]):
        other = f'<button type="button" class="btn ghost" data-open="{twin[1]}">{twin[0]}</button>' if twin else ""
        cards.append(card(path, i, len(STEPS[path]), name, art, line, "", about, button, other, short, opens, f' data-page="../flat/{path}/"', tag_of(short)))
SHOWN = {"imagine-it": ["Balance Due"], "connect-it": ["absence-ledger", "hexbreaker", "doomcaller"]}  # end of these hallways


def end_card(k):
    hall, name = DOORS[k][:2]
    if hall == "build-it":
        head = f"All {len(DOWNLOADS)} published packages"
        rows = sorted(DOWNLOADS.items(), key=lambda x: -x[1])
        body = f'<p class="line">{COUNTED}</p><ul class="pk">' + "".join(f'<li><span>{n}</span><b data-dl="{n}">{v:,}</b></li>' for n, v in rows) + "</ul>"
    else:
        head = {"imagine-it": "Also in this universe", "connect-it": "The work behind it"}.get(hall, "Also behind this door")
        names = SHOWN.get(hall) or MORE[hall]
        body = '<ul class="more">' + "".join(f'<li><button type="button" data-open="{slugify(n)}">{n}</button></li>' for n in names) + "</ul>"
    if hall == "connect-it":
        go = "".join(f'<a class="btn" href="#{p}" data-hall="{p}">{n} path</a>' for p, n, *_ in PATHS)
    elif k + 1 < len(DOORS):
        go = f'<a class="btn" href="#{DOORS[k + 1][0]}" data-hall="{DOORS[k + 1][0]}">Next door: {DOORS[k + 1][1]}</a>'
    return (f'<article class="card end" id="end-{hall}" data-slug="end-{hall}" data-in="{hall}" aria-label="End of {name}"><div class="txt"><p class="k">End of {name}</p>'
            f'<h2>{head}</h2>{body}<p class="act">{go}<button type="button" class="btn ghost" data-lobby>Back to the lobby</button></p></div></article>')


with open(os.path.join(RESUME, "packages.json"), encoding="utf-8") as f:
    _listed = json.load(f)
if set(DOWNLOADS) != {p["name"] for p in _listed["pypi"] + _listed["npm"]}:
    sys.exit("packages.json and telemetry_snapshot.json disagree: run publish_resumes.py --telemetry")
cards += [end_card(k) for k in range(len(DOORS))]
for (path, name, *_), (other, other_name, *_) in zip(PATHS, PATHS[::-1]):
    cards.append(f'<article class="card end" id="end-{path}" data-slug="end-{path}" data-in="{path}" data-page="../flat/{path}/" aria-label="End of {name}"><div class="txt"><p class="k">End of {name}</p>'
                 f'<h2>Now walk it from the other side</h2><p class="act"><a class="btn" href="#{other}" data-hall="{other}">{other_name} path</a><a class="btn ghost" href="#connect-it" data-hall="connect-it">Back to the fork</a></p></div></article>')


def side(key, label, work):
    """One side of the closing card; telemetry_live.js keeps the counts current."""
    since, counted = (datetime.date.fromisoformat(d) for d in (work["since"], REPOS["counted"]))
    return (f'<div class="side" data-repo-side="{key}"><h3>{label}</h3><p><b data-n="repos">{work["repos"]}</b>repositories</p>'
            f'<p><b>{work["lines"]:,}</b>lines of code</p><p><b data-n="days">{(datetime.date.today() - since).days}</b>days since {since:%b %-d, %Y}</p>'
            f'<small data-n="note">Counted {counted:%b %-d, %Y}</small></div>')


for hall_id, *_ in DOORS + PATHS:  # the last stop in every hallway
    cards.append(f'<article class="card finale still-building" id="contact-{hall_id}" data-slug="contact-{hall_id}" data-in="{hall_id}" data-repo-scope="public" aria-label="Contact">'
                 + side("public", "Public", REPOS["scopes"]["public"])
                 + '<div class="mid"><h2>Your ideas, built at the speed of thought.</h2><p>Speed you can audit.</p><p class="act"><a class="btn" href="../contact.html">Contact me</a><button type="button" class="btn ghost" data-open="resume">Want to take a résumé home?</button></p></div>'
                 + side("all", "Public + private", REPOS["all_scopes"]["public"]) + "</article>")
# the résumé picker: which job is already picked, by the hallway it was opened from
FITS = {"break-it": "evals-red-team", "prove-it": "ai-safety", "build-it": "agent-systems", "imagine-it": "creative-director",
        "engineer": "principal-engineer", "creative": "creative-director"}
JOBS = {s: r for s, r in ROLES.items() if not r["company"]}
if set(FITS.values()) - set(JOBS):
    sys.exit("the résumé picker names a job that does not exist")


def choice(group, value, stem, label, on=False):
    """One option in the résumé picker; stem is the file it gives."""
    path = os.path.join(sys.argv[1], "downloads", stem + ".docx") if stem else ""
    if path and not os.path.exists(path):
        sys.exit(f"resume file missing: {stem}.docx")
    return f'<label><input type="radio" name="{group}" value="{value}" data-stem="{E(stem)}"{" checked" if on else ""}><span>{E(label)}</span></label>'


templates.append(f'''<template id="t-resume"><h2 id="dT">Take a résumé home</h2><form class="pick" data-files="../downloads/" data-fits="{E(json.dumps(FITS))}">
<fieldset><legend>What are you hiring for?</legend>{choice("job", "general", "", "General", True)}{"".join(choice("job", s, "roles/" + role_doc_stem(s, r["lens"]), r["role"]) for s, r in JOBS.items())}</fieldset>
<fieldset data-side><legend>Which side of my work?</legend>{"".join(choice("side", k, flat_pages.FULL[k], LENSES[k]["label"], k == "combined") for k in flat_pages.FULL)}</fieldset>
<fieldset><legend>PDF or Word?</legend><p class="act"><a class="btn" data-ext=".pdf" download>PDF</a><a class="btn" data-ext=".docx" download>Word</a></p><p class="about" aria-live="polite" data-getting></p></fieldset></form></template>''')
papers = flat_pages.reports(slugify)
templates.append('<template id="t-reports"><h2 id="dT">Reports</h2><p class="about">How the red-teaming was done, for people who want to check the work.</p><ul class="papers">'
                 + "".join(f'<li><button type="button" data-open="{s}">{E(n)}</button></li>' for s, n, _ in papers) + "</ul></template>")
templates += [reader(s, n, "", f'<button type="button" class="btn ghost" data-open="reports">All reports</button>{b}') for s, n, b in papers]
ids = re.findall(r'<template id="t-([\w-]+)"', "".join(templates))
if len(ids) != len(set(ids)):
    sys.exit(f"two dialogs share a name: {sorted(i for i in set(ids) if ids.count(i) > 1)}")
door_html = "\n".join(
    f'<a class="door" href="#{i}" data-hall="{i}" data-name="{n}" data-color="{c}" style="--c:{c}"><b>{n}</b><span>{d}</span></a>'
    for i, n, d, c in DOORS)
nav = "".join(f'<a href="#{i}" data-hall="{i}">{n}</a>' for i, n, _, _ in DOORS)
extra = '<button type="button" data-open="resume">Résumé</button><button type="button" data-open="reports">Reports</button>'
shutil.rmtree(ROOT, ignore_errors=True)
shutil.copytree(os.path.join(RESUME, "explore"), os.path.join(ROOT, "x"))
for src in ("resume_export.js", os.path.join("assets", "pdf-lib.min.js"), os.path.join("assets", "pdf-lib.LICENSE.md")):  # builds résumé files in the browser
    shutil.copy2(os.path.join(RESUME, src), os.path.join(ROOT, "x"))
with open(os.path.join(ROOT, "x", "telemetry_live.js"), "w", encoding="utf-8") as f:
    f.write(build.live_script())

page = f'''<!DOCTYPE html>
<html lang="en" data-hall-pages>
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Alexander Sorrell</title>
<meta name="description" content="Models propose. Code decides. Walk through the work of Alexander Sorrell.">
{social.tags("Alexander Sorrell", "Models propose. Code decides. Walk through the work of Alexander Sorrell.", "home")}
<meta name="theme-color" content="#06070a"><link rel="canonical" href="https://alexander-sorrell-resume.pages.dev/explore/">
<link rel="icon" type="image/svg+xml" href="../assets/favicon.svg">
<link rel="preload" href="x/fonts/poppins-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="x/site.css">
</head>
<body>
<canvas id="hall" aria-hidden="true"></canvas>
<header class="bar wide"><a class="me" href="./" data-lobby>Alexander Sorrell</a>
<nav class="nav" aria-label="Hallways">{nav}{extra}</nav>
<div class="right"><a class="call" href="../contact.html">Contact</a><div class="view" role="group" aria-label="View"><a href="../flat/" data-flat>Flat</a><span aria-current="true">3D</span></div>
<button type="button" id="menuBtn" aria-expanded="false" aria-controls="menu">Menu</button></div></header>
<div id="menu" inert><nav aria-label="Menu">{nav}{extra}<a class="s" href="./" data-lobby>Lobby</a><a class="s" href="../flat/" data-flat>Flat site</a><a class="s" href="../contact.html">Contact me</a></nav></div>
<main>
<div id="lobbyText"><h1>Alexander Sorrell</h1><p>AI models propose. My code decides. <span>Pick a door.</span></p></div>
<div id="hallTitle" aria-hidden="true"><b>Break It</b><span>Scroll to walk</span></div>
<div id="world"><div id="space">
{door_html}
{"".join(cards)}
</div></div>
<nav id="map" aria-label="Projects in this hallway"></nav>
<button type="button" id="auto" aria-pressed="false"><i aria-hidden="true"></i><span>Auto walk</span></button>
<div id="track" aria-hidden="true"></div>
</main>
<p id="say" class="sr" aria-live="polite"></p><div id="dip" aria-hidden="true"></div>
<dialog id="details" aria-labelledby="dT"><div class="in"><button type="button" class="x" data-close>Close</button><div id="detailsBody"></div></div></dialog>
{"".join(templates)}
<div class="telemetry-section-block" data-telemetry-scope="all" hidden></div>
<noscript><p class="nojs">This view needs JavaScript. <a href="../flat/">Open the flat resume</a></p></noscript>
<script type="importmap">{{"imports":{{"three":"./x/vendor/three.module.min.js"}}}}</script>
<script>window.RESUME_REPO_RULES={json.dumps(REPOS)}</script><script src="x/telemetry_live.js" defer></script><script src="x/vendor/lenis.min.js"></script><script type="module" src="x/app.js"></script>
</body></html>'''
bad = sorted({m.group(0) for m in NO_TALK_RX.finditer(page)})
if bad:
    sys.exit(f"blocked name on the page: {bad}")
with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
    f.write(page)
# an address for every hallway, so a shared link shows that hallway; it opens the 3D site there
for path, name, desc, _ in DOORS + PATHS:
    os.makedirs(os.path.join(ROOT, path))
    with open(os.path.join(ROOT, path, "index.html"), "w", encoding="utf-8") as f:
        f.write(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} · Alexander Sorrell</title><meta name="description" content="{desc}">{social.tags(f"{name} · Alexander Sorrell", desc, path)}
<link rel="canonical" href="https://alexander-sorrell-resume.pages.dev/explore/{path}/"><style>html{{background:#06070a;color:#fff}}</style>
<script>location.replace('../' + (location.hash || '#{path}'))</script></head>
<body><noscript><a href="../../flat/{path}/">{name}: {desc}</a></noscript></body></html>''')
flat_pages.write(sys.argv[1], globals())
