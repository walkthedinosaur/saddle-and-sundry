#!/usr/bin/env python3
"""Brand guard for Saddle & Sundry (register S-14, added 1 Dec 2026 by the automation engineer).

The site and its graphics tools were copied from a sister site, so this checks that nothing we publish or render
carries the old brand, the old Tailwind/sister accounts, neon colours, or a palette/theme the tools don't know.
build.py runs the fast checks at the end of every build; run it by hand before rendering pins or Instagram posts.

Usage:
  python3 tools/check_brand.py              text + palette + pins.json/posts.json checks (no browser, ~1 s)
  python3 tools/check_brand.py --render DIR also renders one sample pin per palette and one Instagram cover/tip/end
                                            slide per theme into DIR plus DIR/contact-sheet.png to eyeball
                                            (needs Playwright + Chromium; never write DIR inside static/ or docs/)
Exit code 1 if anything fails; each failure is printed on its own line with the file it came from.

Checks:
  1. Old brand: no "Rented Nest" / "therentednest" / "Ledgerly", and no sister Tailwind account ids, in anything
     that ships or renders (build.py, tools/, static/, content/, docs/, ops/instagram/posts.json).
  2. Colours: every pin palette, legacy pin theme and Instagram theme/cycle colour is earthy (no neon: a colour
     fails if saturation >= 0.75 and brightness >= 0.80), text on each background has contrast >= 4.5:1, and
     pin backgrounds that carry dark text are listed in LIGHT_BG (so the frame layout picks a readable label colour).
  3. Data: pins.json pins use a known palette/theme/font/layout and an S&S board id, link to an existing guide on
     saddleandsundry.co.uk, and start the description with "Ad – "; posts.json posts use a known Instagram theme
     and an S&S guide URL.
  4. Rendering (--render only): every rendered pin/slide HTML shows saddleandsundry.co.uk or the S&S logo.
"""
import ast
import colorsys
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = "saddleandsundry.co.uk"
# Built from pieces so this file doesn't trip its own scan.
OLD = ["rented" + r"\s*-?\s*" + "nest", "the" + "rented" + "nest", "ledger" + "ly",
       "1658" + "314", "1662" + "153"]  # sister brands + their Tailwind account ids (00-standing-context)
OLD_RE = re.compile("|".join(OLD), re.I)
TEXT_EXT = {".py", ".json", ".html", ".css", ".svg", ".txt", ".xml", ".js", ".md"}
SCAN = ["build.py", "tools", "static", "content", "docs", "ops/instagram/posts.json"]
SKIP = {Path(__file__).resolve()}
BOARDS = None  # filled from build.py PIN_FEEDS


def consts(path, names):
    """Read literal module-level constants from a tool without importing it (no Playwright needed)."""
    out = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            n = node.targets[0].id
            if n in names:
                try:
                    out[n] = ast.literal_eval(node.value)
                except ValueError:
                    pass
    return out


def lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def neon(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    _, s, v = colorsys.rgb_to_hsv(r, g, b)
    return s >= 0.75 and v >= 0.80


def check_text(errs):
    n = 0
    for rel in SCAN:
        base = ROOT / rel
        files = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())
        for f in files:
            if f.resolve() in SKIP or f.suffix.lower() not in TEXT_EXT:
                continue
            n += 1
            for i, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
                m = OLD_RE.search(line)
                if m:
                    errs.append(f"old brand/account '{m.group(0)}' in {f.relative_to(ROOT)}:{i}")
    return n


