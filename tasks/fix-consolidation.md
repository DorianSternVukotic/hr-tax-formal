id: fix-consolidation
title: Fix known errors in our consolidated law texts
status: done
owner: ms/claude-code
claimed: 2026-12-11T08:02Z
heartbeat: 2026-12-11T08:12Z
expires: 
depends: 
tokens: 
---
Stale law text caused 14% of adjudicator rejections in rounds 3-4. Known errors (STATUS.md round 5): ZKP čl. 409.a shown in force (postponed by NN 36/24, 72/25), čl. 142 (2017 rewrite), čl. 139 st. 5 (2022); Zakon o radu čl. 221.a-p, 18.a, 88 (NN 151/22) missing; Zakon o službi u OSRH čl. 87 and 88 st. 2 (NN 125/19 čl. 58-59 amend the NN 30/18 act, not the law); Zakon o vodama 2024/36/577 'članci 6. do 12. brišu se' unparsed. Code: ingest/consolidate.py, sweep/; per-law logs in sweep/corpus/<slug>/log.json; hier/review/make_shaky.py lists failed and unparsed instructions. Done when these laws consolidate correctly and the SHAKY count for them drops, with a regression check.

## Log
- 2026-12-10T12:00Z dorian/claude-code: created
- 2026-12-11T08:02Z ms/claude-code: claimed
- 2026-12-11T08:12Z ms/claude-code: done: All named errors fixed; check: NN_OFFLINE=1 sweep/check_consolidation.py (37 checks PASSED, each quote verified against the NN cache). Causes: (1) instructions amending an earlier AMENDING act (U Zakonu o izmjenama… (NN x/yy) u članku N…) were applied to the law's čl. N: OSRH 87/88 (NN 125/19), ZKP 409.a deferral, also Pomorski zakonik 144, ZTD 21, Zakon o buci 8-9, revizija 46, tržište kapitala 38. New patch_amending_acts() applies them to the amending act (deferral chain 72/25->36/24->80/22: 409.a from 1.7.2027) and logs status amending-act. (2) parse.py took 'Članak 142. mijenja se i glasi:' (Clanak class) as an article number (NN 70/17; also HNB 104, upravna inspekcija 20, 6 acts of novčani poticaji 1994 now merged). (3) EIF second exception 'i članka 56. … 1.1.2024.' missed. (4) 'Iza glave IV. dodaju se glava IV.a … članci 221.a do 221.p' (ZOR; also prijevoz u cestovnom prometu IX.a, državljani EGP VIII.a). (5) 'Naslov … te članci 6. do 12. brišu se' (vodno gospodarstvo). (6) ops 'briše se točka, stavlja zarez i dodaju riječi' (ZKP 139/5) and 2 more; drop-dot anchors now prefer 'word.' (fixed misplaced text in KZ 56, OMF 87, socijalna skrb 65, službene kontrole 14, admin. suradnja 17). ZOR 18.a and 88 were already right (18.a is labelled 18a). SHAKY for the 4 laws 150->140 (ZKP 102->98, ZOR 2->1, OSRH 28->26, FVG 18->15); all laws 3579->3584, excl. novčani poticaji 3570->3547 (21 laws better, 4 'worse' = wrongly applied rows now flagged). Maintainer: corpora.zip must be rebuilt (make_data_bundle.py) for others to get the fixed texts. Not done: amending-act forms 'stavak/točke … mijenjaju se i glase' (revizija 2024/145 čl.2, ZTK 2025/126 čl.45, ZTD 2023/18 čl.19); NN 80/22 'prestaju važiti članci 409. i 411.' on 1.7.2027 not modelled; porez na dobit glava V.a (no chapter data). Tokens not measured.
