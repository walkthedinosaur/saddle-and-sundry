#!/usr/bin/env python3
"""Publish a posts.json entry to @saddleandsundry (set IG_ID at launch) via the Instagram Graph API (runs in the cloud).

Token: env IG_TOKEN (system-user token; lives ONLY in scheduled-task prompts – never commit it).
Usage:
  IG_TOKEN=... python3 tools/ig_publish.py --next            # publish the next due, unposted entry as a carousel
  IG_TOKEN=... python3 tools/ig_publish.py <slug>            # publish that entry as a carousel
  IG_TOKEN=... python3 tools/ig_publish.py <slug> --reel     # publish its reel.mp4 as a Reel (shares to feed)
  IG_TOKEN=... python3 tools/ig_publish.py --check           # token/account/quota check, posts nothing
Media must already be live on https://saddleandsundry.co.uk/social/<week>/<slug>/ (build + push first).
Updates posts.json (posted, url / reel_posted, reel_url). Commit + push afterwards.
API limits: no link stickers, no Facebook cross-post (good – never share to Dylan's personal FB).
"""
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "ops" / "instagram" / "posts.json"
SOCIAL = ROOT / "static" / "social"
SITE = "https://saddleandsundry.co.uk/social"
IG_ID = os.environ.get("IG_ID", "")  # Instagram business account id – set when the account exists
API = "https://graph.facebook.com/v21.0"


def call(method, path, **params):
    tok = os.environ["IG_TOKEN"].strip()
    data = urllib.parse.urlencode(params).encode() if method == "POST" else None
    url = f"{API}/{path}" + ("" if method == "POST" else "?" + urllib.parse.urlencode(params))
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {tok}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error {e.code} on {path}: {e.read().decode()[:400]}")


def wait_ready(cid, tries=60, delay=5):
    for _ in range(tries):
        s = call("GET", cid, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            sys.exit(f"container {cid} {s}")
        time.sleep(delay)
    sys.exit(f"container {cid} not ready in time")


def load():
    d = json.loads(POSTS.read_text())
    return d, (d if isinstance(d, list) else d.get("posts", d))


def media_url(p, name):
    f = SOCIAL / p["week"] / p["slug"] / name
    if not f.exists():
        sys.exit(f"missing {f} – run tools/make_ig.py / make_reel.py, build and push first")
    return f"{SITE}/{p['week']}/{p['slug']}/{name}?v={int(f.stat().st_mtime)}"


def caption(p):
    f = SOCIAL / p["week"] / p["slug"] / "caption.txt"
    return f.read_text().strip() if f.exists() else p.get("caption", "")


def permalink(mid):
    return call("GET", mid, fields="permalink").get("permalink", "")


def publish_carousel(p):
    slides = sorted(x.name for x in (SOCIAL / p["week"] / p["slug"]).glob("[0-9][0-9].png"))[:10]
    if len(slides) < 2:
        sys.exit("need 2+ slides for a carousel")
    kids = []
    for s in slides:
        c = call("POST", f"{IG_ID}/media", image_url=media_url(p, s), is_carousel_item="true")["id"]
        wait_ready(c, tries=24)
        kids.append(c)
    parent = call("POST", f"{IG_ID}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption(p))["id"]
    wait_ready(parent, tries=24)
    mid = call("POST", f"{IG_ID}/media_publish", creation_id=parent)["id"]
    return permalink(mid)


def publish_reel(p):
    c = call("POST", f"{IG_ID}/media", media_type="REELS", video_url=media_url(p, "reel.mp4"),
             caption=caption(p), share_to_feed="true")["id"]
    wait_ready(c)
    mid = call("POST", f"{IG_ID}/media_publish", creation_id=c)["id"]
    return permalink(mid)


def main():
    a = sys.argv[1:]
    if "--check" in a:
        print(call("GET", IG_ID, fields="username,followers_count,media_count"))
        print(call("GET", f"{IG_ID}/content_publishing_limit", fields="quota_usage,config"))
        return
    d, items = load()
    today = dt.date.today().isoformat()
    if "--next" in a:
        due = [p for p in items if not p.get("posted") and not p.get("skipped") and p.get("day", p["week"]) <= today]
        due.sort(key=lambda p: p.get("day", p["week"]))
        if not due:
            print("nothing due"); return
        p = due[0]
    else:
        slug = next(x for x in a if not x.startswith("--"))
        p = next(x for x in items if x["slug"] == slug)
    if "--reel" in a:
        url = publish_reel(p); p["reel_posted"] = today; p["reel_url"] = url
    else:
        url = publish_carousel(p); p["posted"] = today; p["url"] = url
    POSTS.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    print("published", p["slug"], url)


if __name__ == "__main__":
    main()
