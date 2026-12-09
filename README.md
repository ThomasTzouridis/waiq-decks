# WAIQ Foundations decks

One personalized deck per lead behind `{Presentation}` in the WAIQ LinkedIn campaigns (client Colleen O'Connell, co-founder Erin Hansell). Template approved by Thomas 2026-12-05. Same model as AdVerdict: every lead of the HeyReach lists has a deck prebuilt.

Engine: same as AdVerdict / SharePay / Vistamails (reveal.js 1280x720 scroll view, phone mode). WAIQ look from waiqfoundations.com: paper `#f5faf9`, navy `#17364a`, teal `#168c91`, Inter.

## Slides (layout and copy fixed, only the lead slots change)
1. Cover: WAIQ x lead (logo or name), "How we save <company> 10 to 20 hours per week", prepared for / by, date
2. How we work: What we achieve (10 to 20 hours), How (we do the work), The guarantee (100% refund)
3. More of our work: Shaylene video (3 property offers in 5 weeks) and the sober living case (36 documents, 5 workflows)
4. Let's talk: booking button (https://calendly.com/colleen-waiq/30min, Colleen's Calendly since 2026-12-09)

Tracking (2026-12-09): every deck posts open / slide / video / book / ping / leave beacons to the hub server (`webhook/waiq-deck-track`) and tags the Calendly link with `utm_source=waiq-deck`, `utm_campaign=<slug>`, read by `hr_track.py` (client `waiq`, sheet "WAIQ | Meetings & Tracking"). Our own browsers: open any deck once with `?waiqint=1` (undo `?waiqint=0`).

## All leads (tools/all_leads.py)
```
cd _src
py tools/all_leads.py pull          # 10 lists "WAIQ ..." of HeyReach workspace 174330 -> leads.json
py tools/all_leads.py logos 12      # tools/logo.py per domain (SOP Lead Logo), rerun-safe, ~1 min per site
py tools/all_leads.py build         # auto specs + all decks + index
py tools/all_leads.py push --dry    # Presentation custom field = deck URL (needs _src/base_url.txt)
py tools/all_leads.py find <words>
```
- Company = HeyReach custom field `normalizedCompanyName`, site = `company_domain`. Slug = `tools/slug.py` (company, first, last).
- Auto specs carry `"auto": true` and are rewritten on every build; a hand-made spec for the same person wins.
- Lead index, leads.json and logos.jsonl live outside this folder: `AIOS\brain\notes\sales-resources\waiq\`.
- No confirmed logo, or a domain shared by 3+ companies (franchise site) = company name as text.
- `_src/base_url.txt` holds the hosting base URL (with trailing slash). It does not exist until hosting is set up; without it the index has no URLs and `push` refuses to run.

One deck by hand: `py build.py specs/<slug>.json` (spec fields in the `build.py` docstring). `specs/example.json` builds `example/`.

## State 2026-12-05
- Hosted: https://waiq-cases.info/<slug>/ (GitHub Pages, repo ThomasTzouridis/waiq-decks, branch main). Domain on Spaceship ACTISCALE, bought 2026-12-05 for $3.11, 1 year, auto-renew OFF, expires 2027-12-05. Mirror: https://thomastzouridis.github.io/waiq-decks/<slug>/ (redirects to the domain).
- 3,866 leads pulled from the 10 "WAIQ ..." lists (workspace 174330), 3,866 decks built.
- `Presentation` field written on every lead, campaign lead and list lead (`py tools/all_leads.py push`, rerun-safe, `--dry`, `--limit n`).
- Logos: `py tools/all_leads.py logos 12` fills `logos.jsonl` (about 1 minute per site), then `build`, commit, push. No logo = company name as text.
- New leads: `pull`, `logos`, `build`, commit + push, `push`.
