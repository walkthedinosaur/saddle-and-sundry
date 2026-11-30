# 05 – Plan register (Saddle & Sundry)

Every run: do your own OPEN rows that are due, tick them in the same commit, add a row for every new commitment.
Owners: DYLAN · CEO (Mon report) · OPERATOR (daily) · GROWTH (Sun) · CONTENT (Tue/Fri) · SEO (Wed) · IG (Mon/Wed/Fri)
· AUTOMATION (Tue eve). Status: OPEN / DONE <date> – <evidence> / LATE / BLOCKED – <on what>.
Earlier history (name check, 12 pre-launch drafts, launch checklist) is in the Rented Nest repo: sites/equestrian/
and register rows EQ-45 to EQ-48 there.

| # | Item | Owner | Due | Status |
|---|---|---|---|---|
| S-01 | Approval list A1–A9 sent to Dylan (domain, repo, Pinterest, Awin, Amazon ID, Instagram, GoatCounter, Search Console, posting permission) | CEO | Sun 29 Nov 2026 | DONE 29 Nov – sent in chat at set-up |
| S-02 | New repo exists → import sites/equestrian/site/ from the Rented Nest repo, enable Pages (main /docs), leave a pointer README in staging | OPERATOR | first run after Dylan's A2 + A11 (S-20) | OPEN – repo CREATED 30 Nov (empty, private) at Dylan's request; still BLOCKED on Dylan: make it public (Pages needs it on a free plan) + A11/S-20 repo access for the tasks |
| S-03 | Domain bought (A1) → DNS for GitHub Pages (4 A records + www CNAME – give Dylan exact records if he must enter them), HTTPS on, site returns 200 | OPERATOR (with Dylan) | Thu 3 Dec 2026 | OPEN |
| S-04 | Photos for all 12 launch guides + home collage: licence-checked download per 00, CREDITS.md updated, no broken images | OPERATOR | Wed 2 Dec 2026 | DONE 30 Nov – 17 licence-checked Unsplash photos downloaded + logged in static/photos/CREDITS.md; 39 unconfirmable draft photos swapped for licensed ones; heroes fixed to <id>.jpg; 13 pages render with 0 broken images. Follow-up S-21 for photo variety |
| S-05 | Pre-publish check of every launch guide: links open (fix GS /de/ and ?page= URLs), prices dated, safety claims dated, "Ad" present, no invented facts | CONTENT | Wed 2 Dec 2026 | OPEN |
| S-06 | Amazon tracking ID for the site (A5) → set AMAZON_TAG in build.py, rebuild | OPERATOR | after A5 | OPEN – BLOCKED on Dylan |
| S-07 | Awin promotional space added (A4 – Dylan said yes 29 Nov) → apply to Naylors, LeMieux, GS Equestrian, TRI (one yes covers all) and track in ops/awin-applications.md; add approved retailers to disclosure | CEO | after A4 | OPEN – BLOCKED on Dylan |
| S-08 | GoatCounter site (A7) → set GOATCOUNTER in build.py; token into task prompts only | OPERATOR | after A7 | OPEN – BLOCKED on Dylan |
| S-09 | Search Console + Bing verified (A8), sitemap submitted, IndexNow ping after every publish | SEO | Wed 9 Dec 2026 | OPEN |
| S-10 | Pinterest live (A3 + Tailwind yes): 6+ keyword boards (Horse Riding Gifts UK, Pony Mad Kids Gifts, Horse Rugs Guide UK, Riding Clothes & Boots, Beginner & Returning Riders, Riding Hats & Safety), smart schedule, 1 pin/day per URL, "Ad" in descriptions | GROWTH | 3 days after A3 | OPEN – BLOCKED on Dylan |
| S-11 | Christmas push: gift guides featured on home + /links until 24 Dec; first pins for the 3 gift guides as soon as Pinterest is live | CONTENT | Fri 4 Dec 2026 | OPEN |
| S-12 | Content bank to 20 guides (8 more: body protectors & air vests, riding hats explained, hi-vis for riders, grooming kit essentials, first pony kit list, rug care/washing, yard winter checklist, Boxing Day/January sales buys) – 2 per content run | CONTENT | Fri 18 Dec 2026 | OPEN |
| S-13 | Instagram live (A6 + Meta app token): create the Instagram publisher and Story-links scheduled tasks; set IG_ID; auto-share to personal Facebook OFF | CEO | after A6 | OPEN – BLOCKED on Dylan |
| S-14 | Tools rebrand check: make_pins.py, make_ig.py and make_reel.py render Saddle & Sundry branding (logo, domain, palette); fix anything still saying The Rented Nest | AUTOMATION | Tue 1 Dec 2026 | OPEN |
| S-15 | ops/seo/target-queries.md created from sites/equestrian/target-queries.md (Rented Nest repo) with covered/not-covered status | SEO | Wed 2 Dec 2026 | OPEN |
| S-16 | January plan: switch home/links from gifts to New Year riding (returning riders, January sales, winter kit) on 27 Dec | OPERATOR | Sun 27 Dec 2026 | OPEN |
| S-17 | First 8-week review: search impressions/clicks per guide, Pinterest outbound clicks, Awin/Amazon clicks – decide by end of March 2027 whether the site earns its place (seed-incubator next_test) | CEO | Mon 29 Mar 2027 | OPEN |
| S-18 | Old Site #2 tasks (Saturday content bank, 4 Jan kickoff) switched off (A10) | CEO | Sun 29 Nov 2026 | DONE 29 Nov – disabled in chat |
| S-20 | Scheduled tasks given access to walkthedinosaur/saddle-and-sundry (A11): scheduled runs cannot add repos themselves (30 Nov: "a run cannot add repositories"), so Dylan asks Claude in a claude.ai chat to add the repo to the six "Saddle & Sundry – …" tasks (replace them if needed). S-02 depends on this | DYLAN | Wed 2 Dec 2026 (with A2) | OPEN |
| S-21 | Photo variety: only 17 licensed photos cover 12 guides (repeats across guides). Find ~15 more free horse/rider/tack/rug photos (WebSearch with allowed_domains unsplash.com, confirm licence on the fetched page) and swap repeats, starting with the gift guides and the hat guide | OPERATOR | Sun 6 Dec 2026 | OPEN |
| S-19 | Launch pin bank in tools/pins.json via make_pins.py: 9 gift-guide pins (days 1–3) + 12 pins for days 4–7, check_pin_variety.py passes; schedule only on the Saddle & Sundry Tailwind account once it exists | CONTENT | Fri 4 Dec 2026 | OPEN |
