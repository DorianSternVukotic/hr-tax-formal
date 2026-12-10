# Verify: Constitutional Court decisions and retroactive provisions vs the legislator

Private research project. Do not contact anyone, post anything, or send any text to any
service. **No live requests to narodne-novine.nn.hr**: work from the local cache only
(`NN_OFFLINE=1`; setup in `hier/review/BRIEF.md`). Use your own scratch folder
`hier/review/scratch/<your pack id>/`.

Input: `hier/review/<pack>.json`, a list of candidates with an `id` and a `check`:

- **U1_lapsed_without_replacement**: the Ustavni sud annulled provisions (or a whole act)
  with deferred effect ("prestaju važiti s danom ..."), and our scan found no act of the
  legislator (or of the issuer, for bylaws) that replaced them by that date.
  Questions: did the provisions lapse? Was a replacement published before the date? If
  late, how long was the gap, and what did the gap leave unregulated? A replacement
  published later is still a gap (the decision's date is binding).
- **U2_reenacted / U2_reenacted_bylaw**: after the annulment, the legislator or issuer
  re-enacted the same or essentially the same rule. Compare the annulled text with the new
  one and with the Court's reasons. Re-enacting an annulled rule without removing the
  reason for the annulment is the defect (Ustavni zakon o Ustavnom sudu čl. 31, 77).
- **U3_corpus_not_applied**: our corpus still shows annulled text. This is a check of
  **our** data, not of the legislation. Confirm the annulment took effect and say so
  briefly; verdict DATA_ONLY.
- **U4_warning**: the Court issued a warning or an instruction to the legislator
  (e.g. "nalaže se", "upozorava se", a deadline). Was it acted on? By which act, when?
- **R_retroactive**: a law's provision enters into force or applies from a date before
  its publication. Ustav čl. 90 st. 4–5: no retroactivity, except individual provisions of
  a law for especially justified reasons. Questions: is it the whole act or individual
  provisions? Does it burden anyone (reduce a right, impose a duty or a charge), or only
  benefit? Is the provision still in force today? Did the Ustavni sud rule on it (search
  cached decisions by the law's name and NN number)?

Decisions: find them with `data/nn_index.jsonl` (titles "Odluka Ustavnog suda ..." /
"Rješenje Ustavnog suda ...", often only a case number) and `hier/out/usrh_decisions.json`
(parsed operative points). Read the decision's reasons in `nn.html(eli)`.

## Output

Write a JSON list to the path in your task, one object per candidate:

```
{"id": "...", "verdict": "CONFIRMED|FIXED_LATER|FALSE_POSITIVE|DATA_ONLY|UNSURE",
 "severity": "high|medium|low|null", "decision": "eli or null", "act": "eli of the affected act",
 "gap": "yyyy-mm-dd..yyyy-mm-dd or null", "fixed_by": "eli or null",
 "quote": "<exact NN text, max 300>", "explanation": "<2-5 sentences, English>",
 "one_line": "<one sentence for a reader who is not a lawyer>"}
```

Severity: high = a legal gap in rights, elections, taxes or sanctions, or an annulled rule
re-enacted; medium = a gap or a retroactive burden of limited scope; low = formal. Quotes
must be exact NN text, checked with a script. Finish with counts per verdict and the
strongest items in one line each.
