#!/usr/bin/env python3
"""Affiliate + source link checker (automation backlog, 8 Dec 2026 – register S-35).

Reads the BUILT site (docs/, so run `python3 build.py` first) and checks every outbound link on every page:
Awin deep links (decoded from awin1.com/cread.php ... &ued=), Amazon search links and plain source links (BHS,
BETA, brand pages). Replaces the manual "open every retailer link" pass in content runs and the daily operator.

Usage:
  python3 tools/check_links.py                  # structure + live fetch of every Awin destination and source link
  python3 tools/check_links.py --offline        # structure only, no network (what build.py runs)
  python3 tools/check_links.py --guide <slug>   # one page only (content run, step 16) – slug = file name stem
  python3 tools/check_links.py --json out.json  # also write every result as JSON (for reports)
  python3 tools/check_links.py --no-sources     # live-check affiliate links only (faster)

Structure checks (offline; FAIL stops build.py):
  1. Awin: awinaffid is ours (build.py AWIN_PUBLISHER); merchant id is in MERCHANTS below; destination host belongs
     to that merchant (else the click is credited to the wrong programme or none); destination is https; no region
     path (/de/, /us/, /eu/ ...) and no ?page= listing URL.  WARN: links to a programme that is not "approved" earn
     nothing (rejected = WARN with "add an Amazon alternative"; pending = counted in the summary only).
  2. Amazon: amazon.co.uk only, has tag=<our AMAZON_TAG>, non-empty search query.
Live checks (default; network):
  3. Every unique Awin destination is fetched (redirects followed):
     FAIL – 404/410; soft 404 ("page not found" title); a product page (/products/, /p/, -p123 ...) that now
     redirects to a different page (brand page, collection, home – 9 GS products died this way, S-05);
     any page that now redirects to the home page.
     WARN – other redirects to a different path (check it's still the right page); 403/429/5xx/timeout (could not
     verify – re-run later); product page that looks sold out.
     OK – a redirect that only adds a region prefix (the cloud shell is not in the UK, e.g. lemieux.com -> /us/).
  4. Every unique source link: 404/410 or soft 404 = WARN (fix or replace the source; a safety claim without a
     working BHS/BETA/British Equestrian source must come out – 00 rules).
  Amazon search pages are NOT fetched: amazon.co.uk answers cloud IPs with a bot wall (HTTP 202/503).
Exit code 1 on any FAIL.

Update MERCHANTS when a programme is approved/rejected (the CEO run checks Awin weekly) or a new one is added.
"""
import argparse
import concurrent.futures as cf
import html
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUR_HOSTS = {"saddleandsundry.co.uk", "www.saddleandsundry.co.uk"}

# Awin programmes: id -> (name, hosts the deep link may point at, status). Status: approved / pending / rejected.
# 00-standing-context.md "Awin". Last status change: Naylors rejected 3 Dec 2026; others pending as of 7 Dec 2026.
MERCHANTS = {
    "49229": ("GS Equestrian", {"gsequestrian.co.uk", "www.gsequestrian.co.uk"}, "pending"),
    "112474": ("Naylors", {"naylors.com", "www.naylors.com"}, "rejected"),
    "112598": ("LeMieux UK", {"lemieux.com", "www.lemieux.com"}, "pending"),
    # "117311": TRI Equestrian – add with its host once approved AND confirmed to ship to the UK (00).
}

REGION = re.compile(r"^/(us|de|fr|eu|ie|nl|es|it|au|ca|row|int|en-us|en-gb|en-ie|uk-en|us-en)(/|$)", re.I)
PRODUCT = re.compile(r"(/products?/|/p/|/dp/|-p\d+(\.html)?$|/item/)", re.I)
SOFT404 = re.compile(r"<title[^>]*>[^<]*(page not found|not found|404|cannot be found|no longer available)",
                     re.I)
SOLD_OUT = re.compile(r"(schema\.org/OutOfStock|\"available\"\s*:\s*false|>\s*sold out\s*<)", re.I)
IN_STOCK = re.compile(r"(schema\.org/InStock|\"available\"\s*:\s*true)", re.I)
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 "
      "SaddleAndSundryLinkCheck/1.0 (+https://saddleandsundry.co.uk)")


def build_constants():
    src = (ROOT / "build.py").read_text()
    tag = re.search(r'^AMAZON_TAG = "([^"]+)"', src, re.M).group(1)
    pub = re.search(r'^AWIN_PUBLISHER = "([^"]+)"', src, re.M).group(1)
    return tag, pub


def links_in(page):
    """Every external <a href> in a built page: (url, label)."""
    out = []
    for m in re.finditer(r'<a\s[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', page.read_text(), re.S):
        url = html.unescape(m.group(1))
        label = re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip()
        if urllib.parse.urlsplit(url).hostname not in OUR_HOSTS:
            out.append((url, label))
    return out


def norm_path(p):
    return (p.rstrip("/") or "/").lower()


