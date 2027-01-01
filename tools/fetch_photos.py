#!/usr/bin/env python3
"""Photo pipeline (S-46): licence-checked Unsplash photo -> static/photos/<slug>.jpg + CREDITS.md line, and a guard
that fails the build when a page, pin or post points at a photo that isn't there.

Two halves, because unsplash.com pages can't be read from the shell (bot check – never work around it):
  1. The AGENT confirms the licence with WebFetch on unsplash.com/photos/<slug> (00: "Free to use under the Unsplash
     License", not Unsplash+), and notes the photographer and the images.unsplash.com/photo-… id from that page.
  2. THIS SCRIPT does everything mechanical after that: refuses Unsplash+ / plus.unsplash.com / repeats, downloads
     from images.unsplash.com at the 00 settings with the crop done server-side (no Pillow needed), checks it really is
     a JPEG of the right size, and appends the CREDITS.md line under today's heading.

Usage
  python3 tools/fetch_photos.py add SLUG --photo photo-1767869445617-140babded4e6 --by "Greta Falk (@gretafalk)" \
      --licence "Free to use under the Unsplash License" [--shape section|hero|square|full] [--note "rug guide"]
  python3 tools/fetch_photos.py add --batch photos.json      # list of {"slug","photo","by","licence",["shape","note"]}
  python3 tools/fetch_photos.py check [--unused] [--json]    # stdlib only; build.py runs `check` (S-46)
  add … --dry-run prints the URL and CREDITS line without downloading or writing.

Shapes (imgix crop on images.unsplash.com): section 1200x675 (h2 section photos, pins, cards) · hero 1200x800 ·
square 1200x1200 · full 1200 wide, original ratio (the pre-S-46 default).
"""
import argparse
import datetime
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "static" / "photos"
CREDITS = PHOTOS / "CREDITS.md"
SHAPES = {"section": (1200, 675), "hero": (1200, 800), "square": (1200, 1200), "full": (1200, None)}
SLUG_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")                    # Unsplash page slug, e.g. NFtrHXNpCbs
PHOTO_RE = re.compile(r"^photo-\d{10,13}-[0-9a-f]{12}$")        # images.unsplash.com path, free photos only
FILE_RE = re.compile(r"^[A-Za-z0-9_-]+\.(?:jpe?g|png|webp)$")
MIN_BYTES = 15_000                                              # anything smaller is an error page or a thumbnail
JSON_SOURCES = ["tools/pins.json", "ops/instagram/posts.json"]  # + every *.json under ops/facebook


def image_url(photo, shape):
    w, h = SHAPES[shape]
    crop = f"&h={h}&fit=crop&crop=entropy" if h else "&fit=crop"
    return f"https://images.unsplash.com/{photo}?fm=jpg&q=75&w={w}{crop}"


