# Playbook 08 – Facebook Page posts (Saddle & Sundry)

Approved by Dylan 7 Dec 2026 (B11): 2–3 guide-link posts a week on the brand Facebook Page **Saddle & Sundry**
(public profile id 61597029063320 – https://www.facebook.com/profile.php?id=61597029063320; Graph API Page id
1466873733181614). Route (Dylan, 10 Dec 2026): **cloud, via the Graph API** – `tools/fb_publish.py` with the
system-user token in the scheduled task "Saddle & Sundry – Facebook Page posts" (Tue/Thu/Sun evening). No Mac or
browser needed. The Page sits in its own Meta business portfolio "Saddle & Sundry" (system user
SaddleSundryPublisher, app "Saddle Sundry Publisher"; token never expires; scopes pages_manage_posts,
pages_read_engagement, pages_show_list only – it can act on no other Page). The Chrome-on-the-Mac route below is the
fallback only, if the API returns AUTH (token revoked) and the Mac is on.

## Cloud posting (primary)
1. Write the 2–4 line copy to a temp file (never in the repo with the token).
2. `FB_TOKEN=... python3 tools/fb_publish.py --link "<guide URL>?utm_source=facebook&utm_medium=social&utm_campaign=page" --message-file /tmp/fb.txt`
3. The script's guards stop a repeat of the same guide within 14 days and a second post the same day (both exit 0).
   `--check` lists the last 5 posts without posting. An `AUTH:` exit = token revoked: post nothing, tell Dylan in one line.
4. Log the result line (POSTED <id> <permalink>, or the guard's reason) in ops/facebook/posts.md.

## Rules
- Post ONLY as the Page, on the Page. Before typing, confirm the composer says "Saddle & Sundry" (switch profile to
  the Page if needed). If it shows Dylan's personal name and you can't switch: stop, post nothing, log it.
- Page posts only: no comments, replies, reactions, group posts, shares to groups, DMs, friend invites, boosts or ads
  (boosting is a spend). Never change Page settings. Never enter passwords or 2FA codes – if signed out, stop and log.
- One post per run. The link goes to a saddleandsundry.co.uk guide (never an affiliate link directly), with
  `?utm_source=facebook&utm_medium=social&utm_campaign=page` so GoatCounter can count it.
- Copy: 2–4 short lines in plain UK English, a rider's question or problem first, then what the guide answers, then
  the link. No invented prices, stats or claims beyond what the guide says. No "we tested". At most 2 hashtags.
- Rotation: until 24 Dec, gifts first (practical gifts, pony-mad kids, stocking fillers) alternating with the
  winter-clothes guide (only guide with affiliate clicks). From 27 Dec: returning riders, first lesson, rugs, new
  guides. Never the same guide twice within 14 days (check ops/facebook/posts.md).
- Log every post (or skip and why) in ops/facebook/posts.md: date, guide, first line, post URL if visible.
