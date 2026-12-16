# Law-grouped review: several bylaws of one law, one reviewer

Same task, rules and output format as `hier/review/PILOT_BRIEF.md` (read it first, and the "Setup" section of
`hier/review/BRIEF.md`). The differences:

## Inputs: `hier/review/lawgroup/<batch>/`

- At the batch root, each authorising law ONCE: `law_<slug>_today_UNVERIFIED.txt` (our consolidated text in
  force today; may miss amendments), `law_<slug>_acts.txt` (every NN act naming the law) and
  `law_<slug>_SHAKY.txt` (articles where our consolidation failed to apply an amendment, and amending acts it
  never merged: before relying on an article listed there, rebuild its wording from the NN acts). There is no
  at-the-bylaw's-date text: you judge the bylaw as it stands today against the law as it stands today. Rebuild
  an older version from the NN acts only if a finding depends on it.
- One folder per bylaw `<yyyy_n_m>/` with `bylaw_as_published.txt` and, if amended,
  `bylaw_consolidated_UNVERIFIED.txt`. Amending acts of the bylaw: search `data/nn_index.jsonl` by its title.
- `ustav_excerpt.txt`.

A packed batch (its law in `lawgroup_batches.json` reads `a+b+c`) joins two or three small groups: judge each
bylaw against the law(s) its own preamble cites, not against the other groups' laws.

Work efficiently: read the law once, then go bylaw by bylaw. Use scripts (grep, article extraction) rather
than reading whole files when a file is long. Do not paste whole files into your context.

## Scope

- **First check each bylaw is still in force today (the date is in your task)**: a later bylaw with the same or a similar
  title, a repeal in a law's final provisions ("prestaje važiti ..."), or an act spent by its own terms
  (a one-off measure, a past year). If it is not in force, write one entry `"category": "none"` whose
  explanation starts with "Repealed by <eli>" or "Lapsed: <why>", and do not review it further.
- Then review it against the law in force today, the Ustav and EU law, as PILOT_BRIEF says.

## Rules

- You are the first and only reviewer. Every `medium` and `high` finding with confidence `sigurno` or
  `argument` goes to an adjudicator who will try to refute it. `pitanje` findings and `low` findings are recorded
  but NOT adjudicated (in rounds 3-4 only 16% of `pitanje` findings held up). So: if you can name the two texts
  that conflict and quote them, the finding is `argument` even when the other side has a reply; use `pitanje`
  only for a doubt you cannot tie to a conflicting text. Do not inflate a cross-reference error to medium.
- Before you claim the law lacks something, check its amending acts (`law_<slug>_acts.txt`, then
  `nn.html(eli)`), and whether another law gives the authorisation (ZUP, ZUS, the GDPR implementation act,
  sector laws named in the preamble).
- **Search before any "no legal basis" finding.** Before you write that a bylaw rule lacks a basis in law
  (missing authorisation, fee, duty, sanction or register without a basis), run the full-text search over the
  cached acts, first in the authorising law, then in all laws:
  `NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "<stems of the subject>" --law "<law's name, slug or ELI>"`
  and `... --laws-only`. Write stems with `*` (Croatian inflects: `naknad* evidencij*`; `--stem` does it for
  you; diacritics are ignored), read the top 20 hits of each, and name in the explanation the queries you ran and
  any hit you set aside. A hit with kind `law` is our consolidated text (UNVERIFIED): confirm it against
  `nn.html(eli)` before relying on it. Tested on 46 earlier rejections where the authorisation was missed, this
  search showed the provision in the top 20 for 20 of them, often below the top 5, so read all 20. It does not
  replace reading the articles you already cite: most such rejections came from misreading those. If
  `data/nn_fts.sqlite` is missing, build it once with `NN_OFFLINE=1 python -I -X utf8 tools/nn_fts_build.py`
  (about 2 minutes, 1.2 GB; local files only).
- Check every quote with a script against `nn.html(eli)` text before writing it.

## Lessons from rounds 3-4 (adjudicators rejected 257 of 448 medium/high findings)

