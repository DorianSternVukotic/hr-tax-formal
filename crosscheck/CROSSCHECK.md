# Cross-check of ten drafting faults (state on 3 December 2026)

Each finding in `sweep/findings.json` was checked three ways:

- **(a) NN as published.** The original NN acts were re-read from our local cache with `sweep/show.py`. Nothing was fetched from narodne-novine.nn.hr. Every act needed was already in the cache.
- **(b) zakon.hr.** This is an independent private consolidation. Its robots.txt (`User-agent: * / Disallow:`) allows all crawling. The current page of each of the nine laws was fetched once on 3 Dec 2026. zakon.hr says its database is "ažurirana 19.11.2026. zaključno sa NN 128/26".
- **(c) Later fixes.** I looked for anything that later fixed or voided a fault in four places:
  - the per-article "NN pills" on zakon.hr, which list the acts that changed each article;
  - the zakon.hr NN list for each law;
  - a title search of `data/nn_index.jsonl` (issues up to NN 139/2026) for amendments, *ispravci* and Constitutional Court (USRH) decisions;
  - a text scan of every USRH decision in the cache (`crosscheck/usrh_scan.py`, output in `evidence/usrh_scan.txt`).

The web work came to 13 requests, all to www.zakon.hr and spaced at least 2.5 s apart. The log is in `crosscheck/web/requests.log`.

## Summary table