def jpeg_size(data):
    """(width, height) from a JPEG's SOF marker, or None if it isn't a JPEG. Standard library only."""
    if data[:3] != b"\xff\xd8\xff":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        seg = int.from_bytes(data[i + 2:i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + seg
    return None


def licence_problem(text):
    t = (text or "").lower()
    if "unsplash+" in t or "plus.unsplash" in t or "unsplash plus" in t:
        return "licence text says Unsplash+ – paid licence, pick another photo"
    if "unsplash license" not in t and "unsplash licence" not in t:
        return "licence text must be the photo page's own words, e.g. 'Free to use under the Unsplash License'"
    if "free" not in t:
        return "licence text doesn't say free to use – pick another photo"
    return None


def credited():
    return CREDITS.read_text() if CREDITS.exists() else ""


def check_entry(e, credits_text):
    slug, photo = e.get("slug", ""), e.get("photo", "")
    photo = photo.rsplit("/", 1)[-1].split("?", 1)[0]          # accept a full images.unsplash.com URL too
    e["photo"] = photo
    if "plus.unsplash.com" in e.get("photo_url", "") or "plus.unsplash" in photo:
        return "plus.unsplash.com is Unsplash+ (paid) – never use it"
    if not SLUG_RE.match(slug):
        return f"slug {slug!r} isn't an 11-character Unsplash page id"
    if not PHOTO_RE.match(photo):
        return f"photo {photo!r} isn't an images.unsplash.com/photo-<digits>-<12 hex> id (Unsplash+ ids look different)"
    if not e.get("by", "").strip():
        return "--by (photographer, as shown on the photo page) is required"
    if (p := licence_problem(e.get("licence"))):
        return p
    if e.get("shape", "section") not in SHAPES:
        return f"shape must be one of {', '.join(SHAPES)}"
    if (PHOTOS / f"{slug}.jpg").exists() or f"{slug}.jpg" in credits_text:
        return f"{slug}.jpg is already in the library – reuse it (content step 7) rather than download it again"
    return None


def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "saddleandsundry-photo-pipeline/1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.headers.get("Content-Type", ""), r.read()


def verify(data, ctype, shape):
    if "image/jpeg" not in ctype:
        return f"got {ctype or 'no content type'}, not image/jpeg"
    if len(data) < MIN_BYTES:
        return f"only {len(data)} bytes – not a full photo"
    size = jpeg_size(data)
    if not size:
        return "file isn't a readable JPEG"
    w, h = SHAPES[shape]
    if size[0] != w or (h and size[1] != h):
        return f"came back {size[0]}x{size[1]}, expected {w}x{h or 'any'}"
    return None


def credits_line(e, today):
    shape = e.get("shape", "section")
    w, h = SHAPES[shape]
    note = f" – {e['note']}" if e.get("note") else ""
    return (f"- {e['slug']}.jpg – {e['by'].strip()} – unsplash.com/photos/{e['slug']} – {e['photo']} – free licence "
            f"confirmed {today} ({w}x{h or 'auto'}){note}")


def append_credits(lines, today):
    head = (f"## Downloads {today} (tools/fetch_photos.py – licence checked on each photo page via WebFetch: \"Free to "
            f"use under the Unsplash License\", not Unsplash+; downloaded from images.unsplash.com ?fm=jpg&q=75&w=1200)")
    text = credited().rstrip("\n")
    last_head = [l for l in text.splitlines() if l.startswith("## ")][-1:]
    if last_head != [head]:
        text += "\n\n" + head
    CREDITS.write_text(text + "\n" + "\n".join(lines) + "\n")


def cmd_add(a):
    if a.batch:
        entries = json.loads(Path(a.batch).read_text())
    else:
        if not a.slug:
            sys.exit("add needs SLUG (or --batch FILE)")
        entries = [{"slug": a.slug, "photo": a.photo or "", "by": a.by or "", "licence": a.licence or "",
                    "shape": a.shape, "note": a.note}]
    today = a.date or datetime.date.today().strftime("%-d %b %Y")
    credits_text, done, failed = credited(), [], 0
    for e in entries:
        e.setdefault("shape", "section")
        if (p := check_entry(e, credits_text + "\n".join(done))):
            print(f"FAIL {e.get('slug', '?')}: {p}")
            failed += 1
            continue
        url = image_url(e["photo"], e["shape"])
        line = credits_line(e, today)
        if a.dry_run:
            print(f"DRY  {e['slug']}: would download {url}\n     and log: {line}")
            done.append(line)
            continue
        try:
            ctype, data = download(url)
        except (urllib.error.URLError, OSError) as err:
            print(f"FAIL {e['slug']}: download failed ({err}) – retry once next run; never fetch it another way")
            failed += 1
            continue
        if (p := verify(data, ctype, e["shape"])):
            print(f"FAIL {e['slug']}: {p}")
            failed += 1
            continue
        (PHOTOS / f"{e['slug']}.jpg").write_bytes(data)
        done.append(line)
        print(f"ok   {e['slug']}.jpg – {len(data) // 1024} KB, {jpeg_size(data)[0]}x{jpeg_size(data)[1]}")
    if done and not a.dry_run:
        append_credits(done, today)
        print(f"logged {len(done)} line(s) in static/photos/CREDITS.md")
    print(f"{len(done)} added, {failed} failed" + (" (dry run – nothing written)" if a.dry_run else ""))
    return 1 if failed else 0


def json_refs(path):
    out = []

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str) and FILE_RE.match(x):
            out.append(x)
    try:
        walk(json.loads(path.read_text() or "null"))
    except json.JSONDecodeError as err:
        print(f"WARN {path.relative_to(ROOT)} isn't valid JSON ({err}) – photo refs not checked")
    return out


def references():
    """{photo file: [where it is used]} from pages (img src, css url, hero: front-matter) and pin/post JSON."""
    refs = {}
    for p in sorted((ROOT / "content").rglob("*.html")):
        text = p.read_text()
        names = re.findall(r"/photos/([A-Za-z0-9_.-]+\.(?:jpe?g|png|webp))", text)
        names += re.findall(r"^hero:\s*(\S+\.(?:jpe?g|png|webp))\s*$", text, flags=re.M)
        for n in names:
            refs.setdefault(n, []).append(str(p.relative_to(ROOT)))
    sources = [ROOT / s for s in JSON_SOURCES] + sorted((ROOT / "ops" / "facebook").glob("**/*.json"))
    for s in sources:
        if s.exists():
            for n in json_refs(s):
                refs.setdefault(n, []).append(str(s.relative_to(ROOT)))
    return refs


def cmd_check(a):
    refs, credits_text = references(), credited()
    files = {p.name for p in PHOTOS.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")}
    missing = {n: w for n, w in refs.items() if n not in files}
    not_jpeg = sorted(n for n in files if n.endswith(".jpg") and not jpeg_size((PHOTOS / n).read_bytes()[:65536]))
    uncredited = sorted(n for n in files if n.endswith(".jpg") and Path(n).stem not in credits_text)
    unused = sorted(files - set(refs))
    if a.json:
        print(json.dumps({"missing": missing, "not_jpeg": not_jpeg, "uncredited": uncredited, "unused": unused,
                          "photos": len(files), "referenced": len(refs)}, indent=1))
    else:
        for n, where in sorted(missing.items()):
            print(f"FAIL missing photo static/photos/{n} – used in {', '.join(sorted(set(where)))}")
        for n in not_jpeg:
            print(f"FAIL static/photos/{n} isn't a readable JPEG")
        for n in uncredited:
            print(f"WARN static/photos/{n} has no CREDITS.md line – add photographer + licence check")
        if a.unused:
            print(f"unused ({len(unused)} – free for new pins/posts, content step 7): {' '.join(unused) or 'none'}")
        print(f"Photo check: {len(files)} photos, {len(refs)} referenced, {len(missing)} missing, "
              f"{len(not_jpeg)} broken, {len(uncredited)} uncredited")
    return 1 if missing or not_jpeg else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ad = sub.add_parser("add")
    ad.add_argument("slug", nargs="?")
    ad.add_argument("--photo", help="images.unsplash.com photo-… id (or full URL) from the photo page")
    ad.add_argument("--by", help="photographer as shown on the photo page")
    ad.add_argument("--licence", help="licence words copied from the WebFetch of the photo page")
    ad.add_argument("--shape", default="section", choices=list(SHAPES))
    ad.add_argument("--note")
    ad.add_argument("--batch")
    ad.add_argument("--date", help="date for the CREDITS line (default today, e.g. '1 Jan 2027')")
    ad.add_argument("--dry-run", action="store_true")
    ck = sub.add_parser("check")
    ck.add_argument("--unused", action="store_true")
    ck.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    return cmd_add(a) if a.cmd == "add" else cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
