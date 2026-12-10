# Semantic review: does the bylaw stay within its law, the Ustav and EU law?

Private research project. Do not contact anyone, post anything, or send any text to any
service. **No live requests to narodne-novine.nn.hr**: work from the local cache only. See
`hier/review/BRIEF.md` "Setup" for cache access (`NN_OFFLINE=1`, `nn.html(eli)`,
`data/nn_index.jsonl`).

## Inputs for each bylaw: `hier/review/pilot/<yyyy_n_m>/`

- `bylaw_as_published.txt`: the bylaw as published in NN, with its preamble (the legal basis,
  "Na temelju članka ...").
- `bylaw_consolidated_UNVERIFIED.txt` (only if it was amended): our automatic consolidation.
  It may be wrong. Quote from NN acts, not from it.
- `law_<slug>_at_bylaw_date_UNVERIFIED.txt` and `law_<slug>_today_UNVERIFIED.txt`: our
  consolidated text of each authorising law. It may miss amendments.
- `law_<slug>_acts.txt` lists every NN act naming the law: base, amendments, corrections and
  Constitutional Court decisions. **Before you claim the law lacks something, check the
  amending acts there** with `nn.html(eli)`.
- `hier/review/pilot/ustav_excerpt.txt`: the relevant articles of the Ustav.

## What to look for (hierarchy defects only, not policy disagreement)

1. **Ultra vires.** The bylaw sets conditions, duties, deadlines, fees, sanctions, grounds
   for loss of a right, or limits on rights that the law neither sets nor authorises the
   bylaw to set. Read the authorisation clause precisely: "način", "sadržaj", "oblik",
   "uvjete", "postupak". Ustav čl. 16: rights may be limited only by law. čl. 54–55: work
   and the choice of profession. čl. 37: personal data processing only under conditions set
   by law. čl. 48–50: property. čl. 49: entrepreneurship.
2. **Contra legem.** The bylaw contradicts the law: a different deadline, a different
   condition, a different competent body, or a definition that narrows or widens the law's.
3. **Missing mandatory content.** The law says the bylaw shall regulate X, and it does not.
4. **Procedure and form.**
   - Wrong issuer, or a missing required consent or opinion ("uz suglasnost", "na prijedlog",
     "uz prethodno mišljenje") that the preamble does not mention.
   - Legal basis pointing to an article that does not authorise this act.
   - Retroactive effect (Ustav čl. 90 st. 4: absolutely prohibited for bylaws).
   - Delegation of binding rules to documents published only on a website (Ustav čl. 90
     st. 1–2).
5. **Legal remedies.** The bylaw excludes or narrows an appeal or judicial review that the
   law (or ZUP/ZUS) gives (Ustav čl. 18–19).
6. **EU law.** Only if obvious from the text, e.g. the bylaw implements a repealed directive
   or contradicts a directly applicable regulation it cites.
7. **Internal defects that change meaning**: cross-references to the wrong stavak or
   article, duplicated or contradictory provisions.

Do **not** report:
- style;
- policy choices within the authorisation;
- anything you cannot tie to a specific provision of the law, Ustav or EU act.

Be adversarial with yourself. For each finding, state the strongest defence of the bylaw
and still conclude.

## Output

One JSON file per batch, at the path in your task: a list of findings.

```
{"bylaw": "yyyy/n/m", "title": "...", "id": "<eli>#<k>",
 "category": "ultra_vires|contra_legem|missing_content|procedure|retroactive|web_only|remedies|eu|internal",
 "bylaw_provision": "čl. X st. Y", "bylaw_quote": "<exact, max 300 chars>",
 "law_provision": "Zakon o ..., čl. A st. B (NN eli of the act that set it)", "law_quote": "<exact, max 300 chars>",
 "explanation": "<3-6 sentences, English; Croatian legal terms fine>",
 "defence": "<strongest argument the bylaw is fine>",
 "confidence": "sigurno|argument|pitanje",
 "severity": "high|medium|low"}
```

Meaning of `confidence`:
- `sigurno`: the text plainly shows the defect.
- `argument`: a serious argument that a court or the Constitutional Court could accept.
- `pitanje`: open, depends on interpretation.

Also include one entry per bylaw with `"category": "none"` if you found nothing, and say
briefly what you checked. Quotes must be exact text from NN HTML.
