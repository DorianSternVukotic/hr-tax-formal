# Verify: bylaws vs replaced laws, missing bylaws, retroactivity, wrong legal basis

Private research project. Do not contact anyone, post anything, or send any text to any
service. **No live requests to narodne-novine.nn.hr**: work from the local cache only
(`NN_OFFLINE=1`; setup in `hier/review/BRIEF.md` "Setup"). Use only your scratch folder
`hier/review/scratch/<pack id>/` for helper scripts; write them with the Write tool, not
bash heredocs (heredocs here corrupt backslashes). The bylaw catalogue is
`hier/out/bylaws.json` (every act from 2015 on is cached; many older bylaws are **not**
cached yet: say so when it matters, verdict UNSURE).

Input: `hier/review/<pack>.json`. Each item has an `id` and a `check`.

## Per check

- **H2_orphan** (items are families: one repealed law, its successor, the bylaws resting
  only on the repealed law). For the family, read the successor law's transitional and
  final provisions (and its amendments): does it keep the old bylaws in force ("propisi
  doneseni na temelju Zakona o ... ostaju na snazi do ...", "primjenjuju se ... u dijelu u
  kojem nisu u suprotnosti")? Until when? Did it set a deadline for the new bylaws? Then,
  for each bylaw: was it repealed or replaced (a later bylaw saying "prestaje važiti ...",
  or a new bylaw on the same subject under the successor law)? Verdicts per bylaw:
  - CONFIRMED_ORPHAN: no survival clause covers it and it was never repealed: a bylaw on
    the books with no legal basis;
  - CONFIRMED_OVERDUE: kept alive only by a transitional clause whose deadline for the
    new bylaw has passed (give the deadline);
  - FALSE_POSITIVE: kept alive with no deadline passed, or repealed / replaced (give ELI);
  - UNSURE.
- **H6_stale_law**: a bylaw in force cites a law no longer in force. Is the citation
  operative (a rule depends on it) or only historical (preamble basis, the act being
  amended)? Does the successor law or a general clause redirect references? CONFIRMED only
  if an operative provision points to a repealed law and a reader must guess the rule.
- **H1_deadline_missed / H1_no_bylaw_at_all**: a law in force ordered a bylaw by a
  deadline, and no bylaw citing that article exists. Search `hier/out/bylaws.json` and
  `data/nn_index.jsonl` titles for the bylaw under any name; check the bylaw might rest on
  a renumbered article, or on the law's later version; check whether the law later dropped
  the duty. CONFIRMED: no such bylaw exists today, and the deadline passed (give days
  overdue as of 2026-12-04). FIXED_LATER: adopted late (give ELI and delay).
- **H4_retroactive_entry / H4_retroactive_application**: Ustav čl. 90 st. 4 bans any
  retroactive effect of bylaws (only individual provisions of *laws* may be retroactive).
  CONFIRMED if the bylaw enters into force or applies from a date before its publication
  and the effect is real (it governs facts before publication). Note whether it burdens or
  only benefits; both are unconstitutional for bylaws, burden is high severity.
- **H3_no_authorisation**: the preamble cites an article that does not authorise this
  bylaw. Check the article in the version in force on the bylaw's date (including the
  amending act it cites); check other articles of the law that might authorise it.
- **abolished_body / old_ministry**: the bylaw assigns a task to a body that no longer
  exists under that name. CONFIRMED only if no general succession clause (e.g. Zakon o
  ustrojstvu i djelokrugu tijela državne uprave) resolves it, or if the body was abolished
  and its tasks split.

## Output

Write a JSON list to the path in your task, one object per item (H2: one per bylaw):

```
{"id": "...", "eli": "bylaw eli", "verdict": "CONFIRMED|CONFIRMED_ORPHAN|CONFIRMED_OVERDUE|FIXED_LATER|FALSE_POSITIVE|UNSURE",
 "severity": "high|medium|low|null", "law_eli": "eli of the decisive law act", "article": "čl. X st. Y",
 "quote": "<exact NN text, max 300>", "deadline": "yyyy-mm-dd or null", "fixed_by": "eli or null",
 "explanation": "<2-4 sentences, English>", "one_line": "<plain English, one sentence>"}
```

Severity: high = rights, duties, fees or sanctions applied without a valid basis, or a
retroactive burden; medium = a real gap or an operative dead reference; low = formal.
Quotes must be exact NN text, checked with a script. Finish with counts per verdict and
anything systematic.
