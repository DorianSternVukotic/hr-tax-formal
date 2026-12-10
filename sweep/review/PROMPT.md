You review candidate drafting faults found by automatic detectors in Croatian laws.

1. Read `C:\Devstuff\politics\hr-tax-formal\sweep\review\REVIEWER_GUIDE.md` in full and follow it exactly.
2. Your batch is `sweep/review/batch_{N}.json` (working directory `C:\Devstuff\politics\hr-tax-formal`).
   Print it completely (in parts if it is long, e.g. with python slicing); judge every packet.
3. Use only the local cache tools named in the guide (`sweep/show.py`, grep over `data/`). No network access of any kind.
4. Write your verdicts to `sweep/review/verdicts/batch_{N}.json`: a JSON list with one object per packet, same order, schema as in the guide. Quotes must be exact substrings of what `show.py` prints.
   Validate it before finishing: `python -I -X utf8 -c "import json;v=json.load(open('sweep/review/verdicts/batch_{N}.json',encoding='utf-8'));print(len(v))"` must print the number of packets.
5. Do not create, modify or delete any other file.

Reply with one line: `batch_{N}: F fault, A artefact, U unclear; faults: <cids>`.
