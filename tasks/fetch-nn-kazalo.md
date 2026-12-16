id: fetch-nn-kazalo
title: Fetch the NN Kazalo (official yearly act lists 1990-2026) and cross-check our index
status: done
owner: dorian/claude-code
claimed: 2026-12-16T13:00Z
heartbeat: 2026-12-16T13:21Z
expires: 
depends: 
tokens: 96372
---
Source: https://narodne-novine.nn.hr/get_index_file.aspx?year=<Y>&type=csv, one file per year, 1990-2026 (37 requests). Tab-separated despite type=csv, UTF-8 with BOM, a hyphen means empty. Columns: Izdanje, Broj dokumenta, Naziv dokumenta, Vrsta dokumenta, Podvrsta, Cjeloviti/izmjene/dopune/ukinut, Donositelj, Poveznica (ELI URL). The endpoint is documented in github.com/domovinatv/zakoni.domovina.ai docs/01 section 12. Steps: (1) fetch with the ingest/nn.py rate limit into data/raw (never committed); (2) compare with data/nn_index.jsonl in both directions: our index has 96,614 acts for 1990-2025 against about 96,624 in that repo (July 2026 count), so about 10 may be missing; (3) index and fetch the missing acts; (4) write the official type, issuer and new/amendment/repeal value per ELI to a data file that hier/bylaw_catalog.py can read (before 2015 it guesses type and issuer from the text). Done when: the difference list is in hier/review/STATUS.md, missing acts are cached, the per-ELI file exists. Using it in the catalogue is a separate task.

## Log
- 2026-12-11T23:20Z dorian/claude-code: created
- 2026-12-16T13:00Z dorian/claude-code: claimed
- 2026-12-16T13:21Z dorian/claude-code: done: Kazalo for 30/37 years (NN 404 for 7); diff 11 Kazalo-only, 1 index-only; 9 fetched, 4 indexed; per-ELI data/nn_kazalo.jsonl (79,238); index refreshed to NN 146
