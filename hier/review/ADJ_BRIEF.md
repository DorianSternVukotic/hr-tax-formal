# Adjudication: decide contested and high-stakes bylaw findings

Private research project. Do not contact anyone, post anything, or send any text to any
service. **No live requests to narodne-novine.nn.hr**: work from the local cache only
(`NN_OFFLINE=1`, see `hier/review/BRIEF.md` "Setup").

Two reviewers independently checked the same bylaws against their authorising laws, the
Ustav and EU law (brief: `hier/review/PILOT_BRIEF.md`). You get, per bylaw, the findings
that need a decision:

- **single**: only one reviewer reported it (the other did not);
- **agreed-high**: both reported it and one rated it high severity.

Input: `hier/review/adjudicate/<batch>.json`, a list of rows `{key, bylaw, kind, a, b}`
(`a` and `b` are the reviewers' findings; one may be null). Source texts:
`hier/review/pilot/<yyyy_n_m>/` and `nn.html(eli)`.

## For every row

1. **Re-read the provisions yourself** in NN HTML: the bylaw provision, and the law
   provision as in force on the bylaw's date and today, including every amending act (our
   consolidated texts can miss amendments, and laws are amended inside other laws too).
2. **Try hard to refute the finding.**
   - Is there another authorisation in the law, or in another law (ZUP, ZUS, GDPR)?
   - Is the "condition" really just a procedural detail?
   - Does the law define the term?
   - Does a later act fix it?
   - Is the bylaw quoting the law?
3. **Decide**:
   - CONFIRMED: a hierarchy defect a court or the Ustavni sud could accept, tied to exact text.
   - REJECTED: no defect, or a policy choice within the authorisation, or style.
   - UNSURE: depends on facts not in the texts (e.g. whether an unpublished decision exists),
     say which.
4. Instructional deadlines (adopting a bylaw late) are not a defect of the bylaw itself;
   record them as REJECTED with reason "instructional deadline" unless the bylaw's lateness
   left a legal gap that the finding shows.
5. Severity, if confirmed:
   - **high**: limits a right, imposes a duty, fee or sanction, or removes a remedy without
     a legal basis;
   - **medium**: a real conflict that affects how the rule is applied;
   - **low**: a wrong cross-reference, or an internal inconsistency a reader resolves.

## Output

Write a JSON list to the path in your task, one object per input row:

```
{"key": "...", "bylaw": "yyyy/n/m", "verdict": "CONFIRMED|REJECTED|UNSURE",
 "confidence": "sigurno|argument|pitanje", "severity": "high|medium|low|null",
 "category": "...", "bylaw_provision": "čl. X st. Y", "bylaw_quote": "<exact, max 300>",
 "law_provision": "...(eli)", "law_quote": "<exact, max 300>",
 "reason": "<2-5 sentences, English: why confirmed or rejected; name the decisive text>",
 "one_line": "<one sentence in plain English for a reader who is not a lawyer>"}
```

Quotes must be exact NN text. Check them with a script before writing. Finish with counts
per verdict and the 5 strongest confirmed items in one line each.
