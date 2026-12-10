# Note for adjudicators of the scaled review

Follow `hier/review/ADJ_BRIEF.md`, with these differences:

- Every row has one reviewer only (`a`; `b` is null). There was no second reviewer, so
  you are the only check. Be at least as strict as for the pilot.
- Source texts are in `hier/review/scale/<yyyy_n_m>/` (not `pilot/`), plus `nn.html(eli)`.
- Check first that the bylaw is still in force: laws can repeal bylaws in their final
  provisions ("prestaje važiti Pravilnik o ..."), and later bylaws can replace them.
  If the bylaw was repealed before today (2026-12-04), the verdict is REJECTED with reason
  "repealed by <eli>", unless the defect caused harm while it applied and the finding says
  so (then CONFIRMED with severity at most medium, and say "historical").
- Our consolidated law texts can miss amendments; check the NN amending acts.
- Write helper scripts only in `hier/review/scratch/<your batch id>/`, with the Write tool
  (bash heredocs here corrupt backslashes).
