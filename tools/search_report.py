#!/usr/bin/env python3
"""Search data report (register S-58, 27 Dec 2026): Google Search Console + Bing Webmaster Tools, read-only.

  python3 tools/search_report.py saddleandsundry.co.uk            # both engines, 28 days v the 28 before
  python3 tools/search_report.py loopandfader.co.uk --limit 20    # any site (sister teams copy this file as is)
  python3 tools/search_report.py saddleandsundry.co.uk --dry-run  # mocked responses, no keys, no network

Prints a markdown block for the Sunday review's seo report. Standard library only. Writes NOTHING to disk.

Credentials come only from environment values set in the task prompt (never the repo):
  GSC_SA_KEY    the Google service account's JSON key file contents (raw JSON, or the same base64-encoded)
  BING_API_KEY  the Bing Webmaster Tools API key
Either may be missing: that engine prints one "not set up" line and the other still runs.
Google property: the Domain property  sc-domain:<site>  (override with --gsc-property).
Bing site:       https://<site>/                          (override with --bing-site).
Google data lags 2-3 days, so the 28-day window ends 3 days ago (--end YYYY-MM-DD to change).
Exit code 0 unless every engine that has a key failed (then 1), so a review run can see a broken key.
"""
import argparse, base64, datetime as dt, hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
GSC_API = "https://www.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query"
TOKEN_URL = "https://oauth2.googleapis.com/token"
BING_API = "https://ssl.bing.com/webmaster/api.svc/json/{method}?siteUrl={site}&apikey={key}"


# ---------- HTTP (replaceable for the dry run) ----------
class ApiError(Exception):
    pass


def http_json(method, url, body=None, headers=None, form=False):
    data = None
    headers = dict(headers or {})
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        detail = " ".join(e.read().decode(errors="replace").split())[:300]
        raise ApiError(f"HTTP {e.code}: {detail}") from None
    except urllib.error.URLError as e:
        raise ApiError(f"network error: {e.reason}") from None


# ---------- RS256 signing, pure Python (no pip installs in cloud runs or Actions) ----------
def _der(buf, i):
    tag, ln = buf[i], buf[i + 1]
    i += 2
    if ln & 0x80:
        n = ln & 0x7F
        ln = int.from_bytes(buf[i:i + n], "big")
        i += n
    return tag, buf[i:i + ln], i + ln


def _der_seq(buf):
    out, i = [], 0
    while i < len(buf):
        tag, val, i = _der(buf, i)
        out.append((tag, val))
    return out


def rsa_key_from_pem(pem):
    """PKCS#8 ("BEGIN PRIVATE KEY", Google's format) or PKCS#1 ("BEGIN RSA PRIVATE KEY") -> (n, d)."""
    b64 = "".join(l for l in pem.strip().splitlines() if not l.startswith("-----"))
    der = base64.b64decode(b64)
    _, body, _ = _der(der, 0)
    items = _der_seq(body)
    if len(items) == 3 and items[2][0] == 0x04:          # PKCS#8 wrapper -> inner RSAPrivateKey
        _, body, _ = _der(items[2][1], 0)
        items = _der_seq(body)
    ints = [int.from_bytes(v, "big") for t, v in items if t == 0x02]
    return ints[1], ints[3]                               # version, n, e, d, ...


SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def rs256(msg, key):
    n, d = key
    k = (n.bit_length() + 7) // 8
    t = SHA256_PREFIX + hashlib.sha256(msg).digest()
    em = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return pow(int.from_bytes(em, "big"), d, n).to_bytes(k, "big")


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def load_sa(raw):
    raw = raw.strip()
    if not raw.startswith("{"):
        raw = base64.b64decode(raw).decode()
    sa = json.loads(raw)
    for f in ("client_email", "private_key"):
        if f not in sa:
            raise ApiError(f"GSC_SA_KEY has no {f} – is it the service account's JSON key?")
    return sa