- **Authorisation elsewhere (about 35% of rejections).** Before writing that the law does not provide for
  something, search the whole law (all articles, not only the one the preamble cites) and the laws the preamble
  names for the subject's key words, and say in the explanation what you searched. Sector laws often carry the
  basis in a paragraph far from the delegation.
- **Bylaw or provision not in force (about 15%).** Findings on bylaws or clauses that were repealed, replaced or
  spent were all rejected. Do the in-force check first, also clause by clause (one-off deadlines, past years,
  transitional rules).
- **Stale law text (about 14%).** Most of these were articles listed in `law_<slug>_SHAKY.txt`: check it first.
- **Restating the law or ZUP (about 10%)** and **EU law requiring the rule (about 4%)**: as below.
- **Doubtful findings.** Only 16% of `pitanje` findings were confirmed, so they are no longer adjudicated (see
  Rules). Still record a real doubt, and say in one sentence what text would settle it.
- **Severity.** Adjudicators raised 28 of your medium findings to high: a rule that imposes a fee, duty or
  sanction, or removes a remedy, without a legal basis is high.

## Lessons from the first round (the adjudicator rejected 38% of findings; these were the causes)

- **Amendments you did not see.** `law_<slug>_acts.txt` can miss acts that change the law from outside (another
  law's final provisions, partial repeals, renumbering). Before relying on an article, search
  `data/nn_index.jsonl` for later laws whose text names the law, and read the version in force today. Big
  reforms renumber and rewrite articles (e.g. the Pomorski zakonik in 2019/17/360 deleted čl. 117, added
  čl. 49.lj and rewrote čl. 376): quote today's wording, not an older one.
- **Authorisation in another paragraph or law.** Before writing "the law does not authorise X", search the
  whole law for the subject (e.g. the electronic-communications law lets the consumer pravilnik suspend a
  service in a paragraph far from the one cited in the preamble), and the laws the preamble names.
- **Restating the law is not a defect.** A clause saying "no appeal, an administrative dispute may be brought"
  only restates ZUP/ZSDU when the decision is a minister's or a regional office's (no higher body). Flag it only
  where an appeal would otherwise lie.
- **Unequal treatment needs a comparison.** Before claiming a group is treated worse, check the sister rulebook
  for the comparable group (it often has the same rule).
- **The law changed after the bylaw.** Look for the reverse case too: a later amendment of the law gives a
  right or an option (e.g. filing on paper as well as online, a longer deadline, an appeal) that the bylaw,
  never brought into line, still denies. Check every amendment of the law after the bylaw's date.
- **EU law.** Consider: discrimination against EU citizens or providers established in other Member States
  (residence, seat, fees, recognition of qualifications), technical regulations not notified to the
  Commission (Directive 2015/1535), and directives the bylaw transposes wrongly.
- **Severity is literal.** A rule that limits a right, ends a claim, imposes a fee or a duty, or removes a
  remedy without a legal basis is `high`, even if it looks minor.
- **Severity**: high = limits a right, imposes a duty, fee or sanction, or removes a remedy without a legal
  basis, or is retroactive to someone's detriment; medium = a real conflict that affects how the rule is
  applied; low = a wrong cross-reference, or an internal inconsistency a reader resolves.
- Read only: your batch folder, the briefs named here, `data/nn_index.jsonl`, the NN cache through
  `nn.html`, and the code in `ingest/`, `hier/` (`.py` files). **Do not open** any other file under
  `hier/review/` (other batches, `scale_out/`, `pilot_out/`, `adjudicate/`, `scale_adjudicate/`,
  `verdicts_h/`, `lawgroup_out/`), anything under `hier/out/report/`, or `hier/gold/`. Earlier reviews of
  some of these bylaws exist; your review must be independent of them.
- Helper scripts only in `hier/review/scratch/<batch>/`, written with the Write tool (bash heredocs corrupt
  backslashes). Write nowhere else except your output file. No web requests; contact no one.

## Output

The JSON list (PILOT_BRIEF format) at the path in your task, with at least one entry per bylaw. Finish with
counts by severity and confidence, and the strongest 3 findings in one line each.
