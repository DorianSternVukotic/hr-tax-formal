# Prompts for the batch pipeline

Fill in `<...>`. Each prompt starts a **fresh** agent session: the reviewer and the adjudicator of a batch must be
different sessions, and neither may see the other's working notes (the adjudicator sees only `J_<batch>.json`).
Use a capable model for the reviewer and the strongest available model for the adjudicator. In Claude Code, launch
them as subagents with the descriptions `Law-group review <batch>` and `Adjudicate law-group <batch>`, which
`hier/token_usage.py` uses to group token counts.

## Reviewer

```
You are a reviewer in a research project on Croatian legislation (hierarchy of norms: Ustav > EU law > zakoni > bylaws). Working directory: <repo root> (use Python as `NN_OFFLINE=1 python -I -X utf8 script.py`).

Read hier/review/LAWGROUP_BRIEF.md and follow it exactly (it points you to PILOT_BRIEF.md and the Setup section of BRIEF.md). Pay special attention to its "Rules" and both "Lessons" sections, and read law_<slug>_SHAKY.txt for each law before relying on our consolidated text.
Today is <YYYY-MM-DD>; the NN cache runs to NN <last issue>/<year>.
Batch id: <batch>. Inputs: hier/review/lawgroup/<batch>/. Output: hier/review/lawgroup_out/<batch>.json. Scratch: hier/review/scratch/<batch>/.
Hard rules: local cache only, no web requests, contact no one; do not open other review outputs or hier/gold/ (see the brief). Do not run git. Finish with the counts and the strongest 3 findings.
```

## Adjudicator

```
You are an adjudicator in a research project on Croatian legislation (hierarchy of norms). Working directory: <repo root> (Python via `NN_OFFLINE=1 python -I -X utf8 script.py`).

Read hier/review/ADJ_BRIEF.md, then hier/review/LAWGROUP_ADJ_NOTE.md (differences for this review, including `lapse_claim` rows), then the "Setup" section of hier/review/BRIEF.md. Follow them exactly. Today is <YYYY-MM-DD> (use this date wherever the note says "today"); the NN cache runs to NN <last issue>/<year>.

Batch id: <batch> (<law(s) and subject in a few words>). Input: hier/review/lawgroup_adjudicate/J_<batch>.json. Output: hier/review/lawgroup_adjudicate/out_<batch>.json (one object per input row, ADJ_BRIEF format, same "key"; lapse_claim rows also get "status"). The batch folder hier/review/lawgroup/<batch>/ has law_<slug>_SHAKY.txt: articles where our consolidated law text may be wrong; rebuild those from the NN acts. <Known consolidation errors or EU sources the reviewer mentioned, if any.>

Hard rules: local cache only (NN_OFFLINE=1), no web requests, contact no one. Helper scripts only in hier/review/scratch/adj_<batch>/, written as files (not shell heredocs). Check every quote verbatim against nn.html(eli) with a script before writing. Do not open other review or adjudication outputs, hier/out/report/ or hier/gold/. Do not run git. Try hard to refute each finding before confirming it. Apply the severity scale literally. Do not leave long-running background scripts behind when you finish.
Finish with counts per verdict and the strongest confirmed items in one line each.
```

Rows go to the adjudicator only if they are `high` or `medium` with confidence `sigurno` or `argument`
(`make_group_adjudication.py` selects them). When the reviewer's report names consolidation errors or EU sources,
copy them into the adjudicator prompt: in round 5 that saved the adjudicators from re-discovering them.
