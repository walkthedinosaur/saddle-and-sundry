# Launch audit against the blueprint – Mon 30 Nov 2026

Checked both repos (saddle-and-sundry main, rented-nest main) and the scheduled tasks against Dylan's blueprint
(ops/blueprint-agent-run-business.md), at Dylan's request in the project chat.

## What already matches the blueprint
| Blueprint item | Status |
|---|---|
| Static site content/ → build.py → docs/, Pages on custom domain | Done – imported 30 Nov, Pages on, DNS set; HTTPS cert pending at time of audit |
| build.py: layout, JSON-LD, related guides, sitemap lastmod, RSS, OG, "Ad" disclosure, shortcodes, click events | Present (inherited from The Rented Nest) |
| Unsplash-only photos credited in static/photos/CREDITS.md | 17 photos, licence-checked; more needed for variety (S-21) |
| /links page and relay.html | Present (content/links.html, static/tools/relay.html) |
| IndexNow key + tool | Present (tools/indexnow.py, key file served) |
| ops/ brain: 00, playbooks 01–07, plan register, growth plan, automation backlog, reports | Present |
| Tools: make_pins.py, check_pin_variety.py, make_ig.py, make_reel.py, ig_publish.py | Present; rebrand check due Tue 1 Dec (S-14) |
| 12 launch guides (blueprint: 10–15) | Present; pre-publish link check due Wed 2 Dec (S-05) |
| Cloud tasks: Daily operator, CEO weekly, Growth marketer, Content producer, SEO, Automation engineer | All six exist, enabled, jittered minutes |
| Standing posting permission | Given 29 Nov ("yes to all") |

## Gaps found and what was done (no approval needed)
1. Dylan's full name and email were in the working files of this now-public repo (00, 07). Removed. Still in git
   history here and in the public Rented Nest repo (S-23 / approval B8).
2. 00-standing-context was stale (said repo/domain not yet created, spend ceiling £100). Updated: repo public and
   imported, DNS done, Pages on, ceiling about £250, board-meeting rule added.
3. Task prompts still fell back to the staging copy when the repo can't be cloned – that would split the site in two
   now that the real repo is live. Prompts rewritten to clone the public repo and stop with a clear line if refused;
   staging frozen with FROZEN.md (S-22). First proof: Tue 1 Dec runs (S-20).
4. Register brought up to date: S-02 done, S-03 partly done, new S-22 to S-25.
5. Instagram publisher and Story-links tasks for Saddle & Sundry don't exist yet – correct, they wait for the
   Instagram account and token (S-24). Board meeting is on demand, no task needed.

## Gaps that need Dylan – see the approval list B1–B10 sent in chat on 30 Nov 2026
- Amazon tag is still the Rented Nest's (therentednest-21) on an unlisted domain (S-25) – most urgent.
- Pinterest/Tailwind, Awin promo space, GoatCounter, Search Console/Bing, Instagram + Facebook Page + Meta app.

## Note
- One Rented Nest scheduled task ("Instagram publisher (cloud, Mon/Wed/Fri)") holds the Instagram token in plain
  text in its prompt. The blueprint allows secrets in task prompts, so no change made; anyone who can read that
  account's scheduled tasks can see it.
