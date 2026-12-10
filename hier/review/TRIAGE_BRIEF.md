# Triage: clear out findings that the texts plainly refute

Private research project on Croatian bylaws (hierarchy of norms). Work from the local cache only
(`NN_OFFLINE=1`; see the "Setup" section of `hier/review/BRIEF.md`). No web requests; contact no one.

A reviewer read bylaws against their law and reported findings. An expensive adjudicator decides them later.
Your job is cheaper and narrower: **find the findings that a quoted text plainly refutes**, so the adjudicator
does not spend time on them. Everything else passes through untouched. A real defect wrongly rejected here is
lost for good, so reject only on one of the grounds below, with the decisive text quoted.

## Input

A JSON list of rows `{key, bylaw, kind, a}` (`a` = the reviewer's finding). Source texts for row key `Gxx-nn`:
`hier/review/lawgroup/Gxx/` (the law at the root: `law_<slug>_today_UNVERIFIED.txt`, `law_<slug>_acts.txt`,
`law_<slug>_SHAKY.txt` if present; one folder per bylaw), plus `nn.html(eli)` for any NN act and
`data/nn_index.jsonl` to find acts by title. Our consolidated texts can miss amendments (see SHAKY): quote
the NN act itself.

## Grounds for REJECT (only these)

1. **Not in force**: the bylaw, or the provision, was repealed, replaced or is spent (one-off, past year).
   Quote the repealing or replacing text, or the clause that makes it spent.
2. **Authorisation exists**: the law (any article, not only the one the reviewer cited) or another law named in
   the bylaw's preamble expressly provides for what the finding says lacks a basis. Quote it.
3. **Restates the law**: the bylaw repeats what the law (or ZUP / ZUS) itself says. Quote the law.
4. **Fixed or changed**: a later amendment of the bylaw or the law removed the conflict. Quote it.
5. **Misread**: the bylaw text does not say what the finding claims. Quote the bylaw.

Everything else is **PASS**: EU-law questions (no EU texts in the cache), severity, policy, "probably fine",
doubt, or any case where you would need judgment rather than a quote. When unsure, PASS.

## Output

A JSON list, one object per input row, same `key`:

```
{"key": "...", "decision": "REJECT|PASS", "ground": "1-5 or null",
 "eli": "<act holding the decisive text, or null>", "provision": "čl. X st. Y",
 "quote": "<exact NN text, max 300, or null>", "reason": "<1-3 sentences, English>"}
```

Check every quote verbatim against `nn.html(eli)` with a script before writing. Helper scripts only in
`hier/review/scratch/<your task folder>/`, written with the Write tool (bash heredocs corrupt backslashes).
Do not open adjudication outputs (`hier/review/lawgroup_adjudicate/out_*`, `adjudicate/`,
`scale_adjudicate/`, `verdicts_h/`), `hier/out/report/` or `hier/gold/`.
Finish with counts per decision and ground.
