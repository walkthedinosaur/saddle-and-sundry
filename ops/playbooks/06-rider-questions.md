# 06 – Rider questions (Saddle & Sundry)

Trigger: part of the Content producer runs (Tue + Fri) when the plan register or growth plan asks for a question page,
and whenever the growth marketer finds a recurring question with no good UK answer.
Inputs: 00-standing-context.md, ops/seo/target-queries.md (seeded from sites/equestrian/target-queries.md in the
Rented Nest repo), the latest ops/reports/growth-*.md.

Steps (one action each):
1. Find real questions: WebSearch UK forums and Q&A (e.g. "site:forums.horseandhound.co.uk <topic>", Mumsnet
   horses board, Reddit r/Equestrian with UK in the thread) for kit, sizing, safety-standard, rug and beginner/
   returning-rider questions asked in the last 12 months. Record the source of each question.
2. Pick ONE question that (a) recurs, (b) has a buying decision behind it, (c) is answered badly in UK results
   (forums, old archive pages, thin retailer posts). Check it isn't already covered by a guide (grep content/guides).
3. Research the answer from primary sources only: British Horse Society, BETA, British Equestrian, the Pony Club,
   World Horse Welfare, RSPCA, vet school/vet practice pages. Retailer pages only for prices and product facts.
   Note the date you checked each source.
4. Safety facts (hat and body-protector standards, air vests, hi-vis): quote a standard only if you opened the
   governing-body page that names it today; write "checked <date>" in the page. If you can't reach it, leave the
   claim out.
5. Horse health or behaviour: general facts only, and always "speak to your vet" for a specific horse. Never dosing,
   diagnosis or treatment advice.
6. Write the page in the guide format (03-content-production.md): answer first, 900–1,400 words, 4–5 h2 sections,
   section photos, sources list, "Updated <Month YYYY>". Product links only via shortcodes.
7. Add an FAQ block with 3–4 related questions from step 1, answered in 1–3 sentences each from the same sources.
8. If a source can't be fetched, skip the claim (never answer from memory) and log it in the content log.
9. Build, check the page renders, IndexNow, commit, push; add the slug to ops/seo/target-queries.md as covered.

Output: one new or upgraded question page, logged in ops/reports/content-log.md.
