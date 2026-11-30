# Automation backlog (Saddle & Sundry)

Ranked by how much of Dylan's time or how many missed runs each item removes. The Tuesday automation engineer does the
top item each week, proves it works and documents it.

1. DONE 30 Nov – repo import + Pages (S-02). Next: an HTTPS/200 check in the daily operator's health checks.
2. DNS: give Dylan the exact records in one paste-ready block (S-03); check propagation and HTTPS automatically.
3. Photo pipeline: a tools/fetch_photos.py that takes Unsplash slugs, resolves them via search-found pages,
   checks the licence text and downloads – so drafts never ship with broken images (S-04).
4. Link checker: tools/check_links.py that opens every Awin/Amazon destination in the built site and flags 404s,
   region paths (/de/) and paginated collection URLs before publish (S-05).
5. Pin pipeline reuse: confirm make_pins.py palettes suit an equestrian brand (S-14); add 2 equestrian palettes.
6. Instagram: reuse ig_publish.py + relay.html once the account and token exist (S-13).
7. Cross-site health: the daily operator also checks that this team's scheduled tasks are enabled, and re-enables
   any suspended ones.