| # | Finding | Confirmed in NN (cache) | zakon.hr shows | Later fix found | Verdict |
|---|---|---|---|---|---|
| 1 | S-C1eb8afef, Zakon o reviziji čl. 19 st. 2 | **Yes.** NN 85/24 čl. 16 enacted st. 2: "U slučaju iz stavka 1. točaka 4. i 6. ovoga članka …". NN 151/25 čl. 9: "U članku 19. stavku 1. točka 1. briše se. Dosadašnje točke 2. do 6. postaju točke 1. do 5." It is in force from 31.12.2025 (čl. 25). | **Same.** St. 1 now has točke 1–5 and st. 2 still says "točaka 4. i 6.". Pills: 127/17, 85/24, 151/25. | None. No later amendment, *ispravak* or USRH decision. | **Stands** |
| 2 | S-Cc33fa70e / S-C0ed04556, ZEK čl. 167 st. 1 | **Yes.** NN 76/22 čl. 167 st. 1 t. 27 ends "(članak 57. stavak 4.)" and t. 28 ends "(članak 57. stavak 6.)". NN 45/26 čl. 15: "Naslov iznad članka i članak 57. brišu se." That takes effect on the 8th day after publication, i.e. 7.5.2026. NN 45/26 amends čl. 162 and 169 but not čl. 167. | **Same.** Čl. 57 reads "Brisan." (pill NN 45/2026). Čl. 167 has no amendment pill and still cites čl. 57 st. 1, 2, 4, 6 and 7. | None. NN 14/24 (Zakon o kibernetičkoj sigurnosti) also amended ZEK, but only čl. 41. | **Stands** |
| 3 | S-C5f7f5cd3, Zakon o gospodarenju otpadom čl. 166 st. 1 | **Yes.** NN 84/21 čl. 166 st. 1: "…provedbenim propisima iz članka 184. stavak 1. i 2. ovoga Zakona…". Čl. 184 is a single sentence: "Ambalaža koja se stavlja na tržište … do 31. prosinca 2024." | **Same.** Neither article carries an amendment pill. | None. The only later act on this law is USRH U-I-2934/2022 (NN 142/23), which struck out čl. 72 st. 4 and is unrelated. | **Stands** |
| 4 | S-C8fb2409f (and S-Cabd96c4f), Zakon o lovstvu čl. 98 | **Yes.** NN 99/18 čl. 98 st. 1 t. 12 and st. 3 t. 17 read "…u prilogu I. pravilnika iz stavka 11. ovoga članka…". NN 128/26 čl. 37 ("Članak 98. mijenja se i glasi") repeats the same words in the new st. 1 t. 17 and st. 3 t. 22. The new čl. 98 has 6 stavci. | **Same.** Pill: NN 128/2026 · Članak 37. Čl. 75 still has st. 11 (the pravilnik). | **Not fixed.** NN 128/26 (in force 14.11.2026) re-enacted the error. | **Stands** |
| 5 | S-C2087e8b9 / S-C52690533 / S-Cbadef6d3, ZTK čl. 356 st. 2, 364 st. 1, 371 st. 7 | **Yes.** NN 83/21 čl. 99: "Naslov iznad članka i članak 355. brišu se." Čl. 100 of the same act rewrote čl. 356 and kept, in st. 2, "usluge dostave podataka iz članka 355. ovoga Zakona". Čl. 102 fixed the same reference in čl. 358 but left čl. 364 st. 1 t. 2–3 and čl. 371 st. 7 alone. | **Same.** Čl. 355 reads "Brisan." Čl. 356 st. 2, čl. 364 st. 1 t. 2 and t. 3, and čl. 371 st. 7 still cite čl. 355. | None. NN 151/22, 85/24, 126/25, 45/26 and 123/26 do not touch these provisions. | **Stands** |
| 6 | S-Ca078d1e8, Zakon o Poreznoj upravi čl. 19, two stavci (6) | **The quotes are right, but the fault does not arise.** NN 155/23 (Zakon o plaćama u državnoj službi i javnim službama) čl. 52 st. 1 t. 4: "Dana 1. ožujka 2024. u državnoj službi prestaju važiti … 4. članak 19. stavak 6. Zakona o Poreznoj upravi". NN 152/24 itself cites the law as "(»Narodne novine«, br. 115/16., 98/19. i 155/23.)". | **One st. (6), the new one.** Čl. 19 pills: 115/2016, "NN 155/23 Prijelazne i završne odredbe iz Zakon o plaćama…", 152/2024. | Not needed. The old st. 6 had ceased to apply on 1.3.2024, ten months before NN 152/24 filled the slot on 1.1.2025. | **Falls** |
| 7 | S-Cbf37281a, Zakon o vodama čl. 211 st. 1 t. 3 | **Yes.** NN 66/19 čl. 211 st. 1 t. 3: "…obveze iz članka 210. stavka 8. ovoga Zakona." Čl. 210 has st. (1)–(7). NN 84/21 does not touch either article. NN 47/23 only inserted "najviše" in čl. 210 st. 3. | **Same.** Čl. 210 has 7 stavci and čl. 211 has no pill. | None | **Stands** |
| 8 | S-C02228f92, Zakon o zaštiti pučanstva od zaraznih bolesti čl. 76 | **Yes.** NN 79/07 čl. 76: "…protivno odredbama članka 58. – 62. ovoga Zakona." Since NN 113/08 this is st. 1 t. 8. NN 130/17 čl. 11: "Članak 62. briše se." That took effect on 4.1.2018. | **Same.** Čl. 62 reads "Brisan." and čl. 76 t. 8 still says "članka 58. – 62.". | None. The USRH decisions in NN 105/20 and 70/21 do not touch čl. 76. | **Stands** (clerical: čl. 58–61 still exist) |
| 9 | S-C3986d057, NN 138/20 čl. 17 cites "121/18." | **Yes, twice.** Čl. 17 st. 2 and st. 3 both read "(»Narodne novine«, br. 115/16., 106/18., 121/18. i 32/20.)". The same act cites "121/19." correctly elsewhere (čl. 1, 16, 18, 19). The cached official NN editions list for 2018 ends at issue 120. | **Same.** Under "Prijelazne i završne odredbe iz NN 138/20", čl. 17 reads "121/18.". | No *ispravak* in the index. | **Stands** (clerical) |
| 10 | S-Cd6b0058b, NN 114/23 čl. 37 vs ZPD čl. 94 st. 2 | **Yes.** NN 114/23 čl. 37: "U članku 94. stavku 2. riječi: »od 10 %« zamjenjuju se riječima: »od 12 %«." NN 115/16 čl. 94 st. 2 ends "…stopom predujma poreza na dohodak od 12%." No amending act touched čl. 94 before 114/23. The 10 % rate is in the stand-alone NN 138/20 čl. 18 ("…od 10%."). | **Same.** Čl. 94 st. 2 reads "od 12%", with pills 115/16 and 114/23 only (none for 138/20). NN 138/20 čl. 18 is still printed with "od 10%". | None | **Stands** (one caveat, see note 10) |

## Notes per finding

**1. Zakon o reviziji.**
- After NN 151/25 the old t. 4 ("prestane ispunjavati uvjete") is t. 3, and the old t. 6 ("nadzornih mjera iz članka 95. stavka 2.") is t. 5.
- "Točke 4." now points to "nema zaposlenog najmanje jednog ovlaštenog revizora", and there is no t. 6.
- NN 145/24 does not touch čl. 19.

**2. ZEK.**
- Points 25, 26 and 29 of čl. 167 st. 1 also cite the deleted čl. 57 (st. 1, 2 and 7), and zakon.hr shows them unchanged.
- `sweep/out/candidates.json` holds five "deleted" REF candidates for ZEK čl. 57, but only two reached `findings.json`. The same defect covers at least three more points.

**3. Zakon o gospodarenju otpadom.**
- The intended target is evidently čl. 185 st. 1–2, which sets the deadlines for the Government's uredbe and the Minister's pravilnici.
- Čl. 187 cites that same pair correctly: "propisa iz članka 185. stavaka 1. i 2.".
- The battery-regulation law NN 152/24 does not amend this law.

**4. Zakon o lovstvu.**
- NN 128/26 was published 6.11.2026 and is in force from 14.11.2026.
- It replaced čl. 98 wholesale and copied the wrong reference into both stavci.
- It also changed čl. 75 st. 5, but čl. 75 st. 11 is unchanged.

