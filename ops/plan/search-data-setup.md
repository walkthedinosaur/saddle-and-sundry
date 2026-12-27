# Search data link – Dylan's one-time steps (S-58, prepared 27 Dec 2026)

**Status 27 Dec 2026 (done with Dylan live):** steps 1–4 and 6 are DONE (project search-reports-261227-19227, service
account search-reports@search-reports-261227-19227.iam.gserviceaccount.com, key + Bing key tested, both in the Saddle &
Sundry Growth + SEO review prompt). Left: **step 5** (Search Console said "Failed to add user" – a known Google bug with
new service accounts; retry later) and the Loop & Fader / Rented Nest review prompts (step 7, from claude.ai).

About 10 minutes, £0, done by Dylan himself (agents never create projects, accounts or keys). One service account and
one Bing key cover all three sites (Saddle & Sundry, Loop & Fader, The Rented Nest). Checked 27 Dec 2026 against
Google's and Microsoft's own pages (links at the end). Keys go ONLY into task prompts – never into any repo.

**Google (Search Console API)**
1. console.cloud.google.com → project picker → **New project** (name e.g. `search-reports`). It should not ask for
   billing for this API; if it does, stop and tell the CEO run.
2. **APIs & Services → Library** → search "Google Search Console API" → **Enable**.
3. **IAM & Admin → Service accounts → Create service account** (name `search-reports`) → skip the optional roles
   and user-access steps (no roles) → **Done**.
4. Click the new account's email → **Keys** tab → **Add key → Create new key → JSON → Create**. The file downloads once
   and can't be downloaded again. (If Google says key creation is disabled by an organisation policy, tell the CEO run –
   it shouldn't happen on a personal Google account.)
5. Copy that email (…@….iam.gserviceaccount.com). In Search Console, for each Domain property (saddleandsundry.co.uk,
   loopandfader.co.uk, The Rented Nest's): **Settings → Users and permissions → Add user** → paste it → **Restricted**
   → Add. (Restricted users can see Performance data; only owners can add users.)

**Bing Webmaster Tools**
6. bing.com/webmasters → **Settings** (top right) → **API Access** → read and accept the terms the first time (Dylan's
   own acceptance) → **Generate API Key**. One key per user; it covers every site in that Bing account.

**Hand-over (one paste)**
7. In a Claude chat, ask Claude to add two values to the Sunday review task prompt of each site (for Saddle & Sundry:
   the Sunday growth + SEO review): `GSC_SA_KEY` = the whole downloaded JSON file's text, `BING_API_KEY` = the Bing
   key. Then keep or delete the downloaded JSON file as he prefers (it is the only copy).

The next Sunday review then runs `python3 tools/search_report.py saddleandsundry.co.uk` and pastes the tables into its
seo report. If a step fails, the tool prints "not set up" or "FAILED – <reason>" for that engine only.

Sources (opened 27 Dec 2026): developers.google.com/webmaster-tools/v1/searchanalytics/query (endpoint, readonly scope,
`sc-domain:` property names) · developers.google.com/webmaster-tools/v1/prereqs (project + credentials; read permission
needed for searchAnalytics.query) · docs.cloud.google.com/iam/docs/keys-create-delete (Keys → Add key → JSON; key-creation
org policy) · support.google.com/webmasters/answer/7687615 (Users and permissions, Restricted can see Performance) ·
learn.microsoft.com/en-us/bingwebmaster/getting-access (Settings → API Access → Generate API Key, one per user).
Live check 27 Dec from a cloud run: the Google token endpoint, the Search Console API and ssl.bing.com/webmaster/api.svc/json
all answer (400/401/InvalidApiKey without keys), so the route works from cloud runs.