def check_colours(errs):
    pins = consts(ROOT / "tools" / "make_pins.py", {"PALETTES", "THEMES", "LIGHT_BG", "FONTS"})
    ig = consts(ROOT / "tools" / "make_ig.py", {"THEMES", "COUNTRY", "SPOOKY"})
    for name, (bg, ink, acc, tint) in pins["PALETTES"].items():
        where = f"make_pins.py PALETTES['{name}']"
        for h in (bg, ink, acc, tint):
            if neon(h):
                errs.append(f"neon colour {h} in {where}")
        if contrast(bg, ink) < 4.5:
            errs.append(f"text {ink} on {bg} only {contrast(bg, ink):.1f}:1 in {where} (need 4.5)")
        dark_text = lum(ink) < lum(bg)  # a "light" palette carries dark text
        if dark_text and bg not in pins["LIGHT_BG"]:
            errs.append(f"background {bg} carries dark text but is missing from LIGHT_BG ({where})")
        if not dark_text and bg in pins["LIGHT_BG"]:
            errs.append(f"background {bg} carries light text but is listed in LIGHT_BG ({where})")
    for name, (a, b, light, dark) in pins["THEMES"].items():
        where = f"make_pins.py THEMES['{name}'] (legacy layouts)"
        for h in (a, b, light, dark):
            if neon(h):
                errs.append(f"neon colour {h} in {where}")
        if contrast("#fbf6ea", b) < 4.5:
            errs.append(f"cream text on {b} only {contrast('#fbf6ea', b):.1f}:1 in {where} (need 4.5)")
    for name, (a, b) in ig["THEMES"].items():
        where = f"make_ig.py THEMES['{name}']"
        for h in (a, b):
            if neon(h):
                errs.append(f"neon colour {h} in {where}")
        if contrast("#fbf6ea", b) < 4.5:  # end slide: cream text on b; cover label: b on cream
            errs.append(f"cream text on {b} only {contrast('#fbf6ea', b):.1f}:1 in {where} (need 4.5)")
    for cyc in ("COUNTRY", "SPOOKY"):
        for bg, fg in ig.get(cyc, []):
            if neon(bg) or neon(fg):
                errs.append(f"neon colour in make_ig.py {cyc} ({bg}/{fg})")
            if contrast(bg, fg) < 4.5:
                errs.append(f"text {fg} on {bg} only {contrast(bg, fg):.1f}:1 in make_ig.py {cyc} (need 4.5)")
    return pins, ig


def guide_ok(url, errs, where):
    if not url:
        errs.append(f"no guide URL in {where}")
        return
    path = url.split("#")[0]
    if path.startswith("http"):
        if not path.startswith(f"https://{DOMAIN}/"):
            errs.append(f"guide URL not on {DOMAIN}: {url} ({where})")
            return
        path = path[len(f"https://{DOMAIN}"):]
    if path.startswith("/guides/"):
        if not (ROOT / "content" / path.lstrip("/")).exists():
            errs.append(f"guide page missing for {url} ({where})")


def check_data(errs, pins_c, ig_c):
    boards = consts(ROOT / "build.py", {"PIN_FEEDS"}).get("PIN_FEEDS", {})
    v3 = consts(ROOT / "tools" / "check_pin_variety.py", {"V3"}).get("V3", set())
    pins = json.loads((ROOT / "tools" / "pins.json").read_text())
    for p in pins:
        where = f"pins.json '{p.get('slug')}'"
        if p.get("layout") in v3:
            if p.get("palette", "cream") not in pins_c["PALETTES"]:
                errs.append(f"unknown palette '{p.get('palette')}' in {where}")
            if p.get("font", "baskerville") not in pins_c["FONTS"]:
                errs.append(f"unknown font '{p.get('font')}' in {where}")
        elif p.get("theme") not in pins_c["THEMES"]:
            errs.append(f"unknown layout/theme '{p.get('layout')}/{p.get('theme')}' in {where}")
        if boards and str(p.get("board")) not in boards:
            errs.append(f"board {p.get('board')} is not a Saddle & Sundry board (build.py PIN_FEEDS) in {where}")
        if not str(p.get("description", "")).startswith("Ad – "):
            errs.append(f"description doesn't start 'Ad – ' in {where}")
        guide_ok(p.get("guide"), errs, where)
    posts_f = ROOT / "ops" / "instagram" / "posts.json"
    posts = json.loads(posts_f.read_text()) if posts_f.exists() else []
    for p in posts:
        where = f"posts.json '{p.get('slug')}'"
        if p.get("theme", "country") not in ig_c["THEMES"]:
            errs.append(f"unknown Instagram theme '{p.get('theme')}' in {where}")
        guide_ok(p.get("guide"), errs, where)
    return len(pins), len(posts)


