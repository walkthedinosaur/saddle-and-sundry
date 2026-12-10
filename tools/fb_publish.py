#!/usr/bin/env python3
"""Post a guide link to the Saddle & Sundry Facebook Page via the Graph API (runs in the cloud, no Mac needed).

Token: env FB_TOKEN – a system-user token that can manage ONLY the Saddle & Sundry Page
(pages_manage_posts, pages_read_engagement, pages_show_list). It lives ONLY in the scheduled-task prompt.
Never commit it, log it or put it in a report or message.

Usage:
  FB_TOKEN=... python3 tools/fb_publish.py --check
      token + Page check: confirms the token can act as the Saddle & Sundry Page and lists its last 5 posts. Posts nothing.
  FB_TOKEN=... python3 tools/fb_publish.py --link URL --message-file FILE [--force]
      posts FILE's text with URL as the link preview, AS THE PAGE (never a personal profile).
  python3 tools/fb_publish.py --selftest
      offline test of the guards (no token, no network).

Guards (run before every post, whatever the prompt says):
  1. Same guide twice: if the Page posted a link to the same guide (URL without query string) in the last
     14 days, nothing is posted ("guide posted recently").
  2. One post a day: if the Page already posted anything today (UTC), nothing is posted ("already posted today").
  Both exit 0, so a re-run is always safe. --force skips guard 2 only, and only when Dylan asks.
Never boosts, never posts to groups or other Pages, never comments or messages. Prints the new post id + URL.
Log the result in ops/facebook/posts.md and commit (not this script's job).
"""
import datetime as dt, json, os, sys, urllib.parse, urllib.request

PAGE_ID = "1466873733181614"  # Saddle & Sundry Facebook Page (Graph id; public profile.php id is 61597029063320)
API = "https://graph.facebook.com/v21.0"


def call(method, path, token, **params):
    params["access_token"] = token
    data = urllib.parse.urlencode(params).encode() if method == "POST" else None
    url = f"{API}/{path}" + ("" if method == "POST" else "?" + urllib.parse.urlencode(params))
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:400]
        if e.code in (400, 401, 403) and ("OAuth" in body or "token" in body.lower()):
            sys.exit(f"AUTH: token rejected on {path} ({e.code}) – tell Dylan the Facebook token needs renewing. {body}")
        sys.exit(f"API error {e.code} on {path}: {body}")


def page_token(user_token):
    """Exchange the system-user token for the Page's own token, so posts are made AS the Page."""
    d = call("GET", PAGE_ID, user_token, fields="name,access_token")
    if "access_token" not in d:
        sys.exit("AUTH: this token cannot act as the Saddle & Sundry Page (no Page token returned).")
    return d["name"], d["access_token"]


def base(url):
    return (url or "").split("?")[0].rstrip("/").lower()


def guard(posts, link, today, force=False):
    """posts = [{'created_time': ISO, 'link': url-or-None}]; returns None to go ahead, or a reason to stop."""
    cutoff = today - dt.timedelta(days=14)
    for p in posts:
        when = dt.datetime.strptime(p["created_time"][:10], "%Y-%m-%d").date()
        if p.get("link") and base(p["link"]) == base(link) and when >= cutoff:
            return f"guide posted recently ({when}) – nothing posted"
    if not force and any(p["created_time"][:10] == today.isoformat() for p in posts):
        return "already posted today – nothing posted"
    return None


def recent(ptok, n=25):
    d = call("GET", f"{PAGE_ID}/posts", ptok, fields="created_time,permalink_url,attachments{unshimmed_url,url}", limit=n)
    out = []
    for p in d.get("data", []):
        link = None
        for a in (p.get("attachments") or {}).get("data", []):
            link = a.get("unshimmed_url") or a.get("url") or link
        out.append({"created_time": p["created_time"], "link": link, "permalink": p.get("permalink_url")})
    return out


def selftest():
    t = dt.date(2026, 12, 10)
    g = "https://saddleandsundry.co.uk/guides/winter-riding/"
    posts = [{"created_time": "2026-12-01T19:00:00+0000", "link": g + "?utm_source=facebook"}]
    assert guard(posts, g + "?utm_source=facebook&x=1", t).startswith("guide posted recently")
    assert guard([{"created_time": "2026-11-20T19:00:00+0000", "link": g}], g, t) is None
    today = [{"created_time": "2026-12-10T08:00:00+0000", "link": "https://example.com/other"}]
    assert guard(today, g, t).startswith("already posted today")
    assert guard(today, g, t, force=True) is None
    assert guard([], g, t) is None
    print("selftest OK")


def main(a):
    if "--selftest" in a:
        return selftest()
    tok = os.environ.get("FB_TOKEN", "").strip()
    if not tok:
        sys.exit("FB_TOKEN not set")
    name, ptok = page_token(tok)
    if "--check" in a:
        print(f"OK: token acts as Page '{name}' ({PAGE_ID})")
        for p in recent(ptok, 5):
            print(p["created_time"][:16], p.get("link") or "-", p.get("permalink") or "")
        return
    if "--link" not in a or "--message-file" not in a:
        sys.exit(__doc__)
    link = a[a.index("--link") + 1]
    msg = open(a[a.index("--message-file") + 1], encoding="utf-8").read().strip()
    if not msg or not link.startswith("https://saddleandsundry.co.uk/"):
        sys.exit("refusing: empty message or link not on saddleandsundry.co.uk")
    why = guard(recent(ptok), link, dt.datetime.now(dt.timezone.utc).date(), force="--force" in a)
    if why:
        print(why)
        return
    r = call("POST", f"{PAGE_ID}/feed", ptok, message=msg, link=link)
    pid = r.get("id", "")
    info = call("GET", pid, ptok, fields="permalink_url") if pid else {}
    print(f"POSTED {pid} {info.get('permalink_url', '')}")


if __name__ == "__main__":
    main(sys.argv[1:])
