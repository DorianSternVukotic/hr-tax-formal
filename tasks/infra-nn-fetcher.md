id: infra-nn-fetcher
title: ingest/nn.py: live issue lists and no caching of empty pages
status: done
owner: dorian/claude-code
claimed: 2026-12-16T13:00Z
heartbeat: 2026-12-16T13:21Z
expires: 
depends: 
tokens: 96372
---
Two faults seen on 2026-12-11 with NN 143. (a) nn.editions(year) is cached and goes stale, so new issues are missed. Use the NN API instead: POST https://narodne-novine.nn.hr/api/editions with part SL and the year (2015 on; returns the list of issue numbers, which can have gaps), or /ajax/getEditionMaxNumber.aspx?category=1&year=Y for the last issue; never cache the current year list. (b) An issue listing with no acts, or an act page without text (NN publishes the PDF before the HTML), is cached and never fetched again: do not cache empty responses. Keep NN_OFFLINE=1 behaviour unchanged and the 0.4 s spacing (NN allows 3 requests per second). Reference: github.com/domovinatv/zakoni.domovina.ai docs/01 sections 9 and 13, docs/06 section 5 point 4. Test with cached files; live requests only inside a fetch-* task. Done when both are fixed, ingest/index.py and the index refresh still work, and hier/review/STATUS.md notes the change.

## Log
- 2026-12-11T23:21Z dorian/claude-code: created
- 2026-12-16T13:00Z dorian/claude-code: claimed
- 2026-12-16T13:21Z dorian/claude-code: done: editions live for the current year, empty responses not cached, last_issue fallback; 40/40 offline tests, offline index unchanged
