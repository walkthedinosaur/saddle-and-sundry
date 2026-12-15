#!/usr/bin/env python3
"""Pinterest RSS feed guard (automation backlog, 7 Dec 2026 – register S-42).

The free Pinterest route (S-26) publishes whatever is in docs/feeds/pins-<board>.xml. build.py only lists an rss pin
once a build runs on/after its "release" date, Pinterest will not connect an EMPTY feed, and every release day needs a
rebuild + push (S-37). This checks all of that before Dylan's one Chrome session or a missed run can find out.

Usage:
  python3 tools/check_feeds.py                 # plan + local feeds, as of today (UTC)
  python3 tools/check_feeds.py --on 2026-12-11 # same, pretending today is that date
  python3 tools/check_feeds.py --live          # also fetch the live feeds, every item image and guide link
  python3 tools/check_feeds.py --build         # what build.py runs: spacing/cap problems are WARN, not FAIL
  python3 tools/check_feeds.py --cap 5         # pins per day allowed (default DAILY_CAP below; growth review sets it)

Checks (FAIL stops build.py; fix pins.json and rebuild before pushing):
  1. Every rss pin: valid "release" date, board in build.py PIN_FEEDS, PNG in static/pins/, guide page exists on
     the site and its #anchor exists in the built page (docs/).
  2. Connection readiness: until CONNECT_DATE has passed, every board feed has at least one pin released on or
     before CONNECT_DATE – otherwise Pinterest refuses "The RSS feed has no items" for that board.
  3. Pacing (growth-2026-12-06.md §5), over the last 7 days and everything ahead, Tailwind queue included:
     at most --cap pins a day (the connection day may carry one first pin per board instead); never the same guide
     twice on one day; same guide at most twice in 7 days and at least 3 days apart; never the same #anchor twice in
     7 days. In --build mode these are WARN, so the daily rebuild is never blocked by a planning problem.
  4. Runway: WARN for each of the next 7 days (from CONNECT_DATE on) with no rss pin – the feeds go quiet.
  5. Local docs/feeds/*.xml parse and hold exactly the pins tools/feed_window.py selects for the date checked
     (S-47: last 2 days of releases per feed, or the newest one if none – stale build = FAIL). WARN if more than
     FIRST_PUBLISH_MAX new pins sit in the feeds at once (what a re-connection would post in one go).
  6. --live: the live feeds on saddleandsundry.co.uk hold exactly that selection (missing pin = the daily rebuild
     did not run – S-37; extra old pins = the S-47 cap is not live); each item's image and guide link return 200.
Exit code 1 on any FAIL.
"""
import argparse
import ast
import datetime as dt
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feed_window import FEED_WINDOW_DAYS, feed_selection  # noqa: E402 – S-47 shared with build.py

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://saddleandsundry.co.uk"
CONNECT_DATE = "2026-12-11"   # S-33: the day the 6 feeds get connected in Dylan's Chrome. Change if it moves.
FIRST_PUBLISH_MAX = 6          # S-47: most new pins a (re-)connection may publish at once across the 6 feeds
DAILY_CAP = 3                 # growth-2026-12-06.md §5: 3/day 11–17 Dec (S-39 may raise it to 5 from 18 Dec)


def pin_feeds_map():
    """Read PIN_FEEDS from build.py without importing it (build.py has side effects)."""
    src = (ROOT / "build.py").read_text()
    m = re.search(r"^PIN_FEEDS = (\{.*?^\})", src, re.S | re.M)
    return ast.literal_eval(m.group(1))


def load_schedule():
    pins = json.loads((ROOT / "tools" / "pins.json").read_text())
    by_slug = {p["slug"]: p for p in pins}
    sched = []  # (date, slug, guide_url, channel, board)
    for p in pins:
        if p.get("channel") == "rss":
            sched.append((p.get("release"), p["slug"], p.get("guide", ""), "rss", p.get("board")))
    q = ROOT / "tools" / "tailwind_queue.json"
    if q.exists():
        for t in json.loads(q.read_text()).get("queued", []):
            p = by_slug.get(t["slug"], {})
            sched.append((t["sendAt"][:10], t["slug"], p.get("guide") or SITE + t["url"], "tailwind", p.get("board")))
    return pins, sched


