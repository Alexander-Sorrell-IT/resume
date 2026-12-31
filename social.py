"""Link previews: the tags every page carries, and the pictures they point at.

    python3 social.py     # redraw assets/social/*.jpg (needs a finished _site and Chrome)
"""
import functools
import html
import http.server
import json
import os
import threading

ROOT = os.path.dirname(os.path.abspath(__file__))
# One address for all three sites, so their pages stay identical. LinkedIn does not accept .dev addresses.
PICTURES = "https://alexander-sorrell-it.github.io/resume/assets/social/"
# picture: big words, line under them, drawing, color
CARDS = {
    "home": ("Alexander Sorrell", "AI models propose. My code decides.", "", "#e5a62e"),
    "break-it": ("Break It", "Evals and red-teaming", "hex", "#ff7a45"),
    "prove-it": ("Prove It", "Verification and security", "shield", "#e5a62e"),
    "build-it": ("Build It", "Agent tools and packages", "layers", "#4fb8f0"),
    "imagine-it": ("Imagine It", "Stories, worlds and voice", "nebula", "#b58cff"),
    "connect-it": ("Connect It", "Synthesis: how I work", "engine", "#5fd39a"),
    "engineer": ("Engineer", "Follow an idea into working code", "weld", "#4fb8f0"),
    "creative": ("Creative", "Follow the same ideas into stories", "rain", "#b58cff"),
    "resume": ("Résumé", "Pick the job. Take it home as PDF or Word.", "", "#e5a62e"),
    "reports": ("Reports", "How the red-teaming was done", "ledger", "#e5a62e"),
}


def tags(title, desc, card):
    """The tags that make a shared link show a title, a line and a picture."""
    if not os.path.exists(os.path.join(ROOT, "assets", "social", card + ".jpg")):
        raise SystemExit(f"assets/social/{card}.jpg is missing: run python3 social.py")
    title, desc, alt = (html.escape(t, quote=True) for t in (title, desc, " · ".join(CARDS[card][:2])))
    return (f'<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">'
            f'<meta property="og:image" content="{PICTURES}{card}.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta property="og:image:alt" content="{alt}"><meta name="twitter:card" content="summary_large_image">')


def draw():
    """Render every picture from the site's own fonts and drawings."""
    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        """Serve the repo without logging."""

        def log_message(self, *_):
            """Say nothing."""

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    out = os.path.join(ROOT, "assets", "social")
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1200, "height": 630})
        for name, (big, line, art, color) in CARDS.items():
            picture = f'<canvas data-art="{art}"></canvas>' if art else f'<img src="{base}alexander-sorrell-headshot.jpg">'
            page.goto(base + "explore/site.css")
            page.set_content(f'''<base href="{base}explore/"><link rel="stylesheet" href="site.css"><style>
body{{width:1200px;height:630px;overflow:hidden;display:grid;grid-template-columns:660px 540px;background:#06070a;border-bottom:12px solid {color}}}
div{{padding:0 20px 0 64px;align-self:center}}p{{margin:0;font-size:33px;line-height:1.35;color:#dcdde2}}.n{{font-weight:600;font-size:26px;color:#b9bcc6}}
h1{{margin:{44 if "É" in big.upper() else 14}px 0 22px;font:800 {118 if len(big) > 12 else 158}px/.88 "Big Shoulders Display";text-transform:uppercase;color:{color}}}
canvas{{width:540px;height:618px;object-fit:contain;padding:24px;background:radial-gradient(circle at 50% 45%,#1b1f2a,#06070a 74%)}}img{{width:540px;height:618px;object-fit:cover;object-position:50% 18%}}
</style><div>{"" if name == "home" else '<p class="n">Alexander Sorrell</p>'}<h1>{big}</h1><p>{line}</p></div>{picture}''')
            page.evaluate("""async color => {
                await Promise.all(['800 40px "Big Shoulders Display"', '400 20px Poppins', '600 20px Poppins', '500 20px "JetBrains Mono"'].map(f => document.fonts.load(f)));
                const art = document.querySelector('canvas'), img = document.querySelector('img');
                if (art) { const m = await import(document.baseURI + 'art.js'); m.makeArt(art, art.dataset.art, color)(1); }
                if (img) await img.decode();
            }""", color)
            page.screenshot(path=os.path.join(out, name + ".jpg"), type="jpeg", quality=86)
        browser.close()
    print(json.dumps({n: os.path.getsize(os.path.join(out, n + ".jpg")) for n in CARDS}))


if __name__ == "__main__":
    draw()
