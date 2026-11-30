# 08 – Facebook Page Reels (part of the Tuesday content run)

Started 30 Nov 2026. Dylan approved the first batch of 3 Christmas Reels and a weekly Reel step (R1, 30 Nov).
Page: "Saddle & Sundry", id 61597029063320 – https://www.facebook.com/profile.php?id=61597029063320.

## Hard rules
- Post as the **Saddle & Sundry Page only**. Never to Dylan's personal profile, never share/cross-post to it.
- **Instagram is untouched** while @saddleandsundry is suspended/under appeal (S-24, S-29): in Business Suite leave
  Instagram unticked; no cross-posting.
- "Ad" on the cover label and the end slide, and the caption starts with "Ad |" plus the affiliate sentence and #ad.
- Prices only as bands copied from the guide ("around £X–£Y when we looked / at the time of writing") and the end
  slide says to check the current price. No "we tested". No invented facts. Dylan's name nowhere.
- Photos: only files in static/photos (Unsplash free licence, logged in CREDITS.md). Caption ends "Photos: Unsplash."
- No music added by us (licensing). Silent is fine; Dylan may add a sound from Meta's library when posting.
- Max 1 Reel a week from 7 Dec (the first batch is 1, 3, 5 Dec). Never the same guide twice in 28 days.

## Steps (Tuesday content run)
1. Pick 1 guide for next week: seasonal first (gifts until 20 Dec, then January sales / New Year riding / winter
   kit), else the guide with most GoatCounter visits not used on Facebook in 28 days (check ops/facebook/reels.json).
2. Add an entry to ops/facebook/reels.json: slug, week, day (the Tuesday or Thursday it goes out), theme "country",
   cover photo, label "Ad · <topic>" (drop "Ad · " only if the guide has no affiliate links), headline ≤10 words,
   sub, cover_cta "5 ideas coming up" (or "N tips"), 5 tips taken ONLY from the guide (≤25 words each; a "photo" only
   if one in static/photos really shows it), end_title, end_text (with the price-check line if prices appear),
   end_save "Ad: our guides contain affiliate links.", guide URL, caption (hook, 1–2 lines, guide URL, price-check and
   affiliate sentences, "Photos: Unsplash.", 5–8 hashtags incl. #ad), "posted": false.
3. `python3 tools/make_fb_reels.py <slug>` → static/social/facebook/<slug>/reel.mp4 (~22 s, 1080x1920) and the phone
   page static/social/facebook/index.html. Extract 3 frames (cover, one tip, end) and look at them: no text overflow,
   nothing important in the bottom 300 px.
4. Build, commit, push with the site; check https://saddleandsundry.co.uk/social/facebook/ shows the new Reel.
5. Posting: Business Suite → Create reel needs a local video file upload, which agents can't do from the cloud or
   with Claude in Chrome (it can only upload screenshots). So the Monday CEO report lists the week's Reel with the
   /social/facebook/ link; Dylan posts or schedules it (Meta Business Suite app on his phone: Create → Reel → pick
   the downloaded video → paste caption → Schedule; Page only). If a Mac session with file access exists, it may do
   it instead, following the same rules.
6. Next run: check the Page (https://www.facebook.com/profile.php?id=61597029063320&sk=reels_tab) and set
   "posted": true for Reels that are up; log views/plays if visible in the weekly growth review.

## Later: Meta API posting (R3 – Dylan: not now, 30 Nov)
A Page-only token (pages_manage_posts + pages_read_engagement) would let a cloud task publish Reels without
Dylan. Worth it only if Reels earn views; the Growth review raises it again in January (S-50). Dylan creates any
token himself; it lives only in a scheduled task prompt.
