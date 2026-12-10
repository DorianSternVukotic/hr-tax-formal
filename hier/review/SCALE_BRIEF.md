# Scaled semantic review: one reviewer per bylaw

Same task, rules and output format as `hier/review/PILOT_BRIEF.md` (read it first). The
differences:

- Inputs are in `hier/review/scale/<yyyy_n_m>/` (same files as the pilot folders), plus
  `hier/review/scale/ustav_excerpt.txt`.
- You are the only reviewer of these bylaws. Everything you rate `sigurno` or `argument`
  with severity `medium` or `high` goes to an adjudicator, who will try to refute it. So:
  - check the amending acts of the law (`law_<slug>_acts.txt`, then `nn.html(eli)`) before
    you claim the law lacks something;
  - check whether another law gives the authorisation (ZUP, ZUS, the GDPR implementation
    act, sector laws named in the preamble);
  - check quotes with a script against `nn.html(eli)` text before writing them.
- Do not open `hier/gold/` or other reviewers' output folders.
- Use your own scratch folder `hier/review/scratch/<your batch id>/` for any helper
  scripts; do not write anywhere else except your output file.
- Write the output JSON to the path in your task. Finish with counts by severity and
  confidence, and the strongest 3 findings in one line each.
