# Working in this repository (people and AI agents)

This file is the single set of instructions for everyone who works here: people, Claude Code, Codex, Gemini CLI,
Cursor and any other agent. `CLAUDE.md` and `GEMINI.md` only point here. Read all of it before your first change.

The project checks Croatian bylaws (pravilnici, uredbe, odluke) against the laws that authorise them, the Ustav
and EU law. Results are in `hier/out/report/`; the history of each round is in `hier/review/STATUS.md`.
It is research, not legal advice: consolidated texts marked `UNVERIFIED` are machine-built and can be wrong.

## 1. Rules (binding for every person and agent)

1. **Research only, no outreach.** Do not contact any authority or outside party about findings: ministries,
   Porezna uprava, Vlada, Sabor, Narodne novine, e-Savjetovanja, courts, regulators, the press. No emails,
   comments, consultations, issues or pull requests elsewhere. Any outreach is the maintainer's decision alone.
2. **Publish only through this repository**, and only what `.gitignore` admits. Never `git add -f` an ignored
   file. No gists, posts, pastes or uploads of project material.
3. **Narodne novine: cache only.** Set `NN_OFFLINE=1`. Only the one designated fetcher (a `fetch-*` task, one
   process, 2-3 requests per second) downloads from narodne-novine.nn.hr. Missing acts: open a `fetch-*` task.
4. **Courts.** Do not crawl odluke.sudovi.hr or any site whose robots.txt disallows it. Never name companies or
   private persons from court decisions in anything committed here.
5. **EUR-Lex:** SPARQL by CELEX number only, sparingly. Do not cite EU provisions from memory as if checked.
6. **Quotes:** every quote of a legal text is checked verbatim by a script against the cached NN act before it
   is written. Say what you could not check.
7. **Python:** standard library only, run as `python -I -X utf8 script.py`. Write scripts as files, not shell
   heredocs (heredocs corrupt backslashes). No new dependencies, no PATH changes.
8. **Blind review:** a reviewer does not open other reviews, adjudications, `hier/out/report/` or `hier/gold/`;
   an adjudicator does not open other adjudications. Results stay independent that way.
9. **Git hygiene:** no secrets; commit with your GitHub noreply address; never force-push, rewrite history or
   delete someone else's work.
10. When unsure whether something is allowed, do not do it: `task.py block` the task with your question.

## First time in this repository

1. Accept the GitHub invitation (write access), clone, and work in the repository root.
2. `git config user.email <your GitHub noreply address>` and `git config task.owner "<you>/<agent>"`.
3. `python -I -X utf8 tools/get_data.py` (0.75 GB download, 6.4 GB on disk).
4. `python -I -X utf8 tools/task.py list`, pick a task, `claim` it, then read the briefs it needs.

## 2. Coordination: claim first, push as you go

The task board is `tasks/<ID>.md`, one file per task, kept with `tools/task.py`. Every command pulls first and
pushes at once, so everyone sees a claim within seconds of making it.

```
git config task.owner "<person>/<agent>"     # once per clone, e.g. alice/claude-code, bob/codex
python -I -X utf8 tools/task.py list         # open and claimed tasks
python -I -X utf8 tools/task.py claim G44    # start ONLY after it prints "CLAIMED G44"
python -I -X utf8 tools/task.py beat G44 "review done: 14 findings, 9 to adjudicate" --add hier/review/lawgroup_out/G44.json
python -I -X utf8 tools/task.py done G44 "6 confirmed, 3 rejected" --add <outputs> --tokens 2.1M
python -I -X utf8 tools/task.py release G44 "why"        # giving up: back to open
python -I -X utf8 tools/task.py block G44 "what is needed"
python -I -X utf8 tools/task.py note G44 "remark"        # anyone, on any task
python -I -X utf8 tools/task.py new fix-zkp-409a --title "..." --body "scope, inputs, done when"   # propose work
```

- **Claim before you start** anything that takes more than a few minutes or writes files others read. If
  `claim` says the task is taken or prints `LOST RACE`, someone else got there first: pick another task.
  Two simultaneous claims cannot both succeed; the loser's tool drops its claim and leaves its files alone.
- **Push as you go.** At every milestone run `beat` with `--add` for the files you produced, so partial results
  are safe and visible. Beat at least every 3 hours of work and before you stop for the day.
- **Claims expire** 12 hours after the last beat (`--hours N` on `claim` or `beat` for longer steps). Someone else
  may then take the task over with `claim --takeover`; the takeover is logged. If you come back to your own
  expired task, claim it again.
- **One task at a time** per owner, except an orchestrator running several batches in parallel: claim all of them
  first, then launch the workers.
- **Only the top-level session runs git.** Subagents and workers write files; the session that claimed the task
  commits them through `task.py`. This keeps pushes from one machine few and ordered.
- **Don't edit tasks you don't own** except with `note`. Found a problem in someone else's output? `note` their
  task or open a `fix-*` task; do not change their files.
- **Task ids:** `G<nn>` for a law-group batch (review and adjudication together); otherwise a prefix and a short
  name: `plan-r<n>`, `integrate-r<n>`, `fix-*`, `infra-*`, `fetch-*`, `data-*`.
- **Offline or push failing?** Do not start unclaimed work. You may continue a task you already hold.

