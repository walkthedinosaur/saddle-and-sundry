#!/usr/bin/env python3
"""Checks for tools/search_report.py (S-58). Run:  python3 tools/test_search_report.py
The PEM/signature check needs the `cryptography` package (present in cloud runs); it is skipped if missing."""
import contextlib, datetime as dt, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_report as sr


def run(argv, env):
    old = {k: os.environ.pop(k, None) for k in ("GSC_SA_KEY", "BING_API_KEY")}
    os.environ.update(env)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            code = sr.main(argv)
    finally:
        for k in ("GSC_SA_KEY", "BING_API_KEY"):
            os.environ.pop(k, None)
            if old[k] is not None:
                os.environ[k] = old[k]
    return code, buf.getvalue()


def test_signature_matches_google_key_format():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
    except ImportError:
        print("skip: cryptography not installed")
        return
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for fmt in (serialization.PrivateFormat.PKCS8, serialization.PrivateFormat.TraditionalOpenSSL):
        pem = k.private_bytes(serialization.Encoding.PEM, fmt, serialization.NoEncryption()).decode()
        msg = b"header.claims"
        sig = sr.rs256(msg, sr.rsa_key_from_pem(pem))
        k.public_key().verify(sig, msg, padding.PKCS1v15(), hashes.SHA256())   # raises if wrong
    # full token exchange with a real-format key and a fake token endpoint
    pem = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                          serialization.NoEncryption()).decode()
    sa = {"client_email": "x@p.iam.gserviceaccount.com", "private_key": pem}
    seen = {}

    def http(method, url, body=None, headers=None, form=False):
        seen.update(body)
        return {"access_token": "t"}
    assert sr.google_token(sa, http, now=1_800_000_000) == "t"
    h, c, s = seen["assertion"].split(".")
    import base64
    pad = lambda x: base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))
    claims = json.loads(pad(c))
    assert claims["scope"] == sr.GSC_SCOPE and claims["aud"] == sr.TOKEN_URL and claims["exp"] - claims["iat"] == 3600
    k.public_key().verify(pad(s), f"{h}.{c}".encode(), padding.PKCS1v15(), hashes.SHA256())
    print("ok: RS256 JWT verifies against PKCS#8 and PKCS#1 keys")


def test_dry_run_all_sites():
    for site in ("saddleandsundry.co.uk", "loopandfader.co.uk", "sister-site.example.co.uk"):
        code, out = run([site, "--dry-run", "--end", "2026-12-24"], {})
        assert code == 0, out
        assert f"sc-domain:{site}" in out and f"https://{site}/" in out
        assert "| Clicks | 12 | 4 | +8 |" in out, out            # Google totals, current v previous
        assert "| riding hat standards uk | 6 | 270 |" in out
        assert "| /guides/riding-hat-standards-when-to-replace-uk.html |" in out
        assert "| jodhpurs v breeches | 3 | 90 |" in out        # Bing: 3 weekly rows in window, 1 in the previous
        assert "| Impressions | 90 | 30 | +60 |" in out
    print("ok: dry run for all three sites")


def test_missing_keys_and_secret_hygiene():
    code, out = run(["saddleandsundry.co.uk"], {})
    assert code == 0 and out.count("not set up") == 2, out
    # a failing Bing call must not echo the key
    sr_http = sr.http_json

    def boom(method, url, body=None, headers=None, form=False):
        raise sr.ApiError("HTTP 400: bad " + url)
    sr.http_json = boom
    try:
        code, out = run(["saddleandsundry.co.uk", "--only", "bing"], {"BING_API_KEY": "SECRET123"})
    finally:
        sr.http_json = sr_http
    assert code == 1 and "FAILED" in out and "SECRET123" not in out, out
    print("ok: missing keys -> 'not set up'; failure -> exit 1, key masked")


def test_bing_dates():
    assert sr.bing_date("/Date(1316156400000-0700)/") == dt.date(2011, 9, 16)
    assert sr.bing_date("2011-09-16T00:00:00-07:00") == dt.date(2011, 9, 16)
    print("ok: Bing date formats")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all search_report checks passed")