def structure(pages, tag, pub):
    """Offline checks. Returns problems [(level, page, msg)], awin targets {dest: [pages]}, sources {url: [pages]}."""
    probs, awin, sources, counts = [], defaultdict(list), defaultdict(list), defaultdict(int)
    for page in pages:
        name = str(page.relative_to(DOCS))
        for url, label in links_in(page):
            u = urllib.parse.urlsplit(url)
            host = (u.hostname or "").lower()
            q = urllib.parse.parse_qs(u.query)
            if host.endswith("awin1.com"):
                mid, aff, dest = (q.get(k, [""])[0] for k in ("awinmid", "awinaffid", "ued"))
                counts["awin"] += 1
                if aff != pub:
                    probs.append(("FAIL", name, f"Awin link with awinaffid={aff!r}, not ours ({pub}): {label}"))
                if mid not in MERCHANTS:
                    probs.append(("FAIL", name, f"unknown Awin merchant {mid} – add it to MERCHANTS in "
                                                f"tools/check_links.py once checked: {dest}"))
                    continue
                mname, hosts, status = MERCHANTS[mid]
                d = urllib.parse.urlsplit(dest)
                if d.scheme != "https":
                    probs.append(("FAIL", name, f"{mname} destination is not https: {dest}"))
                if (d.hostname or "").lower() not in hosts:
                    probs.append(("FAIL", name, f"{mname} ({mid}) link points at {d.hostname} – wrong merchant id "
                                                f"or wrong shop: {dest}"))
                if REGION.match(d.path):
                    probs.append(("FAIL", name, f"{mname} destination has a region path {d.path.split('/')[1]!r} "
                                                f"– use the UK URL: {dest}"))
                if "page=" in d.query:
                    probs.append(("FAIL", name, f"{mname} destination is a paged listing (?page=) – link page 1 or "
                                                f"the product: {dest}"))
                if status == "rejected":
                    probs.append(("WARN", name, f"{mname} rejected us on Awin – this link earns nothing; keep it for "
                                                f"readers only if useful and add an Amazon alternative: {label}"))
                counts[f"awin-{status}"] += 1
                awin[dest].append(name)
            elif "amazon." in host:
                counts["amazon"] += 1
                if host not in ("www.amazon.co.uk", "amazon.co.uk"):
                    probs.append(("FAIL", name, f"Amazon link not on amazon.co.uk ({host}): {url}"))
                if q.get("tag", [""])[0] != tag:
                    probs.append(("FAIL", name, f"Amazon link without tag={tag} (earns nothing): {url}"))
                if u.path.startswith("/s") and not q.get("k", [""])[0].strip():
                    probs.append(("FAIL", name, f"Amazon search link with an empty query: {url}"))
            else:
                counts["source"] += 1
                sources[url].append(name)
    return probs, awin, sources, counts


def fetch(url, timeout=20):
    """GET with redirects followed. Returns (status, final_url, body_head or error text)."""
    # No Accept-Language: Shopify Markets (GS Equestrian) geo-redirects a cloud IP that sends one to its US store.
    # localization=GB asks Shopify shops for the UK store directly.
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cookie": "localization=GB; cart_currency=GBP",
                                               "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.geturl(), r.read(400_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code >= 500 and attempt == 1:
                continue
            return e.code, e.geturl() or url, ""
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            if attempt == 2:
                return 0, url, str(getattr(e, "reason", e))
    return 0, url, "no response"


def judge_affiliate(dest, status, final, body):
    """(level, message) for one Awin destination."""
    o, f = urllib.parse.urlsplit(dest), urllib.parse.urlsplit(final)
    op, fp = norm_path(o.path), norm_path(f.path)
    fp_noregion = norm_path(REGION.sub("/", f.path))
    if status in (404, 410):
        return "FAIL", f"dead link (HTTP {status})"
    if status == 0:
        return "WARN", f"could not fetch ({body[:80]}) – re-run later"
    if status in (401, 403, 429) or status >= 500:
        return "WARN", f"HTTP {status} – shop blocked the check or is down; could not verify"
    if body and SOFT404.search(body):
        return "FAIL", f"soft 404 – page says not found (final URL {final})"
    oh, fh = ((x.hostname or "").lower().removeprefix("www.") for x in (o, f))
    if fh != oh:
        sub = fh.split(".", 1)[0]
        brand = lambda h: h.split(".")[-3] if h.count(".") >= 2 and len(h.split(".")[-2]) <= 3 else h.split(".")[-2]
        if REGION.match("/" + sub + "/") and brand(fh) == brand(oh) and norm_path(f.path) == op:
            return "OK", f"geo redirect only ({fh}) – cloud shell is not in the UK"
        return "WARN", f"redirects to another site: {final}"
    if fp != op:
        if fp_noregion == op:
            return "OK", f"geo redirect only ({f.path.split('/')[1]}) – cloud shell is not in the UK"
        if fp_noregion == "/" and op != "/":
            return "FAIL", f"now redirects to the shop's home page ({final}) – page gone, find the new URL"
        if PRODUCT.search(o.path):
            return "FAIL", f"product page gone – now redirects to {final} (pick a live product or a category)"
        return "WARN", f"redirects to a different page: {final} – check it is still what the guide describes"
    if PRODUCT.search(o.path) and body and SOLD_OUT.search(body) and not IN_STOCK.search(body):
        return "WARN", "product looks sold out – consider another product or the category page"
    return "OK", ""


