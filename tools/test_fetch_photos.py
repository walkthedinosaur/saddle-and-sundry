#!/usr/bin/env python3
"""Self-test for tools/fetch_photos.py (S-46). Works in a temp copy – never touches static/photos.
  python3 tools/test_fetch_photos.py           # includes one real download from images.unsplash.com
  python3 tools/test_fetch_photos.py --offline # skips it (e.g. no network)
"""
import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_photos as fp  # noqa: E402

# A photo already in the library (CREDITS.md, 29 Dec 2026): free licence confirmed on its page that day.
REAL = {"slug": "NFtrHXNpCbs", "photo": "photo-1767869445617-140babded4e6", "by": "Greta Falk (@gretafalk)",
        "licence": "Free to use under the Unsplash License"}


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fp.main(list(argv))
    return code, buf.getvalue()


def sandbox():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "static" / "photos").mkdir(parents=True)
    (tmp / "content").mkdir()
    (tmp / "tools").mkdir()
    (tmp / "static" / "photos" / "CREDITS.md").write_text("Photos from Unsplash.\n\n## Downloads 1 Dec 2026 (old)\n"
                                                           "- old_photo_1.jpg – Someone – free licence\n")
    fp.ROOT, fp.PHOTOS, fp.CREDITS = tmp, tmp / "static" / "photos", tmp / "static" / "photos" / "CREDITS.md"
    return tmp


def main():
    offline = "--offline" in sys.argv
    tmp = sandbox()
    try:
        # refusals – nothing downloaded
        for bad, why in [({**REAL, "licence": "Unsplash+ licence"}, "Unsplash+"),
                         ({**REAL, "licence": "some words"}, "photo page's own words"),
                         ({**REAL, "photo": "https://plus.unsplash.com/premium_photo-1661900000000-abc"}, "Unsplash+"),
                         ({**REAL, "slug": "short"}, "11-character"),
                         ({**REAL, "by": ""}, "photographer")]:
            Path(tmp / "b.json").write_text(json.dumps([bad]))
            code, out = run("add", "--batch", str(tmp / "b.json"))
            assert code == 1 and why in out, (why, out)
        assert not list(fp.PHOTOS.glob("*.jpg"))
        print("ok: refuses Unsplash+, plus.unsplash.com, missing licence words, bad slug, no photographer")

        code, out = run("add", REAL["slug"], "--photo", REAL["photo"], "--by", REAL["by"], "--licence",
                        REAL["licence"], "--dry-run", "--date", "1 Jan 2027")
        assert code == 0 and "h=675&fit=crop" in out and not list(fp.PHOTOS.glob("*.jpg")), out
        assert "Downloads 1 Jan 2027" not in fp.CREDITS.read_text()
        print("ok: dry run prints URL + CREDITS line, writes nothing")

        # JPEG reader on a minimal hand-made SOF0 header
        hdr = b"\xff\xd8\xff\xe0\x00\x04ab" + b"\xff\xc0\x00\x11\x08" + (675).to_bytes(2, "big") + (1200).to_bytes(2, "big")
        assert fp.jpeg_size(hdr + b"\x00" * 20) == (1200, 675) and fp.jpeg_size(b"<html>") is None
        assert fp.verify(b"<html>" * 5000, "text/html", "section").startswith("got text/html")
        print("ok: JPEG size reader + verify rejects HTML error pages")

        if not offline:
            code, out = run("add", REAL["slug"], "--photo", REAL["photo"], "--by", REAL["by"], "--licence",
                            REAL["licence"], "--date", "1 Jan 2027", "--note", "self-test")
            assert code == 0, out
            data = (fp.PHOTOS / "NFtrHXNpCbs.jpg").read_bytes()
            assert fp.jpeg_size(data) == (1200, 675), fp.jpeg_size(data)
            cred = fp.CREDITS.read_text()
            assert cred.count("## Downloads 1 Jan 2027 (tools/fetch_photos.py") == 1 and "NFtrHXNpCbs.jpg – Greta" in cred
            code, out = run("add", REAL["slug"], "--photo", REAL["photo"], "--by", REAL["by"], "--licence", REAL["licence"])
            assert code == 1 and "already in the library" in out, out
            print(f"ok: real download {len(data) // 1024} KB at 1200x675, CREDITS line under one dated heading, "
                  "repeat refused")
        else:
            shutil.copy(Path(__file__).resolve().parent.parent / "static" / "photos" / "NFtrHXNpCbs.jpg", fp.PHOTOS)
            fp.CREDITS.write_text(fp.CREDITS.read_text() + "- NFtrHXNpCbs.jpg – test\n")
            print("skip: real download (--offline)")

        # check: a page and a pin pointing at a photo that isn't there -> FAIL, exit 1
        (tmp / "content" / "g.html").write_text('hero: NFtrHXNpCbs.jpg\n---\n<img src="/photos/nothere_xyz.jpg">')
        (tmp / "tools" / "pins.json").write_text(json.dumps([{"photo": "alsomissing.jpg"}]))
        code, out = run("check")
        assert code == 1 and "missing photo static/photos/nothere_xyz.jpg" in out and "alsomissing.jpg" in out, out
        (tmp / "content" / "g.html").write_text('hero: NFtrHXNpCbs.jpg\n---\n')
        (tmp / "tools" / "pins.json").write_text("[]")
        (fp.PHOTOS / "stray_photo.jpg").write_bytes(b"not a jpeg")
        code, out = run("check", "--unused")
        assert code == 1 and "isn't a readable JPEG" in out and "no CREDITS.md line" in out, out
        (fp.PHOTOS / "stray_photo.jpg").unlink()
        code, out = run("check", "--unused")
        assert code == 0 and "0 missing" in out, out
        print("ok: check fails on missing / broken photos, warns on uncredited, passes when clean")
    finally:
        shutil.rmtree(tmp)
    print("all fetch_photos checks passed")


if __name__ == "__main__":
    main()