def google_token(sa, http, key=None, now=None):
    now = int(now or time.time())
    head = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claim = b64url(json.dumps({"iss": sa["client_email"], "scope": GSC_SCOPE, "aud": TOKEN_URL,
                               "iat": now, "exp": now + 3600}).encode())
    signing = f"{head}.{claim}".encode()
    sig = b64url(rs256(signing, key or rsa_key_from_pem(sa["private_key"])))
    r = http("POST", TOKEN_URL, {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                 "assertion": f"{head}.{claim}.{sig}"}, form=True)
    if not r or "access_token" not in r:
        raise ApiError("no access_token in token response")
    return r["access_token"]


# ---------- windows and formatting ----------
def windows(end, days):
    cur = (end - dt.timedelta(days=days - 1), end)
    prev = (cur[0] - dt.timedelta(days=days), cur[0] - dt.timedelta(days=1))
    return cur, prev


def pct(x):
    return f"{x * 100:.1f}%"


def delta(a, b):
    d = a - b
    return f"+{d}" if d > 0 else (str(d) if d else "0")


def short(key, site):
    key = re.sub(rf"^https?://(www\.)?{re.escape(site)}", "", key) or "/"
    return key.replace("|", "\\|")[:70]


def table(rows, prev, site, limit, label):
    rows = sorted(rows.items(), key=lambda kv: (-kv[1]["impressions"], -kv[1]["clicks"], kv[0]))[:limit]
    out = [f"| {label} | Clicks | Impr. | CTR | Pos. | Impr. v prev |", "|---|---:|---:|---:|---:|---:|"]
    for k, m in rows:
        p = prev.get(k, {"impressions": 0})
        ctr = m["clicks"] / m["impressions"] if m["impressions"] else 0
        out.append(f"| {short(k, site)} | {m['clicks']} | {m['impressions']} | {pct(ctr)} | "
                   f"{m['position']:.1f} | {delta(m['impressions'], p['impressions'])} |")
    if not rows:
        out.append("| (no rows yet) | | | | | |")
    return out


def totals_table(cur, prev):
    def ctr(m):
        return m["clicks"] / m["impressions"] if m["impressions"] else 0
    return ["| Total | This 28 days | Previous 28 | Change |", "|---|---:|---:|---:|",
            f"| Clicks | {cur['clicks']} | {prev['clicks']} | {delta(cur['clicks'], prev['clicks'])} |",
            f"| Impressions | {cur['impressions']} | {prev['impressions']} | "
            f"{delta(cur['impressions'], prev['impressions'])} |",
            f"| CTR | {pct(ctr(cur))} | {pct(ctr(prev))} | |",
            f"| Avg position | {cur['position']:.1f} | {prev['position']:.1f} | |"]


# ---------- Google ----------
def gsc_period(http, token, prop, start, end, dims, limit=1000):
    url = GSC_API.format(site=urllib.parse.quote(prop, safe=""))
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": dims,
            "rowLimit": limit, "type": "web"}
    r = http("POST", url, body, headers={"Authorization": f"Bearer {token}"}) or {}
    out = {}
    for row in r.get("rows", []):
        k = row["keys"][0] if row.get("keys") else "_total"
        out[k] = {"clicks": int(row.get("clicks", 0)), "impressions": int(row.get("impressions", 0)),
                  "position": float(row.get("position", 0))}
    return out


def google_report(site, args, http, key=None):
    raw = os.environ.get("GSC_SA_KEY", "")
    if not raw:
        return None, ["**Google Search Console:** not set up – GSC_SA_KEY is not in this task's environment (S-58)."]
    sa = load_sa(raw)
    token = google_token(sa, http, key=key)
    prop = args.gsc_property or f"sc-domain:{site}"
    cur, prev = windows(args.end, args.days)
    zero = {"clicks": 0, "impressions": 0, "position": 0.0}
    try:
        t_cur = gsc_period(http, token, prop, *cur, []).get("_total", zero)
    except ApiError as e:
        if "sufficient permission" in str(e):
            return True, [f"**Google Search Console:** FAILED – the service account {sa['client_email']} has no access "
                          f"to {prop} yet. Fix: Search Console → that property → Settings → Users and permissions → "
                          "Add user → that email → Restricted (Google's 'Failed to add user' bug for new service "
                          "accounts can delay this – retry later). List it for Dylan.", ""]
        raise
    t_prev = gsc_period(http, token, prop, *prev, []).get("_total", zero)
    lines = [f"### Google Search Console – {prop}, {cur[0]} to {cur[1]} (v {prev[0]} to {prev[1]})", ""]
    lines += totals_table(t_cur, t_prev) + [""]
    for dim, label in (("query", "Query"), ("page", "Page")):
        lines += table(gsc_period(http, token, prop, *cur, [dim]), gsc_period(http, token, prop, *prev, [dim]),
                       site, args.limit, label) + [""]
    return True, lines