**5. ZTK.**
- One correction to the finding's evidence: the wording of čl. 356 st. 2 in force today was enacted by NN 83/21 čl. 100, the same act that deleted čl. 355. It is not just leftover 2018 text.
- NN 85/24 čl. 15 later changed only čl. 356 st. 2 t. 3.

**6. Zakon o Poreznoj upravi: the finding falls.**
- Our catalogue (`sweep/laws.json`) does not list NN 155/23 among the acts affecting this law. The title search cannot see it, because the provision sits in the final provisions of the salary act.
- Under that provision the old st. 6 (salary coefficients by Government uredba) ceased to apply on 1 March 2024.
- NN 152/24's "Iza stavka 5. dodaju se stavci 6., 7. i 8." is therefore consistent: the legislator's own citation includes 155/23.
- At most a cosmetic point remains: 155/23 says "prestaje važiti" rather than "briše se". There are never two stavci 6 in force.

**7. Zakon o vodama.** No stavak 8 has ever existed in čl. 210, in NN 66/19 or in any later act.

**8. Zakon o zaštiti pučanstva od zaraznih bolesti.**
- NN 130/17 folded exhumation into the new čl. 60 and added čl. 63.a (dozvola za ukop).
- The penal range "58. – 62." therefore now ends on a deleted article and does not reach the new čl. 63.a.

**9. NN 138/20 čl. 17.** Our index also shows no NN 121/2018 (2018 has 120 issues, none missing). This matches the cached NN `/api/editions` list for 2018.

**10. NN 114/23 čl. 37.**
- Caveat: NN 138/20 čl. 16 replaced "stope od 12%" with "stope od 10%" throughout the law, "u određenom broju i padežu".
- Čl. 94 st. 2 reads "stopom predujma poreza na dohodak od 12%". The words are not contiguous, so on a literal reading the replacement does not reach it, and the legislator enacted the 10 % separately in 138/20 čl. 18.
- zakon.hr agrees with that reading: it records no 138/20 change to čl. 94.
- The fault itself stands: 114/23 changes text that is not there. It also leaves 138/20 čl. 18 (10 %) unamended next to čl. 94 st. 2 (12 %).

## Catalogue gaps found along the way

Our `sweep/laws.json` amendment lists miss the following items that zakon.hr lists:
- **Zakon o Poreznoj upravi:** NN 155/23 (čl. 52 st. 1 t. 4). This is the cause of finding 6.
- **ZEK:** NN 14/24, Zakon o kibernetičkoj sigurnosti (čl. 41 of ZEK ceased to apply).
- **Zakon o gospodarenju otpadom:** USRH U-I-2934/2022, NN 142/23 (čl. 72 st. 4 struck out).
- **Zakon o lovstvu:** USRH U-I-3251/2023, NN 127/24 (čl. 82 st. 1 struck out, effective 1.3.2025). NN 128/26 itself cites "127/24. – Odluka Ustavnog suda".

For the infectious-diseases law, zakon.hr also attaches NN 105/2020 to čl. 18, 47, 68 and 69. I did not investigate this, because it does not concern čl. 62 or 76.

## What could not be checked

- **NN itself was not re-fetched** (by rule), so all NN text is from our cache. There is no second source for the gazette text beyond zakon.hr's copy.
- **NN 129–139/26 (after 19 Nov 2026)** is not in zakon.hr. Those issues were checked only through the titles in `nn_index.jsonl`, and no relevant amendment, *ispravak* or decision turned up.
- **Title search is blind to amendments hidden in other acts' final provisions**, as finding 6 shows. Only zakon.hr covers that gap, and only for these nine laws.
- **USRH decisions:** 149 of the 442 U-I/U-II/U-X decisions in the index are not in our cache and were not read. For those, the zakon.hr article pills are the only check.
- **zakon.hr historical versions** (for example ZPD 2021–2022) need a paid login, which was not attempted. I therefore could not see how zakon.hr rendered čl. 94 st. 2 between 2021 and 2023.
- **Only one independent consolidation** (zakon.hr) was used. Agreement with it corroborates our reading but does not prove it.

## Files

- `crosscheck/fetch.py`: polite fetcher. It checks robots.txt, keeps 2.5 s per host, caps total requests at 120, refuses NN and government hosts, and caches pages in `crosscheck/web/`.
- `crosscheck/zh.py`: offline reader for the cached zakon.hr pages (header, articles, NN pills).
- `crosscheck/usrh_scan.py`: offline scan of the cached USRH decisions.
- `crosscheck/evidence/`:
  - `zakonhr_articles.txt`: zakon.hr extracts for every article above;
  - `nn_155_23_2359.txt`, `nn_83_21_1515.txt`, `nn_128_26_1518.txt`: full cached NN texts of the key acts;
  - `usrh_scan.txt`: output of the USRH scan.