def render_samples(out, errs):
    """One sample pin per palette (rotating v3 layouts and fonts) + IG cover/tip/end per theme, plus a contact sheet."""
    import base64
    sys.path.insert(0, str(ROOT / "tools"))
    import make_ig
    import make_pins
    from playwright.sync_api import sync_playwright
    out = Path(out)
    if ROOT / "static" in out.resolve().parents or ROOT / "docs" in out.resolve().parents:
        sys.exit("--render DIR must be outside static/ and docs/ (samples must never ship)")
    out.mkdir(parents=True, exist_ok=True)
    photos = sorted(p.name for p in (ROOT / "static" / "photos").glob("*.jpg"))
    layouts = ["overlay", "split", "poster", "checklist", "frame", "numbered", "arch", "duo", "script"]
    fonts = list(make_pins.FONTS)
    shots = []
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        page = br.new_page(viewport={"width": 1000, "height": 1500})
        for k, name in enumerate(make_pins.PALETTES):
            p = {"slug": f"sample-{name}", "palette": name, "layout": layouts[k % len(layouts)],
                 "font": fonts[k % len(fonts)], "headline": f"{name.title()}: winter kit for riders",
                 "sub": "What to buy, what size and what it costs", "label": "Buying guide",
                 "photo": photos[k % len(photos)], "photo_b": photos[(k + 1) % len(photos)], "num": 7,
                 "kicker": "Rider tested?", "points": ["Fits over a body protector", "Washable at 30°", "Reflective trim"]}
            doc = make_pins.render(p)
            if DOMAIN not in doc and 'aria-label="Saddle &amp; Sundry"' not in doc:
                errs.append(f"pin layout '{p['layout']}' renders without the S&S domain or logo")
            if OLD_RE.search(doc):
                errs.append(f"pin layout '{p['layout']}' renders old brand text")
            page.set_content(doc, wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(200)
            f = out / f"pin-{name}-{p['layout']}.png"
            page.screenshot(path=str(f))
            shots.append((f, f"pin · {name} · {p['layout']}"))
        ipage = br.new_page(viewport={"width": 1080, "height": 1350})
        for name, (a, b) in make_ig.THEMES.items():
            post = {"slug": f"sample-{name}", "label": "Buying guide", "headline": "Five winter yard jobs",
                    "sub": "Before the first frost", "photo": photos[0], "tips": [
                        {"title": "Lag the yard tap", "text": "Pipe lagging and a tap cover stop the freeze."}]}
            slides = [("cover", make_ig.cover(post, a, b)),
                      ("tip", make_ig.tip(1, 1, post["tips"][0], a, b, make_ig.CYCLES.get(name))),
                      ("end", make_ig.end(post, a, b))]
            for kind, doc in slides:
                if kind != "tip" and DOMAIN not in doc and 'aria-label="Saddle &amp; Sundry"' not in doc:
                    errs.append(f"Instagram {kind} slide renders without the S&S domain or logo")
                if OLD_RE.search(doc):
                    errs.append(f"Instagram {kind} slide (theme {name}) renders old brand text")
                ipage.set_content(doc, wait_until="networkidle")
                ipage.wait_for_timeout(200)
                f = out / f"ig-{name}-{kind}.png"
                ipage.screenshot(path=str(f))
                shots.append((f, f"ig · {name} · {kind}"))
        cells = "".join(
            f'<figure><img src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}"><figcaption>{c}</figcaption></figure>'
            for f, c in shots)
        sheet = br.new_page(viewport={"width": 1600, "height": 900})
        sheet.set_content("<style>body{margin:0;padding:16px;background:#ddd;font:14px sans-serif;display:grid;"
                          "grid-template-columns:repeat(8,1fr);gap:12px}figure{margin:0}img{width:100%;display:block}"
                          f"</style>{cells}")
        sheet.wait_for_timeout(300)
        sheet.screenshot(path=str(out / "contact-sheet.png"), full_page=True)
        br.close()
    return len(shots)


def main():
    args = sys.argv[1:]
    errs = []
    n_files = check_text(errs)
    pins_c, ig_c = check_colours(errs)
    n_pins, n_posts = check_data(errs, pins_c, ig_c)
    msg = (f"brand check: {n_files} files scanned, {len(pins_c['PALETTES'])} pin palettes, "
           f"{len(ig_c['THEMES'])} Instagram themes, {n_pins} pins, {n_posts} Instagram posts")
    if "--render" in args:
        n = render_samples(args[args.index("--render") + 1], errs)
        msg += f", {n} sample renders"
    for e in errs:
        print("FAIL", e)
    print(msg + (f" – {len(errs)} problem(s)" if errs else " – OK"))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
