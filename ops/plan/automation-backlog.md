# Automation backlog (Saddle & Sundry)

Ranked by how much of Dylan's time or how many missed runs each item removes. The automation engineer (1st and 15th of each month since 14 Dec 2026) does the
top item each run, proves it works and documents it. Re-ranked 15 Dec 2026: mechanical, script-only jobs move to free GitHub Actions first (no Claude usage).

## Open (top = next run, Fri 1 Jan 2027)
0. **Search data link (S-58, Dylan's money plan 16 Dec – first on 1 Jan):** Search Console + Bing reporting APIs readable from
   cloud runs, with one sign-up step for Dylan and no keys in the repo.
0b. **Rebuild timing (S-60):** the Action runs 6–11 h late, after Pinterest reads the feeds. Blocks S-53.
1. Photo pipeline (S-46): tools/fetch_photos.py – takes Unsplash slugs, resolves them via search-found pages, checks
   the licence text, downloads at the 00 settings and appends CREDITS.md; build.py fails on a missing /photos/ image.
   Photo hunts took most of 5 operator runs (2–6 Dec, S-21) and every new guide needs 5–6 photos – the biggest
   remaining Claude-time sink per content run.
2. Site health as a GitHub Action: fold the operator's "home, /links + 3 random guides return 200" check, every
   image, `check_feeds --live` and `check_links.py` (live) into one tool + a daily Action step that fails red with
   one summary line. Then the daily operator only reads Action results – supports S-53 (operator to Mon/Wed/Fri).
3. Pin release planner for RSS (S-26): `check_feeds.py --next N` hands the content run the next free (date, board)
   slots under the cap, spacing and S-47 window rules, so it picks dates instead of trial-and-error.
4. IndexNow ping from the Action: when the daily rebuild pushes a changed guide, ping tools/indexnow.py from the
   workflow (key file is already public) – removes a manual SEO step; script-only.
5. Cross-site health (report only – agents never create/change scheduled tasks): the daily operator lists this team's
   tasks that didn't run and puts any fix on the CEO approval list.
(Instagram reuse removed – S-13 closed 10 Dec, no Instagram.)

## Done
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