# ---------- Bing ----------
def bing_date(s):
    m = re.match(r"/Date\((-?\d+)", str(s))
    if m:
        return dt.datetime.fromtimestamp(int(m.group(1)) / 1000, dt.timezone.utc).date()
    return dt.date.fromisoformat(str(s)[:10])


def bing_agg(rows, keyname, start, end):
    out = {}
    for r in rows or []:
        if not (start <= bing_date(r.get("Date")) <= end):
            continue
        k = r.get(keyname, "")
        m = out.setdefault(k, {"clicks": 0, "impressions": 0, "_pos": 0.0})
        imp = int(r.get("Impressions", 0))
        m["clicks"] += int(r.get("Clicks", 0))
        m["impressions"] += imp
        m["_pos"] += float(r.get("AvgImpressionPosition", 0) or 0) * imp
    for m in out.values():
        m["position"] = m.pop("_pos") / m["impressions"] if m["impressions"] else 0.0
    return out


def bing_total(agg):
    c = sum(m["clicks"] for m in agg.values())
    i = sum(m["impressions"] for m in agg.values())
    p = sum(m["position"] * m["impressions"] for m in agg.values()) / i if i else 0.0
    return {"clicks": c, "impressions": i, "position": p}


def bing_report(site, args, http):
    key = os.environ.get("BING_API_KEY", "")
    if not key:
        return None, ["**Bing Webmaster Tools:** not set up – BING_API_KEY is not in this task's environment (S-58)."]
    bsite = args.bing_site or f"https://{site}/"
    cur, prev = windows(args.end, args.days)
    lines = [f"### Bing Webmaster Tools – {bsite}, {cur[0]} to {cur[1]} (v {prev[0]} to {prev[1]})",
             "Bing buckets its stats by week, so the edges of each window are approximate.", ""]
    data = {}
    for method, keyname in (("GetQueryStats", "Query"), ("GetPageStats", "Query")):
        url = BING_API.format(method=method, site=urllib.parse.quote(bsite, safe=""), key=urllib.parse.quote(key))
        try:
            rows = (http("GET", url) or {}).get("d") or []
        except ApiError as e:
            raise ApiError(str(e).replace(key, "***")) from None
        data[method] = (bing_agg(rows, keyname, *cur), bing_agg(rows, keyname, *prev))
    q_cur, q_prev = data["GetQueryStats"]
    lines += totals_table(bing_total(q_cur), bing_total(q_prev)) + [""]
    lines += table(q_cur, q_prev, site, args.limit, "Query") + [""]
    p_cur, p_prev = data["GetPageStats"]          # GetPageStats puts the page URL in the "Query" field
    lines += table(p_cur, p_prev, site, args.limit, "Page") + [""]
    return True, lines


