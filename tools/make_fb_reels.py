#!/usr/bin/env python3
"""Facebook Page Reels from ops/facebook/reels.json.

Each entry uses the Instagram carousel format (see tools/make_ig.py) plus optional Reel wording:
  "cover_cta" (cover pill, e.g. "5 ideas coming up"), "end_title", "end_text", "end_save" (use it for the Ad line).
Output: static/social/facebook/<slug>/01.png ... + reel.mp4 (1080x1920, silent) + caption.txt
Slides last 3.5 s (cover 3 s, end 4 s) so the tip text can be read; the slide is lifted 90 px above centre to keep
its footer clear of Facebook's caption overlay. Add music, if wanted, from the licensed library when posting.
Run: python3 tools/make_fb_reels.py [slug ...]   (needs Playwright + Chromium and ffmpeg)
Posting is manual for now: Meta Business Suite, as the Saddle & Sundry Page only (never a personal profile)."""
import datetime as dt
import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_ig  # noqa: E402
import make_reel  # noqa: E402

ROOT = make_ig.ROOT
OUT = ROOT / "static" / "social" / "facebook"


def main():
    reels = json.loads((ROOT / "ops" / "facebook" / "reels.json").read_text())
    only = set(sys.argv[1:])
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:
            browser = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        page = browser.new_page(viewport={"width": 1080, "height": 1350})
        for p in reels:
            if (only and p["slug"] not in only) or (not only and p.get("posted")):
                continue
            a, b = make_ig.THEMES[p.get("theme", "country")]
            d = OUT / p["slug"]
            d.mkdir(parents=True, exist_ok=True)
            for old in d.glob("[0-9][0-9].png"):
                old.unlink()
            slides = [make_ig.cover(p, a, b)]
            slides += [make_ig.tip(i, len(p["tips"]), t, a, b, make_ig.CYCLES.get(p.get("theme")))
                       for i, t in enumerate(p["tips"], 1)]
            slides.append(make_ig.end(p, a, b))
            for k, s in enumerate(slides, 1):
                page.set_content(s, wait_until="networkidle")
                page.wait_for_timeout(250)
                page.screenshot(path=str(d / f"{k:02d}.png"))
            (d / "caption.txt").write_text(p["caption"].strip() + "\n")
            durs = [3.0] + [3.5] * (len(slides) - 2) + [4.0]
            make_reel.reel(d, durs=durs, lift=90)
            print("reel", p["slug"], f"{sum(durs) - 0.4 * (len(slides) - 1):.1f}s")
        browser.close()
    write_index(reels)


def write_index(reels):
    """Phone page at /social/facebook/ (noindex): next Reel first, video download + caption to copy."""
    blocks = []
    for p in sorted(reels, key=lambda x: (bool(x.get("posted")), x.get("day", ""))):
        v = OUT / p["slug"] / "reel.mp4"
        if not v.exists():
            continue
        when = "Posted ✓" if p.get("posted") else (
            f"Post on {dt.date.fromisoformat(p['day']).strftime('%a %-d %b')}" if p.get("day") else "Next")
        blocks.append(f"""<section><h2>{when}: {html.escape(p['headline'])}</h2>
<video src="{p['slug']}/reel.mp4?v={int(v.stat().st_mtime)}" controls playsinline preload="metadata"></video>
<p class="m"><a href="{p['slug']}/reel.mp4" download>⬇ Download the Reel</a> · guide: <a href="{html.escape(p['guide'])}">{html.escape(p['guide'])}</a></p>
<textarea readonly onclick="this.select()">{html.escape(p['caption'].strip())}</textarea></section>""")
    (OUT / "index.html").write_text(f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>Facebook Reels – Saddle &amp; Sundry</title><style>
body{{font-family:system-ui,sans-serif;margin:0;padding:16px;background:#fbf6ea;color:#2e2419}}
section{{margin:0 0 40px}} h2{{font-size:18px}} .m{{color:#6b665d;font-size:14px;word-break:break-word}}
video{{width:60vw;max-width:300px;border-radius:10px;background:#000}}
textarea{{width:100%;height:220px;margin-top:10px;font:15px system-ui;padding:10px;border-radius:8px;border:1px solid #ccc;box-sizing:border-box}}
</style></head><body><h1>Facebook Reels to post</h1>
<p class="m">Post as the Saddle &amp; Sundry Page only (Meta Business Suite → Create reel). Never share to a personal profile;
leave Instagram unticked.</p>
{''.join(blocks)}</body></html>""")


if __name__ == "__main__":
    main()
