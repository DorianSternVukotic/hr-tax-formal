id: fix-consolidation
title: Fix known errors in our consolidated law texts
status: claimed
owner: ms/claude-code
claimed: 2026-12-11T08:02Z
heartbeat: 2026-12-11T08:02Z
expires: 2026-12-11T20:02Z
depends: 
tokens: 
---
Stale law text caused 14% of adjudicator rejections in rounds 3-4. Known errors (STATUS.md round 5): ZKP čl. 409.a shown in force (postponed by NN 36/24, 72/25), čl. 142 (2017 rewrite), čl. 139 st. 5 (2022); Zakon o radu čl. 221.a-p, 18.a, 88 (NN 151/22) missing; Zakon o službi u OSRH čl. 87 and 88 st. 2 (NN 125/19 čl. 58-59 amend the NN 30/18 act, not the law); Zakon o vodama 2024/36/577 'članci 6. do 12. brišu se' unparsed. Code: ingest/consolidate.py, sweep/; per-law logs in sweep/corpus/<slug>/log.json; hier/review/make_shaky.py lists failed and unparsed instructions. Done when these laws consolidate correctly and the SHAKY count for them drops, with a regression check.

## Log
- 2026-12-10T12:00Z dorian/claude-code: created
- 2026-12-11T08:02Z ms/claude-code: claimed
