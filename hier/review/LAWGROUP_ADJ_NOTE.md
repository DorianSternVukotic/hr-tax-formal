# Note for adjudicators of the law-grouped review

Follow `hier/review/ADJ_BRIEF.md`, with these differences:

- Every row has one reviewer only (`a`; `b` is null), and that reviewer used a lighter model than earlier
  rounds. Expect more errors: misread authorisations, missed amendments, quotes that do not prove the point.
  Be at least as strict as for the pilot. Only medium and high findings reach you.
- Source texts are in `hier/review/lawgroup/<batch>/`: each authorising law once at the batch root (today's
  consolidated text, UNVERIFIED, and the list of its NN acts), and one folder per bylaw. Plus `nn.html(eli)`.
- Check first that the bylaw is still in force today (2026-12-05): laws repeal bylaws in their final provisions
  ("prestaje važiti Pravilnik o ..."), later bylaws replace them, and one-off acts are spent. If it was repealed
  or is spent, the verdict is REJECTED with reason "repealed by <eli>" or "lapsed: ...".
- Rows of kind `lapse_claim`: the reviewer says the bylaw is repealed or lapsed and did not review it. Verify
  that claim from the NN texts. Write the usual object with verdict CONFIRMED if the bylaw is indeed no
  longer in force (repealed, replaced, or spent), REJECTED if it is still in force, and add a field
  `"status": "repealed|lapsed|orphan|in_force"`. "orphan" = its legal basis was deleted or repealed but
  nothing repealed the bylaw and no transitional clause keeps it: then also say in `reason` whether it still
  imposes duties or limits rights (that is itself a hierarchy defect). For a REJECTED lapse claim, say in
  `reason` that the bylaw still needs a review.
- Our consolidated law texts can miss amendments; check the NN amending acts.
- Do not open other review or adjudication outputs (`scale_out/`, `pilot_out/`, `adjudicate/`,
  `scale_adjudicate/`, `verdicts_h/`, other `lawgroup_adjudicate/out_*`), `hier/out/report/`, or `hier/gold/`.
  Earlier reviews of some of these bylaws exist; your decision must be independent of them.
- Write helper scripts only in `hier/review/scratch/adj_<batch>/`, with the Write tool (bash heredocs here
  corrupt backslashes).
