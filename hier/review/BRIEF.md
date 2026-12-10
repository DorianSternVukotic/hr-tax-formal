# Reviewer brief: verify mechanical candidates (Croatian legislation audit)

Private research project. Do not contact anyone, post anything, or send any text to any
service. **No live requests to narodne-novine.nn.hr**: work from the local cache only.

## Setup

Run Python as `NN_OFFLINE=1 python -I -X utf8 script.py` from the repository root (`python3` where `python` is
Python 2; on Windows use Git Bash). The texts come from `tools/get_data.py` (see AGENTS.md section 5).
In scripts: `sys.path[:0] = ["ingest", "hier", "sweep", "audit"]`, then:

- `import nn, parse`
- `nn.html(eli)`: the NN HTML of an act, e.g. `nn.html("2026/87/1100")`. Raises
  FileNotFoundError if the act is not cached.
- `parse.parse_act(html, eli)` returns `{title, articles: [{num, heading, paras}]}`.
- `parse.parse_amending(html, eli)` returns amending instructions.
- `data/nn_index.jsonl`: every NN act as `{eli, title}`, 1990–2026. Find all amendments of a law by
  title (e.g. titles containing "Zakona o proračunu").
- `sweep/corpus/<slug>/versions/<date>.json`: **our** consolidated law text, and
  `sources.json` lists the acts we applied. **Do not trust it.** It misses amendments of
  renamed laws and some failed amending instructions. Always confirm against NN acts.
- `hier/common.py` has helpers: `law_text(slug)`, `sources(slug)`, `labelled(paras)`.
- EU acts: `hier/eurlex.py` has `lookup([celex, ...])`, which queries the EU Publications
  Office with CELEX numbers only. It is cached and rate-limited. Use it sparingly, only to
  identify an intended act.

## For every candidate in your pack

1. **Find the text in NN as published.** Identify the act (base law or amendment) that
   introduced the quoted wording. Give its ELI and article.
2. **Check it is still law today** (2026-12-04). Look at every later amending act of that law
   in `nn_index.jsonl`, including ones our corpus missed. Look also at Constitutional Court
   decisions on it if cached. If a later act corrected it, the verdict is FIXED_LATER, with
   that ELI.
3. **Try to disprove it.** Assume the detector is wrong until the text proves otherwise.
   Legitimate repetition, an intended word, a reference that the law resolves elsewhere:
   all of these make it FALSE_POSITIVE.
4. **Judge severity.**
   - high: changes rights, duties, sanctions or legal certainty, e.g. a fine provision
     pointing at the wrong EU act, or a retroactive whole law.
   - medium: a real defect that a reader can resolve with effort.
   - low: cosmetic, e.g. a typo, or a stale name the law resolves by a general clause.

## Output

Write a JSON list to the path given in your task. One object per candidate:

```
{"id": "...", "verdict": "CONFIRMED|FIXED_LATER|FALSE_POSITIVE|UNSURE", "severity": "high|medium|low|null",
 "eli_source": "yyyy/n/m", "article": "čl. X st. Y", "quote": "<exact NN text, max 300 chars>",
 "fixed_by": "eli or null", "explanation": "<2-4 sentences, English; Croatian legal terms fine>",
 "fix_suggestion": "<short>"}
```

Quotes must be copied exactly from NN HTML text, not from our corpus. Finish with a short
summary of the counts per verdict, and anything systematic you noticed.
