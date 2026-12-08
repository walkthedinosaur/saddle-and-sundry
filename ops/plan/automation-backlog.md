# Automation backlog (Saddle & Sundry)

Ranked by how much of Dylan's time or how many missed runs each item removes. The Tuesday automation engineer does the
top item each week, proves it works and documents it. Re-ranked 8 Dec 2026.

## Open (top = next Tuesday)
1. Photo pipeline (S-46, Tue 15 Dec): tools/fetch_photos.py – takes Unsplash slugs, resolves them via search-found
   pages, checks the licence text, downloads at the 00 settings and appends CREDITS.md; build.py fails on a missing
   /photos/ image. Photo hunts took most of 5 operator runs (2–6 Dec, S-21) and every new guide needs 5–6 photos at
   one guide a day – the biggest remaining manual time sink.
2. Site health in one command: fold the operator's manual "home, /links + 3 random guides return 200" check into a
   tool (every page, every image, live), alongside check_feeds --live and check_links – one command, one summary
   line for ops-daily.
3. Pin release planner for RSS (S-26): `check_feeds.py --next N` helper that hands the content run the next free
   (date, board) slots under the cap and spacing rules, so it picks dates instead of trial-and-error (S-43/S-44
   both needed hand re-planning).
4. Instagram: reuse ig_publish.py + relay.html once the account and token exist (S-13) – BLOCKED on the appeal (S-29).
5. Cross-site health (report only – agents never create/change scheduled tasks): the daily operator lists this team's
   tasks that didn't run and puts any fix on the CEO approval list.

## Done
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