# ---------- dry run: canned responses in the real APIs' shapes ----------
def mock_http(site):
    calls = []

    def http(method, url, body=None, headers=None, form=False):
        calls.append((method, url.split("?")[0], body))
        if url == TOKEN_URL:
            assert body["grant_type"].endswith("jwt-bearer") and body["assertion"].count(".") == 2
            return {"access_token": "mock-token", "expires_in": 3599, "token_type": "Bearer"}
        if url.startswith("https://www.googleapis.com/"):
            assert headers["Authorization"] == "Bearer mock-token"
            assert "sc-domain%3A" in url or "https%3A" in url
            recent = body["startDate"] >= (args_end - dt.timedelta(days=27)).isoformat()
            f = 3 if recent else 1
            if not body["dimensions"]:
                return {"rows": [{"clicks": 4 * f, "impressions": 210 * f, "ctr": 0.02, "position": 18.4}]}
            if body["dimensions"] == ["query"]:
                return {"rows": [{"keys": ["riding hat standards uk"], "clicks": 2 * f, "impressions": 90 * f,
                                  "ctr": 0.022, "position": 11.2},
                                 {"keys": ["how to measure a horse for a rug"], "clicks": f, "impressions": 60 * f,
                                  "ctr": 0.016, "position": 14.9}]}
            return {"rows": [{"keys": [f"https://{site}/guides/riding-hat-standards-when-to-replace-uk.html"],
                              "clicks": 2 * f, "impressions": 120 * f, "ctr": 0.017, "position": 12.0}]}
        if "ssl.bing.com" in url:
            assert "apikey=" in url
            wk = lambda days: f"/Date({int(dt.datetime.combine(args_end - dt.timedelta(days=days), dt.time()).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)}-0800)/"
            if "GetQueryStats" in url:
                return {"d": [{"__type": "QueryStats:#Microsoft.Bing.Webmaster.Api", "Query": "jodhpurs v breeches",
                               "Clicks": 1, "Impressions": 30, "AvgImpressionPosition": 9, "AvgClickPosition": 8,
                               "Date": wk(d)} for d in (3, 10, 17, 40)]}
            return {"d": [{"Query": f"https://{site}/guides/jodhpurs-vs-breeches.html", "Clicks": 1,
                           "Impressions": 25, "AvgImpressionPosition": 10, "AvgClickPosition": 9,
                           "Date": "2026-12-20T00:00:00-08:00"}]}
        raise AssertionError("unexpected URL " + url)

    http.calls = calls
    return http


def toy_rsa():
    """Throwaway 1024-bit key for the dry run (no real key exists yet). Fixed primes would also do."""
    import random
    rnd = random.Random(58)

    def prime(bits):
        while True:
            c = rnd.getrandbits(bits) | (1 << bits - 1) | 1
            if all(pow(a, c - 1, c) == 1 for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)):
                return c
    e = 65537
    while True:
        p, q = prime(512), prime(512)
        phi = (p - 1) * (q - 1)
        if p != q and phi % e:
            return p * q, pow(e, -1, phi), e


args_end = None


def main(argv=None):
    global args_end
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("site", help="bare domain, e.g. saddleandsundry.co.uk")
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--limit", type=int, default=15, help="rows per query/page table")
    ap.add_argument("--end", type=dt.date.fromisoformat, default=dt.date.today() - dt.timedelta(days=3))
    ap.add_argument("--gsc-property", help="default sc-domain:<site>")
    ap.add_argument("--bing-site", help="default https://<site>/")
    ap.add_argument("--only", choices=["google", "bing"])
    ap.add_argument("--dry-run", action="store_true", help="mocked API responses; no keys, no network")
    args = ap.parse_args(argv)
    args.site = re.sub(r"^https?://|/$", "", args.site).removeprefix("www.")
    args_end = args.end
    http, key = http_json, None
    if args.dry_run:
        http = mock_http(args.site)
        n, d, _ = toy_rsa()
        key = (n, d)
        os.environ.setdefault("GSC_SA_KEY", json.dumps({"client_email": "dry-run@example.iam.gserviceaccount.com",
                                                        "private_key": "(unused in dry run)"}))
        os.environ.setdefault("BING_API_KEY", "dry-run-key")

    print(f"## Search data – {args.site} (tools/search_report.py, {dt.date.today()}"
          f"{', DRY RUN – mocked numbers' if args.dry_run else ''})\n")
    tried = failed = 0
    for name, fn in (("google", lambda: google_report(args.site, args, http, key)),
                     ("bing", lambda: bing_report(args.site, args, http))):
        if args.only and args.only != name:
            continue
        try:
            ok, lines = fn()
            tried += ok is True
        except (ApiError, ValueError, KeyError) as e:
            tried += 1
            failed += 1
            lines = [f"**{'Google Search Console' if name == 'google' else 'Bing Webmaster Tools'}:** FAILED – {e}", ""]
        print("\n".join(lines))
    if args.dry_run:
        print(f"_Dry run: {len(http.calls)} mocked API calls, JWT signed with a throwaway key._")
    return 1 if tried and failed == tried else 0


if __name__ == "__main__":
    sys.exit(main())
