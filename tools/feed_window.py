"""Which released pins go into each Pinterest RSS feed (register S-47, 15 Dec 2026).

Shared by build.py (writes docs/feeds/) and tools/check_feeds.py (checks them), so the two can never disagree.

Why a window: Pinterest publishes every new item it finds in a feed. On 14 Dec 2026 the 6 feeds were connected and the
whole backlog (14 pins) went out within minutes. If a feed is ever re-connected, or a new board feed added, a feed
holding every pin ever released would post all of them at once from a young account. So each feed only lists:
  * pins released in the last FEED_WINDOW_DAYS days (today and yesterday, UTC) – at the 3/day pace that is at most
    6 new pins across all six feeds, and a missed daily rebuild still leaves yesterday's pins visible for a day;
  * if a board has nothing in that window, its single newest released pin, so the feed is never empty (Pinterest
    refuses to connect an empty feed; that pin has already been published, so it is not posted again).
Older pins stay in tools/pins.json and can be re-used with a new slug and release date.
"""
import datetime as dt

FEED_WINDOW_DAYS = 2


def feed_selection(pins, pin_feeds, today):
    """Return {feed name: [pin, ...]} (oldest first) for date `today` (date or YYYY-MM-DD)."""
    if isinstance(today, str):
        today = dt.date.fromisoformat(today)
    start = (today - dt.timedelta(days=FEED_WINDOW_DAYS - 1)).isoformat()
    today = today.isoformat()
    released = {name: [] for name in pin_feeds.values()}
    for p in pins:
        rel = p.get("release") or ""
        name = pin_feeds.get(p.get("board"))
        if p.get("channel") == "rss" and name and len(rel) == 10 and rel <= today:
            released[name].append(p)
    out = {}
    for name, items in released.items():
        items.sort(key=lambda p: (p["release"], p["slug"]))
        recent = [p for p in items if p["release"] >= start]
        out[name] = recent or items[-1:]
    return out
