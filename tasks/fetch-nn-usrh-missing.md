id: fetch-nn-usrh-missing
title: Fetch the 459 Constitutional Court decisions missing from the NN cache
status: done
owner: dorian/claude-code
claimed: 2026-12-21T13:52Z
heartbeat: 2026-12-21T13:59Z
expires: 
depends: 
tokens: 
---
Acts in data/nn_index.jsonl whose title names the Ustavni sud and whose page is not cached (U-II 48, U-III 141, U-VII 27, other 235...). One process, nn.py spacing, stop at the first 403/429. Purpose: check findings against court decisions that may already have annulled the bylaw provisions.

## Log
- 2026-12-21T13:52Z dorian/claude-code: created and claimed
- 2026-12-21T13:59Z dorian/claude-code: done: fetched 457 of 459 into the NN cache in 272 s (one process, nn.py spacing, no refusals); 1 HTTP 404, 1 page without text. All 6,118 cached USRH decisions were then matched offline against the bylaws of all findings: 71 matches, 59 findings, 33 bylaws; being read now.
