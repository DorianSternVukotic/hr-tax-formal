id: data-bundle-2026-12-16
title: Rebuild and publish the data bundles (Kazalo, NN to 146/2026)
status: claimed
owner: dorian/claude-code
claimed: 2026-12-16T22:14Z
heartbeat: 2026-12-16T22:14Z
expires: 2026-12-17T10:14Z
depends: 
tokens: 
---
make_data_bundle.py data-2026-12-16 dist; gh release create; commit tools/data_manifest.json. Done when get_data.py points at the new release and its SHA-256 values match.

## Log
- 2026-12-16T22:14Z dorian/claude-code: created
- 2026-12-16T22:14Z dorian/claude-code: claimed
