# Automation backlog (Saddle & Sundry)

Ranked by how much of Dylan's time or how many missed runs each item removes. The automation engineer (1st and 15th of each month since 14 Dec 2026) does the
top item each run, proves it works and documents it. Re-ranked 15 Dec 2026: mechanical, script-only jobs move to free GitHub Actions first (no Claude usage).

## Open (re-ranked 1 Jan 2027 after S-46; **Fri 15 Jan 2027 does item 0, then item 1**)
0. **Rebuild timing proof (S-60/S-67) – Fri 15 Jan, after the 28 Dec–3 Jan mornings are in:** slots moved overnight 27 Dec; if any morning 28 Dec–3 Jan still needs a hand
   rebuild, widen the feed window to 3 days (tools/feed_window.py, keep the S-47 ≤6 first-publish cap). Removes the
   operator's daily hand rebuild (every day 21–27 Dec) and unblocks S-53.
1. Site health as a GitHub Action: fold the operator's "home, /links + 3 random guides return 200" check, every
   image, `check_feeds --live` and `check_links.py` (live) into one tool + a daily Action step that fails red with
   one summary line. Then the daily operator only reads Action results – supports S-53 (operator to Mon/Wed/Fri).
   Biggest remaining Claude-usage saving (a daily Claude run becomes a free Action). Missing photos are already
   caught offline (S-46 check in build.py).
2. IndexNow ping from the Action: when the daily rebuild pushes a changed guide, ping tools/indexnow.py from the
   workflow (key file is already public) – removes a manual SEO step; script-only, ~20 lines of YAML.
3. Pin release planner for RSS (S-26): `check_feeds.py --next N` hands the content run the next free (date, board)
   slots under the cap, spacing and S-47 window rules, so it picks dates instead of trial-and-error (build on 1 Jan
   warns 5–7 Jan have no rss pin – exactly this job).
4. Cross-site health (report only – agents never create/change scheduled tasks): the daily operator lists this team's
   tasks that didn't run and puts any fix on the CEO approval list.
(Instagram reuse removed – S-13 closed 10 Dec, no Instagram.)

## Done
- 1 Jan 2027 – S-46 photo pipeline: tools/fetch_photos.py – `add` (after the agent's WebFetch licence check: refuses
  Unsplash+/plus.unsplash.com/repeats/missing licence words, downloads from images.unsplash.com with the crop done
  server-side – section 1200×675, hero 1200×800 – verifies a real JPEG of that size, appends the CREDITS.md line;
  `--batch`, `--dry-run`) and `check` (stdlib; missing or broken photo in any page/pin/post fails build.py and so the
  daily Action; `--unused` for pins). Proven: tools/test_fetch_photos.py passes incl. a real download at 1200×675;
  `check` on the live library: 64 photos, 64 referenced, 0 missing/broken/uncredited. Documented in 00 Photos + 03 step 7.
- 27 Dec 2026 – S-58 search data link: tools/search_report.py (Google Search Console + Bing, read-only, any site,
  pure standard library, keys only from env) + tools/test_search_report.py (JWT verified against real key formats,
  mocked dry run for all 3 sites). Live endpoints answer from cloud runs. Waits only on Dylan's 10-minute steps
  (S-66, ops/plan/search-data-setup.md). Next: the Sunday review pastes its tables (playbook 04 step 2-API).
- 27 Dec 2026 – S-60 (part): daily-rebuild.yml cron 08:05 → 01:23 + 04:47 UTC fallback, off the hour.
- 15 Dec 2026 – S-52 free daily rebuild: .github/workflows/daily-rebuild.yml (08:05 UTC + Run workflow) builds,
  pushes docs/ only if changed, requests a Pages build and waits for the live feeds to match. Proven by a manual run
  (green, pushed + deployed). Replaces the daily operator's rebuild (S-37) – no Claude needed for releases.
- 15 Dec 2026 – S-47 feed backlog cap: tools/feed_window.py – each feed holds the last 2 days of releases (or its
  newest pin); live feeds 15 → 7 items, ≤6 new at once. check_feeds.py checks local + live feeds against it.
- 8 Dec 2026 – S-35 link checker: tools/check_links.py (offline half in build.py; live `python3 tools/check_links.py`,
  `--guide`, `--json`). 0 dead affiliate links today; fixed 2 Kramer source links that landed on the home page; flags
  the 22 Naylors links that earn nothing (S-45). Content step 16 + daily operator run it.
- 7 Dec 2026 – S-42 RSS feed guard: tools/check_feeds.py (runs inside build.py; `--live`, `--on DATE`, `--cap N`).
  Caught that 5 of 6 feeds would be empty at Dylan's 11 Dec connection session; pin bank fixed so all six have a pin
  that day. Replaces the old "feed + live-site check" item (feed half done; site half is item 4).
- 1 Dec 2026 – S-14 brand guard: tools/check_brand.py (runs inside build.py; `--render DIR` contact sheet). Pin
  palettes now 14 (added navy, dapple); sister-site pastel themes remapped to country colours; Instagram themes saddle,
  moss, bottle, tweed, claret, navy added (default "country").
- 30 Nov 2026 – repo import + Pages (S-02).
