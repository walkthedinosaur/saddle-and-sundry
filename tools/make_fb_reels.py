#!/usr/bin/env python3
"""Facebook Page Reels from ops/facebook/reels.json.

Each entry uses the Instagram carousel format (see tools/make_ig.py) plus optional Reel wording:
  "cover_cta" (cover pill, e.g. "5 ideas coming up"), "end_title", "end_text", "end_save" (use it for the Ad line).
Output: static/social/facebook/<slug>/01.png ... + reel.mp4 (1080x1920, silent) + caption.txt
Slides last 3.5 s (cover 3 s, end 4 s) so the tip text can be read; the slide is lifted 90 px above centre to keep
its footer clear of Facebook's caption overlay. Add music, if wanted, from the licensed library when posting.
Run: python3 tools/make_fb_reels.py [slug ...]   (needs Playwright + Chromium and ffmpeg)
Posting is manual for now: Meta Business Suite, as the Saddle & Sundry Page only (never a personal profile)."""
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


if __name__ == "__main__":
    main()
