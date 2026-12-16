id: infra-fts5-search
title: Full-text search over the NN cache (SQLite FTS5) for reviewers
status: done
owner: dorian/claude-code
claimed: 2026-12-16T13:00Z
heartbeat: 2026-12-16T13:40Z
expires: 
depends: 
tokens: 272993
---
35% of rejections in rounds 3-4 were an authorisation the reviewer missed elsewhere in the law or another law. Build a stdlib sqlite3 FTS5 index of the cached acts (article-level rows: eli, article, text; prefix queries for Croatian endings) and a search script agents can call. Measure first: for the 91 'authorisation elsewhere' rejections (scratch/method_review.py), how many would a search have surfaced? Decide on wider use (or embeddings / ClickHouse) from that number.

## Log
- 2026-12-10T12:00Z dorian/claude-code: created
- 2026-12-16T13:00Z dorian/claude-code: claimed
- 2026-12-16T13:40Z dorian/claude-code: done: FTS5 index (1.19 GB, 107 s build) + tools/nn_search.py; finds the relied-on article in top 20 for 20/46 missed authorisations (43%); recommend as a step before any 'no legal basis' claim