## 3. The batch pipeline

**Plan (task `plan-r<n>`, one owner).** Pick the next batches and create their tasks in one push:

```
NN_OFFLINE=1 python -I -X utf8 hier/review/select_lawgroup.py new 60 6
python -I -X utf8 tools/task.py new G44 G45 G46 --title "law-group batch" \
    --add hier/review/lawgroup_batches.json hier/review/lawgroup_bylaws.json
```

If `new` reports a conflict, someone selected at the same time: run
`git checkout -- hier/review/lawgroup_batches.json hier/review/lawgroup_bylaws.json`, then plan again.
When `new` picks nothing more (every law left has fewer than 3 bylaws), plan with
`select_lawgroup.py pack 60 3 5` instead: two or three small groups per batch, up to 5 bylaws.

**Each batch `G<nn>` (one owner):**

1. `task.py claim G44`
2. `NN_OFFLINE=1 python -I -X utf8 hier/review/make_group_texts.py G44` builds `hier/review/lawgroup/G44/` (local
   only; needs the data, section 5) including `law_<slug>_SHAKY.txt`.
3. Reviewer run (prompt in `hier/review/PROMPTS.md`) writes `hier/review/lawgroup_out/G44.json`.
   Then `task.py beat G44 "review: ..." --add hier/review/lawgroup_out/G44.json`.
4. `python -I -X utf8 hier/review/make_group_adjudication.py G44` writes `lawgroup_adjudicate/J_G44.json`.
5. Adjudicator run, a separate session on the strongest model, writes `lawgroup_adjudicate/out_G44.json`.
   Check it has exactly one row per key of `J_G44.json`.
6. `task.py done G44 "C confirmed, R rejected, U unsure" --add hier/review/lawgroup_adjudicate/J_G44.json
   hier/review/lawgroup_adjudicate/out_G44.json --tokens <total for review and adjudication>`

**Integrate (task `integrate-r<n>`, one owner, after the round's batches are done).** Only this owner rebuilds
and commits `hier/out/report/`, `hier/review/lawgroup_eval*.json` and `hier/out/token_usage.json`:

```
python -I -X utf8 hier/token_usage.py
python -I -X utf8 hier/review/eval_lawgroup.py G16-G<last>
python -I -X utf8 hier/review/eval_lawgroup.py G01-G15
python -I -X utf8 hier/report_tables.py
python -I -X utf8 hier/report_main.py
python -I -X utf8 hier/review/scratch/build_all_findings.py
```

Then add a short round section to `hier/review/STATUS.md` (what changed, counts, cost) in the same push.
`hier/token_usage.py` reads the maintainer's own Claude Code transcripts, so token totals from other machines
come from the `tokens:` field that each `task.py done` records.

## 4. Notes per agent

- **Claude Code:** run reviewers and adjudicators as background subagents, the reviewer on Sonnet, the adjudicator
  on Opus, with the descriptions given in `PROMPTS.md`. Only the parent session runs `task.py`. Sum subagent
  tokens for `--tokens`.
- **Codex, Gemini CLI, Cursor and others:** run each step as a new session given its prompt from `PROMPTS.md`;
  never review and adjudicate the same batch in one session. Put the model in the owner string
  (`bob/codex-<model>`) and report tokens if your tool shows them.
- **Everyone:** stay inside your batch's files. Read the briefs (`LAWGROUP_BRIEF.md`, `ADJ_BRIEF.md`, `BRIEF.md`);
  they hold the legal method, the severity scale and the lessons from earlier rounds.

## 5. What is in git, and the data

In git: code, briefs, the task board, review and adjudication outputs, reports. The texts themselves are a public
download, not in git, because of their size:

```
python -I -X utf8 tools/get_data.py      # both bundles, checked by SHA-256, unpacked in place
```

- `nn-cache.zip`: `data/raw/` (every Narodne novine act and its ELI metadata as fetched), `data/nn_index.jsonl`
  (the index of NN entries), `data/eurlex/` (cached EUR-Lex SPARQL results).
- `corpora.zip`: what was built from the cache: consolidated laws `sweep/corpus/<law>/`, consolidated bylaws
  `hier/bylaw_corpus/<eli>/`, the tax corpus `corpus/`, and the catalogues in `hier/out/*.json` (bylaws,
  authorisations, what is in force).

Acts are read through `ingest/nn.py` (`nn.html(eli)`); per batch, `make_group_texts.py` copies the relevant texts
into `hier/review/lawgroup/<batch>/`. The bundles are a snapshot (the tag and cut-off are in
`tools/data_manifest.json`); the maintainer refreshes them with `tools/make_data_bundle.py` after a `fetch-*` task.
Never commit data files; `.gitignore` keeps them out. Source: Narodne novine (narodne-novine.nn.hr), official
texts; EUR-Lex data (c) European Union. Copies of zakon.hr texts and court material are not distributed.

## 6. Git conventions

- Everyone works on `main` in small commits; `task.py` pulls with `--rebase --autostash` before each push.
- Board commits are written by `task.py`. Other commits: `<task id>: <what changed>`.
- A conflict outside `tasks/`: resolve it by hand, keep both sides' work, and `note` the other owner's task.
- Line endings are normalised by `.gitattributes`; write files as UTF-8.
