# Ropebreak question generator

Builds the generated questions in `index.html` (the `GENQ` block) from public data:
Wikipedia title histories, WrestleMania / SummerSlam / Survivor Series / Starrcade / All In / Double or Nothing
cards, Royal Rumble entrants, the WWE Hall of Fame, and Wikidata (wrestler names, nicknames, fame, birthplaces).
Hand-written questions live in the `CATS` list in index.html and are not touched.

## Weekly refresh (run from this folder)
1. `python3 wd.py` – wrestler list from Wikidata
2. `python3 export.py` – event pages from Wikipedia (Special:Export, batched to stay under rate limits)
3. `python3 collect.py` – parse titles + events
4. `python3 resolve2.py && python3 resolve3.py` – match linked names to people (redirects, ring names)
5. `python3 gen.py && python3 birth.py && python3 gen.py` – build genq.json
6. `python3 inject.py` – write it into ../index.html, then commit and push.

Add a new year to `events_cfg.py` (e.g. WrestleMania 43, Royal Rumble 2027) when it happens.
Title list pages are fetched once and cached in raw/pages; delete a cached page to refresh that title.
Data from Wikipedia is CC BY-SA; credit Wikipedia on the About page.

## Name that PPV
`python3 ppv_list.py` reads Wikipedia's "List of WWE pay-per-view and livestreaming supercards" (main roster, 1990 on),
then fetch any new event pages with export.py, and `python3 ppv_build.py` writes ppv.json (3 match clues per event).
The PPV array in index.html is built from ppv.json: [id, name, series, accepted names, year, clues].
