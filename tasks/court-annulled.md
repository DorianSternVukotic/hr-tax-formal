id: court-annulled
title: Mark findings whose provision the Constitutional Court had already annulled
status: done
owner: dorian/claude-code
claimed: 2026-12-21T14:12Z
heartbeat: 2026-12-21T14:14Z
expires: 
depends: 
tokens: 
---
After fetching the missing USRH decisions (fetch-nn-usrh-missing), 71 decision-finding matches were read: G207-01 relies on words of čl. 6 st. 1 annulled by U-II-5696/2012 (NN 98/2018). Add hier/review/court_annulled.json, exclude listed keys from the final findings in hier/report_tables.py, rebuild the report.

## Log
- 2026-12-21T14:12Z dorian/claude-code: created and claimed
- 2026-12-21T14:14Z dorian/claude-code: done: G207-01 dropped (U-II-5696/2012, NN 98/2018 annulled čl. 6 st. 1 words it relies on); hier/review/court_annulled.json + filter in report_tables.py; report rebuilt: final 2,091 -> 2,090 (high 1,057 -> 1,056). 71 matches read, none upheld against a finding; 7 supported by the Court's reasoning.
