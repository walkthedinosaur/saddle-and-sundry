# Automation backlog (Saddle & Sundry)

Ranked by how much of Dylan's time or how many missed runs each item removes. The Tuesday automation engineer does the
top item each week, proves it works and documents it. Re-ranked 1 Dec 2026.

## Open (top = next Tuesday)
1. Link checker (S-35, due Tue 8 Dec): tools/check_links.py opens every Amazon/Awin destination in the built site and
   every pins.json guide #anchor; flags 404s, region paths (/de/), ?page= collection URLs and missing anchors before
   publish. Removes the manual per-guide link pass (S-05) from every content run and stops dead affiliate links
   (lost commission) reaching readers. Wire into content step 16 and the daily operator.
2. Feed + live-site check: tools/check_live.py – HTTPS/200 for home, every guide, every pin PNG and docs/feeds/*.xml;
   each board feed parses and has ≥1 item before the 11 Dec connection (S-32/S-33), so Dylan's one Chrome session
   doesn't hit Pinterest's "The RSS feed has no items". Also covers the old DNS/HTTPS item (S-03).
3. Photo pipeline (S-21): tools/fetch_photos.py – takes Unsplash slugs, resolves them via search-found pages, checks
   the licence text, downloads at the 00 settings and appends CREDITS.md, so drafts never ship with broken images
   and the operator's photo hunt is one command.
4. Pin release planner for RSS (S-26/S-32): pick the next free release date per board, enforce one pin a day and the
   7-day same-page spacing, so content runs can't stack or skip RSS days.
5. Instagram: reuse ig_publish.py + relay.html once the account and token exist (S-13) – BLOCKED on the appeal (S-29).
6. Cross-site health (report only – agents never create/change scheduled tasks): the daily operator lists this team's
   tasks that didn't run and puts any fix on the CEO approval list.

## Done
- 1 Dec 2026 – S-14 brand guard: tools/check_brand.py (runs inside build.py; `--render DIR` contact sheet). Pin
  palettes now 14 (added navy, dapple); sister-site pastel themes remapped to country colours; Instagram themes saddle,
  moss, bottle, tweed, claret, navy added (default "country").
- 30 Nov 2026 – repo import + Pages (S-02).