def fetch(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "SaddleAndSundry-feedcheck/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, (r.read() if method == "GET" else b"")


def feed_guids(xml_bytes):
    root = ET.fromstring(xml_bytes)
    return [(i.findtext("guid"), i.findtext("link"), (i.find("enclosure").get("url") if i.find("enclosure") is not None else None))
            for i in root.iter("item")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", help="check as if today were YYYY-MM-DD (UTC)")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--cap", type=int, default=DAILY_CAP)
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.on) if a.on else dt.datetime.now(dt.timezone.utc).date()
    fails, warns = [], []
    plan = warns if a.build else fails

    feeds = pin_feeds_map()
    pins, sched = load_schedule()
    rss = [s for s in sched if s[3] == "rss"]

    # 1. Each rss pin is publishable
    anchors_cache = {}
    for rel, slug, guide, _, board in rss:
        try:
            dt.date.fromisoformat(rel or "")
        except ValueError:
            fails.append(f"{slug}: release date missing or not YYYY-MM-DD ({rel!r})")
        if board not in feeds:
            fails.append(f"{slug}: board {board} is not in build.py PIN_FEEDS – it would never reach a feed")
        if not (ROOT / "static" / "pins" / f"{slug}.png").exists():
            fails.append(f"{slug}: static/pins/{slug}.png missing – render it with tools/make_pins.py")
        if not guide.startswith(SITE + "/guides/"):
            fails.append(f"{slug}: guide link {guide!r} is not a Saddle & Sundry guide")
            continue
        path, _, anchor = guide[len(SITE):].partition("#")
        page = ROOT / "docs" / path.lstrip("/")
        if not (ROOT / "content" / path.lstrip("/")).exists():
            fails.append(f"{slug}: guide {path} does not exist in content/")
        elif anchor:
            if page not in anchors_cache:
                anchors_cache[page] = set(re.findall(r'id="([^"]+)"', page.read_text())) if page.exists() else None
            ids = anchors_cache[page]
            if ids is None:
                warns.append(f"{slug}: docs{path} not built yet – anchor #{anchor} not checked (run build.py)")
            elif anchor not in ids:
                fails.append(f"{slug}: #{anchor} is not an id on {path} – the pin would land at the top of the page")

    good = [s for s in sched if s[0] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s[0])]

    # 2. Connection readiness
    connect = dt.date.fromisoformat(CONNECT_DATE)
    first_per_board = {}
    for rel, slug, _, _, board in sorted(s for s in good if s[3] == "rss"):
        first_per_board.setdefault(feeds.get(board), (rel, slug))
    if today <= connect:
        for name in feeds.values():
            first = first_per_board.get(name)
            if not first or first[0] > CONNECT_DATE:
                when = f"first pin {first[0]} ({first[1]})" if first else "no rss pin at all"
                fails.append(f"feed pins-{name}.xml will be EMPTY on {CONNECT_DATE} (connection day, S-33): {when}. "
                             f"Give this board an rss pin released on or before {CONNECT_DATE}")

    # 3. Pacing – window: last 7 days and everything ahead
    lo = (today - dt.timedelta(days=7)).isoformat()
    window = [s for s in good if s[0] >= lo]
    by_day = defaultdict(list)
    for s in window:
        by_day[s[0]].append(s)
    firsts = {v[1] for v in first_per_board.values()}
    for day, items in sorted(by_day.items()):
        allowed = a.cap
        if day == CONNECT_DATE:
            allowed = max(a.cap, sum(1 for s in items if s[1] in firsts) + sum(1 for s in items if s[1] not in firsts and s[3] == "tailwind"))
        if len(items) > allowed:
            plan.append(f"{day}: {len(items)} pins, cap is {allowed} ({', '.join(s[1] for s in items)})")
        guides = defaultdict(list)
        for s in items:
            guides[s[2].split("#")[0]].append(s[1])
        for g, slugs in guides.items():
            if len(slugs) > 1:
                plan.append(f"{day}: same guide twice in one day – {', '.join(slugs)}")
    by_guide = defaultdict(list)
    by_anchor = defaultdict(list)
    for s in window:
        by_guide[s[2].split("#")[0]].append(s)
        if "#" in s[2]:
            by_anchor[s[2]].append(s)
    D = lambda x: dt.date.fromisoformat(x)
    for g, items in by_guide.items():
        items.sort()
        for x, y in zip(items, items[1:]):
            gap = (D(y[0]) - D(x[0])).days
            if 0 < gap < 3:
                plan.append(f"{g.split('/')[-1]}: {x[1]} ({x[0]}) and {y[1]} ({y[0]}) only {gap} day(s) apart – need 3+")
        for i, x in enumerate(items):
            in7 = [y for y in items if 0 <= (D(y[0]) - D(x[0])).days < 7]
            if len(in7) > 2:
                plan.append(f"{g.split('/')[-1]}: {len(in7)} pins in the 7 days from {x[0]} – max 2")
                break
    for anchor, items in by_anchor.items():
        items.sort()
        for x, y in zip(items, items[1:]):
            if (D(y[0]) - D(x[0])).days < 7:
                plan.append(f"same #anchor within 7 days: {x[1]} ({x[0]}) and {y[1]} ({y[0]}) → {anchor.split('/')[-1]}")

    # 4. Runway
    start = max(today, connect)
    for k in range(7):
        d = (start + dt.timedelta(days=k)).isoformat()
        if not any(s[0] == d for s in good if s[3] == "rss"):
            warns.append(f"{d}: no rss pin released – the feeds go quiet (content run: fill up to 7 days ahead)")

    # 5. Local feeds match the plan for `today`
    expected = defaultdict(set)
    window_start = (today - dt.timedelta(days=FEED_WINDOW_DAYS - 1)).isoformat()
    fresh = 0
    for name, items in feed_selection(pins, feeds, today).items():
        expected[name] = {p["slug"] for p in items}
        fresh += sum(1 for p in items if p["release"] >= window_start)
    if fresh > FIRST_PUBLISH_MAX:
        warns.append(f"{fresh} pins released {window_start}..{today} sit in the feeds – a re-connection would publish "
                     f"them all at once (S-47 limit {FIRST_PUBLISH_MAX}); fine while feeds stay connected")
    for name in feeds.values():
        f = ROOT / "docs" / "feeds" / f"pins-{name}.xml"
        if not f.exists():
            fails.append(f"docs/feeds/pins-{name}.xml missing – run python3 build.py")
            continue
        try:
            have = {g for g, _, _ in feed_guids(f.read_bytes())}
        except ET.ParseError as e:
            fails.append(f"docs/feeds/pins-{name}.xml is not valid XML: {e}")
            continue
        if not a.on and have != expected[name]:
            fails.append(f"docs/feeds/pins-{name}.xml is stale: has {sorted(have) or 'nothing'}, "
                         f"should have {sorted(expected[name]) or 'nothing'} – run python3 build.py and push")

    # 6. Live site
    live_items = 0
    if a.live:
        for name in feeds.values():
            url = f"{SITE}/feeds/pins-{name}.xml"
            try:
                _, body = fetch(url)
                items = feed_guids(body)
            except Exception as e:  # noqa: BLE001 – report any network/parse error as a FAIL
                fails.append(f"live {url}: {e}")
                continue
            have = {g for g, _, _ in items}
            missing = expected[name] - have
            if missing:
                fails.append(f"live pins-{name}.xml is missing released pin(s) {sorted(missing)} – the daily rebuild "
                             f"(S-37, GitHub Action daily-rebuild.yml) has not reached the site: check the Action run")
            extra = have - expected[name]
            if extra:
                fails.append(f"live pins-{name}.xml still lists {len(extra)} pin(s) outside the {FEED_WINDOW_DAYS}-day "
                             f"window (S-47) – rebuild and push")
            for g, link, img in items:
                live_items += 1
                for u in (img, link):
                    if not u:
                        fails.append(f"live pins-{name}.xml item {g}: missing image or link")
                        continue
                    try:
                        st, _ = fetch(u.split("#")[0])
                        if st != 200:
                            fails.append(f"live {u}: HTTP {st}")
                    except Exception as e:  # noqa: BLE001
                        fails.append(f"live {u}: {e}")

    # Report
    print(f"Feed check as of {today} (cap {a.cap}/day, feeds hold releases from {window_start} – S-47, "
          f"{fresh} new pin(s) in the window):")
    for name in feeds.values():
        first = first_per_board.get(name)
        print(f"  pins-{name:<10} in feed now: {len(expected[name])}  first rss pin: "
              f"{first[0] + ' ' + first[1] if first else 'none'}")
    ahead = sorted({s[0] for s in good if s[3] == 'rss' and s[0] > today.isoformat()})
    if ahead:
        print(f"  rss pins planned up to {ahead[-1]}")
    if a.live:
        print(f"  live: 6 feeds fetched, {live_items} item(s) with image + link checked")
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    if fails:
        sys.exit(1)
    print("OK – feeds pass")


if __name__ == "__main__":
    main()
