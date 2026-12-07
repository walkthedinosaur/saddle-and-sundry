# Automation backlog (Saddle & Sundry)

Ranked by how much of Dylan's time or how many missed runs each item removes. The Tuesday automation engineer does the
top item each week, proves it works and documents it. Re-ranked 7 Dec 2026.

## Open (top = next Tuesday)
1. Link checker (S-35, moved to Tue 15 Dec): tools/check_links.py opens every Amazon/Awin destination in the built
   site; flags 404s, region paths (/de/), ?page= collection URLs and product pages that now redirect to a brand page
   (9 GS products died this way, S-05). Removes the manual per-guide link pass from every content run and stops dead
   affiliate links (lost commission) reaching readers. The pins.json #anchor half is already in check_feeds.py.
   Wire into content step 16 and the daily operator. (Live fetch from the cloud shell works – checked 7 Dec.)
2. Photo pipeline (S-21): tools/fetch_photos.py – takes Unsplash slugs, resolves them via search-found pages, checks
   the licence text, downloads at the 00 settings and appends CREDITS.md, so drafts never ship with broken images
   and the operator's photo hunt is one command.
3. Pin release planner for RSS (S-26): `check_feeds.py --next N` style helper that hands the content run the next
   free (date, board) slots under the cap and spacing rules, so it picks dates instead of trial-and-error.
4. Site health in one command: fold the operator's manual "home, /links + 3 random guides return 200" check into a
   tool (every page, every image), alongside check_feeds --live.
5. Instagram: reuse ig_publish.py + relay.html once the account and token exist (S-13) – BLOCKED on the appeal (S-29).
6. Cross-site health (report only – agents never create/change scheduled tasks): the daily operator lists this team's
   tasks that didn't run and puts any fix on the CEO approval list.

## Done
- 7 Dec 2026 – S-42 RSS feed guard: tools/check_feeds.py (runs inside build.py; `--live`, `--on DATE`, `--cap N`).
  Caught that 5 of 6 feeds would be empty at Dylan's 11 Dec connection session; pin bank fixed so all six have a pin
  that day. Replaces the old "feed + live-site check" item (feed half done; site half is item 4).
- 1 Dec 2026 – S-14 brand guard: tools/check_brand.py (runs inside build.py; `--render DIR` contact sheet). Pin
  palettes now 14 (added navy, dapple); sister-site pastel themes remapped to country colours; Instagram themes saddle,
  moss, bottle, tweed, claret, navy added (default "country").
- 30 Nov 2026 – repo import + Pages (S-02).