def judge_source(url, status, final, body):
    if status in (404, 410):
        return "WARN", f"source link dead (HTTP {status}) – replace the source; drop a safety claim it supported"
    if status == 200 and body and SOFT404.search(body):
        return "WARN", f"source link soft 404 (page says not found: {final})"
    if status == 0 or status in (401, 403, 429) or status >= 500:
        return "INFO", f"source not verified (HTTP {status or 'no response'})"
    o, f = urllib.parse.urlsplit(url), urllib.parse.urlsplit(final)
    if norm_path(REGION.sub("/", f.path)) == "/" and norm_path(o.path) != "/":
        return "WARN", f"source now redirects to the site's home page ({final}) – find the new page"
    return "OK", ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="structure checks only (no network)")
    ap.add_argument("--guide", help="check one page: slug (file stem) of a built page")
    ap.add_argument("--json", help="write all results to this JSON file")
    ap.add_argument("--no-sources", action="store_true", help="live-check affiliate links only")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()

    if not DOCS.exists():
        sys.exit("FAIL docs/ not built – run python3 build.py first")
    pages = sorted(DOCS.rglob("*.html"))
    pages = [p for p in pages if "social" not in p.parts and "tools" not in p.parts]
    if a.guide:
        pages = [p for p in pages if p.stem == a.guide]
        if not pages:
            sys.exit(f"FAIL no built page named {a.guide}.html in docs/ – check the slug and build first")
    tag, pub = build_constants()
    probs, awin, sources, counts = structure(pages, tag, pub)
    results = []

    if not a.offline:
        jobs = [("affiliate", u) for u in awin] + ([] if a.no_sources else [("source", u) for u in sources])
        with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(fetch, u): (kind, u) for kind, u in jobs}
            for fu in cf.as_completed(futs):
                kind, u = futs[fu]
                st, final, body = fu.result()
                lvl, msg = (judge_affiliate if kind == "affiliate" else judge_source)(u, st, final, body)
                where = sorted(set((awin if kind == "affiliate" else sources)[u]))
                results.append({"kind": kind, "url": u, "status": st, "final": final, "level": lvl,
                                "message": msg, "pages": where})
                if lvl in ("FAIL", "WARN"):
                    probs.append((lvl, ", ".join(where), f"{msg} – {u}"))
        # A shop that answers 403/429 to EVERY link blocks cloud checks: one line per host instead of one per link.
        byhost = defaultdict(list)
        for r in results:
            byhost[urllib.parse.urlsplit(r["url"]).hostname].append(r)
        for host, rs in byhost.items():
            if len(rs) >= 2 and all(r["status"] in (401, 403, 429) for r in rs):
                probs[:] = [p for p in probs if urllib.parse.urlsplit(p[2].rsplit(" – ", 1)[-1]).hostname != host]
                probs.append(("WARN", f"{len(rs)} links", f"{host} blocks checks from the cloud (HTTP "
                                                          f"{rs[0]['status']}) – not verified this run; open one "
                                                          f"in a browser if it matters – {rs[0]['url']}"))

    # Rejected-programme WARNs are one per link; fold them to one line per page so real problems stay visible.
    folded, rej = [], defaultdict(int)
    for lvl, page, msg in probs:
        if msg.startswith("Naylors rejected") or " rejected us on Awin" in msg:
            rej[(page, msg.split(" rejected")[0])] += 1
        else:
            folded.append((lvl, page, msg))
    for (page, mname), n in sorted(rej.items()):
        folded.append(("WARN", page, f"{n} link(s) to {mname}, which rejected us on Awin – they earn nothing; make "
                                     f"sure each has an Amazon/approved-retailer alternative"))

    order = {"FAIL": 0, "WARN": 1}
    for lvl, page, msg in sorted(folded, key=lambda x: (order[x[0]], x[1])):
        print(f"{lvl} {page}: {msg}")
    fails = sum(1 for p in folded if p[0] == "FAIL")
    warns = sum(1 for p in folded if p[0] == "WARN")
    live = "" if a.offline else (
        f"; live: {sum(1 for r in results if r['kind'] == 'affiliate')} Awin destinations, "
        f"{sum(1 for r in results if r['kind'] == 'source')} sources fetched, "
        f"{sum(1 for r in results if r['level'] == 'OK')} OK")
    print(f"check_links: {len(pages)} pages, {counts['awin']} Awin links ({counts['awin-pending']} pending, "
          f"{counts['awin-rejected']} rejected, {counts['awin-approved']} approved programmes), "
          f"{counts['amazon']} Amazon, {counts['source']} source links{live} – {fails} FAIL, {warns} WARN")
    if a.json:
        Path(a.json).write_text(json.dumps({"problems": folded, "results": results, "counts": counts}, indent=1))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
