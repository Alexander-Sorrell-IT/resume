"""Write contact.html, the page behind every "Contact me" button."""

import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
FONTS = ("poppins-latin-400-normal.woff2", "poppins-latin-600-normal.woff2", "big-shoulders-display-latin-800-normal.woff2")
CSS = """
@font-face{font-family:Poppins;src:url(assets/fonts/poppins-latin-400-normal.woff2);font-weight:400;font-display:swap}
@font-face{font-family:Poppins;src:url(assets/fonts/poppins-latin-600-normal.woff2);font-weight:600;font-display:swap}
@font-face{font-family:"Big Shoulders Display";src:url(assets/fonts/big-shoulders-display-latin-800-normal.woff2);font-weight:800;font-display:swap}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;background:#06070a;color:#f3f1ec;font:400 17px/1.55 Poppins,system-ui,sans-serif;-webkit-font-smoothing:antialiased;color-scheme:dark}
main{max-width:860px;margin:0 auto;padding:clamp(24px,5vw,56px) clamp(18px,4vw,32px) 64px}
a{color:inherit}.back{color:#b9bcc6;font-size:15px}
h1{font:800 clamp(64px,13vw,132px)/.9 "Big Shoulders Display",sans-serif;text-transform:uppercase;margin:36px 0 16px;color:#e5a62e}
.lead{font-size:clamp(19px,2.4vw,24px);line-height:1.4;margin:0 0 36px;max-width:30em}
h2{font-size:17px;font-weight:600;color:#b9bcc6;margin:34px 0 4px}
ul{list-style:none;margin:0;padding:0}
li{display:grid;grid-template-columns:120px 1fr auto;align-items:center;gap:16px;padding:18px 0;border-bottom:1px solid #ffffff1f}
li span{color:#b9bcc6}li b{font-weight:600;font-size:clamp(18px,2.6vw,25px);overflow-wrap:anywhere}
.go{font:600 16px/1.2 Poppins,sans-serif;padding:12px 22px;border-radius:99px;border:1px solid #e5a62e;background:#e5a62e;color:#120d02;text-decoration:none;cursor:pointer;white-space:nowrap}
.other .go{background:none;color:#f3f1ec;border-color:#ffffff4d}.go:hover{filter:brightness(1.14)}
:focus-visible{outline:3px solid #fff;outline-offset:3px}
@media(max-width:560px){li{grid-template-columns:1fr auto;gap:2px 14px}li span{grid-column:1/-1}li{gap:2px 10px}li b{font-size:clamp(12.5px,3.55vw,16px)}.go{padding:11px 14px;font-size:14px}}
"""


def write(site_dir):
    """Build the page and its fonts into site_dir. Contacts left empty in contacts.json are not shown."""
    with open(os.path.join(ROOT, "contacts.json"), encoding="utf-8") as handle:
        c = json.load(handle)
    if not re.fullmatch(r"\d{10}", c["phone"]):
        raise SystemExit("contacts.json: phone needs 10 digits")
    phone = f"({c['phone'][:3]}) {c['phone'][3:6]}-{c['phone'][6:]}"

    def row(name, shown, action, href=""):
        shown = html.escape(shown)
        button = (f'<a class="go" href="{html.escape(href)}">{action}</a>' if href
                  else f'<button class="go" type="button" data-copy="{shown}">{action}</button>')
        return f"<li><span>{name}</span><b>{shown}</b>{button}</li>"

    fast = [row("Text", phone, "Text me", f"sms:+1{c['phone']}"), row("Email", c["email"], "Email me", f"mailto:{c['email']}")]
    names = "Text and email"
    if c["discord"]:
        fast.append(row("Discord", c["discord"], "Copy name"))
        names = "Text, email and Discord"
    other = [row("Call", phone, "Call me", f"tel:+1{c['phone']}")]
    if c["telegram"]:
        other.append(row("Telegram", "@" + c["telegram"].lstrip("@"), "Open", "https://t.me/" + c["telegram"].lstrip("@")))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Contact Alexander Sorrell</title>
<meta name="description" content="Text, email or message Alexander Sorrell.">
<link rel="icon" type="image/svg+xml" href="assets/favicon.svg"><style>{CSS}</style></head>
<body><main><a class="back" href="flat/" onclick="if(history.length>1){{history.back();return false}}">Back</a>
<h1>Alexander Sorrell</h1>
<p class="lead">{names} are my favorite ways to talk, and the fastest way to hear back from me.</p>
<h2>Fastest</h2><ul>{"".join(fast)}</ul>
<h2>Also works</h2><ul class="other">{"".join(other)}</ul>
</main><script>
document.querySelectorAll('[data-copy]').forEach(function (b) {{ var label = b.textContent; b.addEventListener('click', function () {{
  navigator.clipboard.writeText(b.dataset.copy).then(function () {{ b.textContent = 'Copied'; setTimeout(function () {{ b.textContent = label; }}, 1800); }}); }}); }});
</script></body></html>
"""
    fonts = os.path.join(site_dir, "assets", "fonts")
    os.makedirs(fonts, exist_ok=True)
    for name in FONTS:
        shutil.copy2(os.path.join(ROOT, "assets", "fonts", name), fonts)
    with open(os.path.join(site_dir, "contact.html"), "w", encoding="utf-8") as handle:
        handle.write(page)
