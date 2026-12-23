# Pipeline status (orchestrator notes; updated 2026-12-04 ~21:00 CET)

## Standing rules
- User: check usage every 30 min (cron job at :13/:43 runs mcp__ccd_session_mgmt__get_usage); at >=70% of any
  applicable plan limit, wrap up and pause (stop new agents, regenerate report, record what is left).
- Track tokens: `python -I -X utf8 hier/token_usage.py`; report section in REPORT.md.
- No contact with authorities; publish nothing without permission; NN_OFFLINE=1 for agents; one NN fetch process.
- Build adjudication inputs only after the reviewer's completion notification:
  `python -I -X utf8 hier/review/make_scale_adjudication.py S25` (batch ids as args).

## Scale review (30 batches S00-S29; S24-S29 random stratum mostly)
- Reviews done: all 30.
- Adjudications done: all done (37 files).
- Side findings verified (verdicts_h/side.json: 12 conf incl. our-data row 12, 1 FP) -> Appendix B5.
- To do after each review: make_scale_adjudication.py <id>, then launch adjudicator (prompt template =
  ADJ_BRIEF + SCALE_ADJ_NOTE, output out_<id>.json, scratch adj_<id>/).

## After all adjudications
1. Blind re-check: `python -I -X utf8 hier/review/make_recheck.py 30 2` -> J_RC0/J_RC1 in
   scale_adjudicate/recheck/; launch two fresh adjudicators (output recheck/out_RC<i>.json); then
   `make_recheck.py --compare` -> compare.json. Add agreement rate to the report (S07 11/11 and S08 15/15
   confirmed raised the question of lenient adjudicators).
2. `python -I -X utf8 hier/report_tables.py` then `hier/report_main.py` -> hier/out/report/REPORT.md.
3. Side findings in hier/review/side_findings.md: quote-check them (one small verifier) before Appendix B.
4. Token usage final: hier/token_usage.py; REPORT.md token section.
5. Private doc via docs connector (not shared); final reply to user.

## Verifiers
- H packs: h1_0 h1_1 h2_0 h2_1 h2_2 h6 hx_0 hx_1 all done (verdicts_h/).
- Ustav: ustav_0 done (17 conf), ustav_1 done (2 conf: abortion law 1978, public order law 1977 never
  replaced), ustav_2 done, ustav_3 done (6 conf, 3 fixed later).

## Catalogue
- Rebuilt with list-aware repeals + list-item fix (run_catalog3.log): 10,245 bylaw acts, 5,717 base,
  3,370 in force?; 2023/96/1433 correctly in force. Checks rerun (run_bylaw_checks4.log).
- NN old-bylaw fetch (b19kve9t1) status unknown; check before final numbers; rerun catalogue+checks if more cached.

## Notes for the report
- Adjudicators' severity calibration varies (brief: any fee/sanction without basis = high).
- H2: survival clauses missed by detector; overdue successor bylaws are the systemic issue.
- U4 detector: most "nalaže se" are case-level orders (19/26 false positives).
- strata: exclude bylaws whose 'none' entry says repealed/lapsed (S10 2023/81/1286, S15 2019/116/2319, S20 2016/72/1710, ...) from denominators
- S14-09 rejection cites Reg. 2019/1020 Art. 14(4)(h), 16(5) and Dir. 2014/90/EU in Annex I from memory: check via EUR-Lex SPARQL (CELEX 32019R1020) before relying on it.
- S14 side note (not reviewed): 2025/104/1464 čl. 11 uses 20-6 h night for pupils; ZoR čl. 69 st. 2 uses 19-7 h for minors in industry.
- S22-04 UNSURE because 2023/21/365 (Izmjene Pravila HOK) is not cached; S23-22 correction 2026/135/1681 not cached.
- Dedupe in narrative: U2L_41 = U1_08 (electoral districts gap 2023-10-01..11-02); U2L_02 = U1_01 (Prekrižje Plešivičko); U2B_05 = U4_07 (school enrolment).
- Our consolidated Zakon o cestama still has 2011 čl. 71 st. 1 ('obvezujuće'), replaced by 2013/54 čl. 31 (found by adj S28) -> Limits section.
- ~20:30: all 37 scale adjudications done; recheck J_RC0/J_RC1 (30 items) running -> then make_recheck.py --compare, report_tables, report_main (recheck line auto-added).
- report_main now has: Ustav highlights section (hand-written, USTAV_HIGHLIGHTS), dedupe map USTAV_SAME (28 distinct cases), limits on severity calibration and our data errors. report_tables: B5 side findings; zombie laws excluded from laws total (87 confirmed).
## Done (2026-12-04 evening)
- All 30 reviews, 37 adjudications, recheck (26/30 = 87%), side findings (B5), ustav_0..3 done.
- NN fetch finished (32,097 acts); catalogue rebuilt (run_catalog4.log: 21,853 acts, 13,718 base, 6,690 in force?), checks rerun (run_bylaw_checks5.log).
- Projection frame frozen: hier/out/bylaw_candidates_frame.json (candidates the samples were drawn from); population recount in scale_population.json (2015+ frame 1,829; 795 pre-2015 not sampled).
- Private doc: (private doc, not in the repo) (not shared).
- Open follow-ups: H2 pool now 3,239 (3,015 pre-2015) unverified; pre-2015 bylaws not sampled; S14-09 EU citations from memory.
## Round 2 (user: "Only review the currently in force ones")
- Older in-force sample: select_old.py -> old_bylaws.json (30 of 794 eligible), batches S30-S35 (stratum random_old), reviewers running; old_frame=794 in scale_population.json; report_tables projects random_old.
- Fetched 23 missing acts (scratch/fetch_missing.py); resolver running -> verdicts_h/resolve_missing.json (apply to out_*/ustav_2 after).
- S14-09: SPARQL shows 32019R1020 cdm:work_cites_work 32014L0090 (fits Annex I listing); article points 14(4)(h)/16(5) still from memory.
- Next: sample of new H3/H4 candidates (in-force bylaws only), then adjudicate S30-S35, report + doc update.
- Resolver applied (apply_resolve.py; backups in $TEMP/bylaw_bak/resolve): S22-04 -> CONFIRMED medium; S23-22/S27-00/S12-12 caveats cleared; U2B_23/24/29 -> FALSE_POSITIVE. Side note: Vrhovine 2004/8/245 applied taxes from 1.1.2004 but entered into force 29.1.2004 (before the ruling; replaced 2007) - historical, not added.
- Older sample: catalogue misses found by reviewers: 1992/44/1099 repealed by name by Uredba NN 59/1993 čl. 20; 2011/1/8 repealed by 2013/76/1549 čl. 5; lapsed without express repeal: 1992/13/281, 2014/55/1032, 2011/38/915, 2009/97/2478. -> Limits: "in force" for older bylaws overstates.

## Round 2 finished (2026-12-04, ~22:10 UTC)
- Older random stratum (S30-S35, pre-2015): 30 drawn, 6 repealed/lapsed (in-force share 80%, CI 63-90%), 24 reviewed.
  17/24 with a defect, 8/24 medium or high, 4/24 high. Projection to 794 catalogued (~635 in force): ~450 / 212 / 106.
  New high findings: S34-09 detectives may publish data (2011/121/2415 čl. 4), S34-02 hybrids strictly protected
  (2013/144/3086 čl. 4 st. 4), S32-10 treatment team sets length of minors' compulsory treatment (2013/150/3177 čl. 9),
  S33-05 medical-device maker registration conditions (2013/84/1875 čl. 12-13). S34-06 UNSURE (Nazor award procedure).
- Scaled review totals: 180 bylaws, 308 confirmed (51 high, 144 medium, 113 low). All bylaw findings: 500 (71 high).
- Seafarers' contribution-base orders: verdicts_h/seafarers.json. Order in force (2025/156/2357) not retroactive;
  10 of 12 orders 2015-2026 applied retroactively from 1 January (pattern note only, not counted).
- Report regenerated (report_tables, token_usage, report_main); private doc updated (rev 14).
- Tokens to 21:59 UTC: 2,106,692,318 in 11,472 requests; 123 sub-agents.
- Not done, by decision: H2's 3,239 candidates (bylaws on a repealed law: not validly in force, out of scope).

## Round 3: cheaper law-grouped pipeline (started 2026-12-05 ~00:00 local)
User asked: implement the cheaper pipeline, run another batch, report back.
- New files: select_lawgroup.py (law-grouped, risk-ordered batches), make_group_texts.py (inputs, law once per batch),
  LAWGROUP_BRIEF.md (Sonnet reviewer brief), make_group_adjudication.py (only medium/high + lapse claims),
  LAWGROUP_ADJ_NOTE.md, eval_lawgroup.py (recall vs earlier confirmed findings + cost), scratch/usage_window.py.
- Batch: 15 groups G01-G15, 75 bylaws (30 calibration = reviewed before, 45 new). lawgroup_bylaws.json / lawgroup_batches.json.
- Reviewers: Sonnet (model "sonnet"), outputs lawgroup_out/G*.json, all 15 done. Adjudicators: Opus, lawgroup_adjudicate/out_G*.json.
- Reviewer cost: 92.2M tokens for 75 bylaws = 1.23M/bylaw (old Opus scale review 3.67M/bylaw; old adjudication 2.28M/bylaw).
- G07: all 4 Judicial Academy bylaws lapsed 1.9.2026 (2026/77/904 čl. 7 deleted arts 21-31). Earlier HIGH finding S13-00
  (2023/81/1285) is therefore on a lapsed bylaw: mark it in report/doc as no longer in force.
- Usage: weekly 27% before batch, 31% at ~01:45 local.
- Next: when all out_G*.json exist -> token_usage.py, eval_lawgroup.py (manual check of unmatched), report back
  (recall by severity, cost per bylaw, new findings on the 45 new bylaws, full-run estimate). Cron a5543955 = usage check.

## Round 3 finished (2026-12-05)
- All 15 adjudications in. Eval: lawgroup_eval.json (manual: lawgroup_eval_manual.json, S08-15/S08-16 spurious matches -> null).
- Lapses: 12 lapse claims, 12 confirmed (9 lapsed, 3 repealed); 11 of 45 new bylaws (24%) not in force; plus G09-03
  rejected because 2019/97/1896 čl. 12 was a spent one-off. Calibration: 2023/81/1285 lapsed (S13-00 high + S13-02 drop).
- Adjudicated findings: 109 -> 64 CONFIRMED (45 high, 19 medium), 41 REJECTED, 4 UNSURE.
- New bylaws (34 in force): 37 confirmed (28 high, 9 medium) on 19 bylaws.
- Recall vs reference (excl. lapsed): high 10 ref / 9 found / 8 confirmed; medium 25 / 17 / 10; low 19 / 10 / 4.
  Misses: 7 of 15 unmatched medium + 1 of 2 high were FOUND but rated medium/pitanje -> filtered out of adjudication
  (65 medium/pitanje rows overall). Missed outright: NIAS online-only pattern x3 (S01-19, S02-13, S02-18), S01-17,
  S03-10, S03-18, S08-02, S08-15; S02-17 is about a past version (out of today's scope).
- Extra confirmed on calibration bylaws (missed by the old 2x Opus pipeline): 9 (6 high: G01-07/08/09, G09-07/08, G10-18).
- Cost: review 92.2M + adjudication 128.0M = 220.2M for 75 bylaws = 2.94M/bylaw (old 5.95M, -51%).
  Adding medium/pitanje to adjudication: est. +0.9M/bylaw -> ~3.9M.
- Usage: weekly 33% (all models), 25% Fable at end.
- Open: S13-00 correction in report/doc; fold round-3 findings into report/doc; decide on adjudicating the 65
  medium/pitanje rows.
- Candidate (not adjudicated, raised by G05p adjudicator): 2019/33/705 čl. 25 portal-only filing vs ZUP čl. 71 st. 3 / čl. 3 st. 1.

## Round 3 extra + round 4 (2026-12-05, ~02:30 local)
- User: "Yes do both, implement the better filter and start on another batch of cheaper, improved pipelines".
- Filter widened (make_group_adjudication.py: every medium+high; `--extra` built J_G<nn>p for round 3's 65 medium/pitanje
  rows, adjudicated by resuming the original adjudicators -> out_G<nn>p.json, all 13 done).
  Round 3 final (eval_lawgroup.py G01-G15): recall high 9/10, medium 13/25 (found 17); low 4/19. New bylaws (34 in force):
  33 high + 13 medium on 23 bylaws. p rows: 14 of 65 confirmed. Cost round 3: review 1.23M + adjudication 2.68M = 3.91M/bylaw
  (old 5.95M); resuming adjudicators was NOT cheaper per row (~1.1M/row).
- LAWGROUP_BRIEF.md: "Lessons from the first round" section added (amendments, authorisation elsewhere, declaratory
  no-appeal, sister rulebooks, law changed after bylaw, EU law, literal severity). G17 reviewer then caught the NIAS pattern.
- select_lawgroup.py `new TARGET PER_GROUP` mode (from 1995, MIN_GROUP=3). Round 4 = G16-G31, 86 new bylaws, all reviewed
  (Sonnet), all J_G16..J_G31 built, adjudicators launched. Done so far: G16 G18 G19 G20 G21 G23 G27 G28 G30.
  Pending: G17 G22 G24 G25 G26 G29 G31. G23 = six 1998 founding decrees, all lapsed (status_check rows "G23-S-...").
  Lesson: exclude one-off founding decrees (Uredba o osnivanju) of old institutions from future selection.
- report_tables.py: not_in_force_now() drops earlier findings on bylaws later confirmed lapsed (S13-00/S13-02 dropped),
  lawgroup_findings() -> final_lawgroup_findings.json + appendix A3 + stats["lawgroup_review"]; report_main.py has the
  law-grouped paragraph + correction line; top_findings includes lawgroup. Backups in scratch/bak_r4/.
- eval_lawgroup.py takes a batch range (G01-G15 -> lawgroup_eval.json; others -> lawgroup_eval_Gxx_Gyy.json).
- Doc (private doc, node b3c3e39c-55fb, rev 14, copy scratch/doc_rev14.txt) NOT yet updated: plan one
  update after round 4: table .806 (scaled row 306/50/144/112 + law-grouped row), paragraph after .1199 (law-grouped +
  correction), .5023 "Sixteen high... all 71" + new rows in table .5109, cost section .11752/.12004, method .9896, limits .10891.
- Usage: weekly 42% all models / 27% Fable at ~02:30.

## Doc refresh (2026-12-05, ~11:30 local)
- Session ended before round-4 adjudicators G22 G24 G25 G26 G31 finished: NO out_G22/24/25/26/31.json. 30 bylaws,
  104 medium/high rows await adjudication (J_G*.json exist). Resume = relaunch fresh adjudicators on those J files.
- Round 4 adjudicated so far (G16-G21, G23, G27-G30; 56 bylaws): 15 lapsed/repealed, 41 in force, 27 high + 17 medium +
  3 low on 23 bylaws (lawgroup_eval_G16_G31.json). Law-grouped totals (rounds 3-4): 104 final (66/35/3), new 91 on 46 bylaws.
- All bylaw findings: 602 (136 high / 280 medium / 186 low) in 214 bylaws. Laws: 87 confirmed, 78 distinct.
- Tokens: 2.78 billion, 15,389 requests, as of 2026-12-05 10:14 UTC (token_usage.json).
- Doc (private doc) now: main tab b3c3e39c-55fb has "Top 20 findings, ranked" and "Test case:
  Zakon o medijaciji" (34 findings from a separate review of that Act) at the top; results/cost/method/limits/appendix
  updated; old 16-item list removed. New tab "All findings" (file 1f44fe27-d2af, node 11843fd7-ae63) holds every confirmed
  finding, built from scratch/allf/*.md by scratch/build_all_findings.py.
- Corpus pipeline found all ten part-A mediation findings again (R281-R288, R271-R274, by provision).

## Round 4 completed (2026-12-08, ~17:45 local)
- User: "proceed without usage limits". Re-ran the 5 adjudicators stopped on 12-05 (G22, G24, G25, G26, G31); no usage cron.
- Results (confirmed / high): G22 10 (6 high, 4 on two orphan bylaws), G24 7 (1) + 1 lapsed, G25 7 (3) + 1 lapsed, G26 7 (6), G31 11 (9).
- Fix: "orphan" status (basis repealed, bylaw never repealed) now counts as in force in report_tables.not_in_force_now()
  and eval_lawgroup (backups in scratch/bak_r5/). Orphans: 2013/108/2414, 2018/68/1404.
- Totals: 644 bylaw findings in 237 bylaws (161 high, 297 medium, 186 low); law-grouped 146 (91/52/3) on 132 bylaws;
  131 new bylaws: 28 lapsed/repealed, 103 in force, 69 with a defect. 78 distinct law defects (unchanged).
- Tokens: 2.91 B, 16,011 requests to 12-08 16:30 UTC; law-grouped 67 agents 711.4 M = 4.4 M per bylaw
  (incl. ~60 M in the five stopped runs).
- Doc rev 56 (main) / 35 (All findings): 42 rows inserted in place; counts, cost table, date chip updated;
  Top-20 #20 swapped (veteran's carer -> cattle destroyed without compensation, G22-02). Export check: 722/722 rows,
  8 diffs = earlier deliberate law-row fixes.

## Round 5 (2026-12-10; user: "review the method of finding faults, make improvements if any, then do another batch
## using a cheaper method. Do not go over 70% usage")
- Usage at start: weekly all-models 42%. Cron f0328e2e checks every 20 min (stop new agents at 65%, stop all at 69%).
- Method review (scratch/method_review.py, rounds 3-4): adjudication 483M vs review 228M tokens; 1.0M per adjudicated row.
  Reviewer precision: high/argument 72%, medium/argument 37%, medium/pitanje 16% (28/173), high/pitanje 14% (3/22).
  Rejection causes (257): authorisation elsewhere 35%, bylaw/provision not in force 15%, stale law text 14%,
  restates law/ZUP 10%, EU basis 4%. Adjudicators raised 28 medium -> high.
- Improvements: (1) make_shaky.py writes law_<slug>_SHAKY.txt per batch (failed/unparsed amendment instructions from
  sweep/corpus/<slug>/log.json + unmerged amending acts), called by make_group_texts.py; (2) LAWGROUP_BRIEF.md: lessons
  from rounds 3-4, SHAKY input, date from the task; (3) pitanje findings no longer adjudicated
  (make_group_adjudication.needs: confidence != pitanje). Backups in scratch/bak_r5/.
- Tried and dropped: Sonnet triage before Opus (TRIAGE_BRIEF.md; blind test on 36 adjudicated rows, 18 confirmed +
  18 rejected: 0 rejects, so no saving). Files: lawgroup_triage/J_CAL*.json, T_CAL*.json, scratch/triage_cal_truth.json.
- Batch: select_lawgroup.py new 60 6 -> G32-G43 (12 batches, 64 bylaws), texts built. Next: Sonnet reviewers
  ("Law-group review Gxx"), then make_group_adjudication.py G32..G43, Opus adjudicators ("Adjudicate law-group Gxx",
  same prompt as round 4 + today's date), then token_usage.py, eval_lawgroup.py G32-G43 (and G01-G15 last),
  report_tables.py, report_main.py, build_all_findings.py (snapshot allf -> allf_prev first), doc rows via
  scratch/ids_lookup.py + gen_ops.py, then report.
- Results (2026-12-10): 12 reviewers (Sonnet), 118 rows adjudicated (Opus): 64 confirmed, 50 rejected, 4 unsure
  (54% confirmed; rounds 3-4: 41%). 64 new bylaws, 3 lapsed/repealed (1996/10/140, 1997/101/1574, 2017/1/7),
  33 with a confirmed defect: 61 findings (48 high, 11 medium, 2 low). Report now 704 bylaw findings (209/307/188).
- Cost (lawgroup_eval_G32_G43.json): review 89.2M, adjudication 130.4M tokens = 3.43M per bylaw (round 4: 4.86M),
  about 3.6M per confirmed defect (round 4: 4.7M). Triage calibration 5.3M extra. Weekly usage 42% -> 46%.
- Follow-ups: 2026/52/652 tacitly replaced 2023/38/657 and carries over its two defects (exclusion on a fraud
  "suspicion", electronic-only filing) -> review it. G41: the toll-service chapter of Zakon o naplati cestarine
  applies only from 2027-03-01 while the old Zakon o cestama rules stopped on 2026-01-01 (gap noted, not a finding).
  Consolidation errors found by reviewers/adjudicators: ZKP čl. 409.a (postponed), čl. 142, čl. 139 st. 5; ZOR
  čl. 221.a-p, 18.a, 88 (NN 151/22); Zakon o službi u OSRH čl. 87, 88 st. 2 (NN 125/19 čl. 58-59 misapplied);
  ZAIF 2020/2022 renumberings in bylaws 2019/26/541 and 2019/28/598.
- Repo: git initialised (main), allowlist .gitignore, AGENTS.md (rules + task board), tools/task.py, PROMPTS.md.

## Round 6 (2026-12-10; user: "start plan-r6 and run the next round")
- Cap: 70% weekly usage again (cron cf715c63, 20 min; stop launching at 65%, stop all at 69%); start 47%.
- Procedure (now via the task board, owner dorian/claude-code): claim plan-r6; select_lawgroup.py new 60 6; add a
  one-bylaw batch for 2026/52/652 (task review-2026-52-652); task.py new <ids> --claim --add selection files;
  make_group_texts.py; Sonnet reviewers (PROMPTS.md) -> task.py beat <id> --add lawgroup_out/<id>.json;
  make_group_adjudication.py; Opus adjudicators -> task.py done <id> --add J/out files --tokens N;
  then integrate-r6 (AGENTS.md section 3), doc update via subagent, STATUS, report.
- Batch: select_lawgroup.py new 60 6 -> G44-G54 (11 batches, 61 bylaws). review-2026-52-652 closed without a batch:
  that bylaw was already in G01 (G01-21, G01-22 confirmed).
- Results: 11 reviewers (Sonnet), 140 rows adjudicated (Opus): 77 confirmed, 59 rejected, 4 unsure (55%).
  Not in force: 2021/100/1802, 2022/119/1843, 2023/115/1642 (lapsed), 2007/5/277 (repealed), 2011/91/1945 (orphan:
  basis deleted by 2018/94/1820). 38 bylaws with a confirmed defect; report +71 rows (35 high, 34 medium, 2 low):
  now 775 bylaw findings (244/341/190).
- Cost (lawgroup_eval_G44_G54.json): review 86.3M, adjudication 167.0M = 4.15M per bylaw (round 5: 3.43M); about
  3.3M per confirmed row. Weekly usage 47% -> about 52%.
- Follow-ups: Zakon o poljoprivredi čl. 8.a st. 9 (NN 152/2024, from 2025-01-01) gives three filing channels; NIAS-only
  rules adopted later were confirmed high (G44-03, G44-12): 2026/52/652 čl. 23 st. 1 (electronic-only) is a likely
  same defect, not yet adjudicated. Not cached (fetch-* candidates): 2024/124/2079, 2026/56/707, 2018/77/1574,
  2011/27/570. Consolidation errors: Stečajni zakon čl. 84 st. 2 ("ko sud"); Ovršni zakon čl. 99 st. 1, 102, 170
  st. 1; Uredba 2018/116/2298 (expired 2025 temporary rates shown as permanent, čl. 3 st. 4 missing); Zakon o
  zračnom prometu čl. 39 st. 5, 143; bylaw 2020/118/2297 (NN 5/2023 not applied); Pomorski zakonik čl. 66 st. 1;
  ZoR (provisions repealed for hydrocarbons by 2018/52/1024 čl. 201(2) still shown); 2017/105/2413 čl. 6, 6a;
  2017/41/933 (repealed čl. 9-12 still shown); 2023/154/2321 (NN 129/2024 not applied).
- Follow-up done (task fix-652-efiling): 2026/52/652 čl. 23 st. 1 (request for payment "isključivo elektronički
  putem AGRONET-a") vs Zakon o poljoprivredi čl. 8.a st. 9 (NN 152/2024): row written by the maintainer
  (J_G01q.json, key G01-25), Opus adjudicator CONFIRMED high (argument; EU rules not checked). Report now 776 bylaw
  findings (245/341/190) in 308 bylaws; private doc updated (All findings rev 76, main tab rev 117).

## Round 7 (2026-12-10; user: "start next 2 batches")
- plan-r7: select_lawgroup.py new 12 6 -> G55 (Zakon o poljoprivredi), G56 (Zakon o audiovizualnim djelatnostima);
  12 bylaws. Usage cron c5ce87b0 (70% cap); weekly usage 52% -> 53%.
- Results: 28 rows adjudicated: 14 confirmed (incl. lapse of 2022/118/1822), 12 rejected, 2 unsure. 9 bylaws with a
  confirmed defect; report +13 rows (10 high, 3 medium): now 789 bylaw findings (255/344/190) in 317 bylaws.
  Strongest: aid bans after any conviction in three HAVC/ministry pravilnici (ZPPO čl. 2, G56-00/17/21); grant
  decisions labelled "akt poslovanja" (G56-15); misdemeanours created by pravilnik (G56-11/14); paper-only filing for
  grain-storage aid (G55-17); soup kitchens still listed as food-donation recipients (G55-02).
- Cost (lawgroup_eval_G55_G56.json): review 16.9M, adjudication 24.0M = 3.40M per bylaw.
- Consolidation error: Zakon o audiovizualnim djelatnostima text omits transitional čl. 7 of 2024/123/2052.
  Not cached: 2025/30/322 (correction to the 2025 wine amendment).

## Round 8 (2026-12-10; user: "more batches. do 5 this time. Usage check for 70%")
- plan-r8: select_lawgroup.py new 27 6 (target 30 gave 6 batches) -> G57 (Zakon o poljoprivredi), G58 (Zakon o
  strancima), G59 (Zakon o sustavu unutarnjih kontrola u javnom sektoru), G60 (Zakon o reguliranim profesijama),
  G61 (Zakon o zaštiti prijavitelja nepravilnosti); 27 bylaws. Usage cron da16353a (70% cap); weekly usage 53% -> 55%.
- Results: 71 rows adjudicated: 50 confirmed (46 findings + 4 lapsed aid pravilnici in G57), 20 rejected, 1 unsure.
  19 bylaws with a confirmed defect; report +44 rows (30 high, 9 medium, 5 low; 2 merged as duplicates): now 833
  bylaw findings (285/353/195) in 336 bylaws. Law-group final 335 (215/108/12).
  Strongest: chamber sets recognition fees by its own odluka although the law reserves them to a ministry pravilnik,
  plus a procedure fee with no legal basis, in five recognition pravilnici (G60-00/01 and repeats); compensation
  measures imposed in the recognition decision without the applicant's choice (G60-17/27/37/47); bar on emotional
  support for whistleblowers after any conviction or pending proceedings (ZPPO čl. 2, G61-17); unfinished reports
  "not considered a report" in three ministries' whistleblowing pravilnici (G61-01/07/13); ministerial prior consent
  to how towns, universities and hospitals set up internal audit (G59-09/10); auditor training: fee, no-proceedings
  certificate, permanent-contract proof (G59-13/14/15); annual irregularity reports abolished by NN 105/2025 still
  required (G59-00); legal-aid costs reclaimed from foreigners against Zakon o strancima čl. 198 st. 10 (G58-06);
  forced removal for "non-cooperation" (G58-16); unpaid debts as entry-refusal ground (G58-17); researcher-hosting
  approval, 5-year ban and name publication (G58-12/13/14); filing only by registered post (G57-08).
- G60 adjudicator rated the deemed-withdrawal rows (čl. 10 st. 7) as lawful under ZUP čl. 46 st. 3 and kept them only
  as low wrong-cross-reference defects (category internal).
- Cost (lawgroup_eval_G57_G61.json): review 33.4M, adjudication 49.2M = 3.06M per bylaw.
- Consolidation errors: Zakon o sustavu unutarnjih kontrola u javnom sektoru misses NN 105/2025 changes to čl. 27
  st. 2 a) and čl. 40 st. 10, has two points "g" in čl. 45 st. 1 and garbled čl. 4 numbering; Zakon o strancima text
  lacks NN 40/2025 and NN 55/2026 for the SHAKY articles; bylaw 2023/135/1844 consolidation omits 2023/141/1924.
  Not available: NN 79/2026 Odluka on health checks and vaccination of foreigners (in the index, not cached); the
  Vlada aid programme decisions behind the G57 pravilnici (not published in NN).

## Round 9 (2026-12-10; user: "start 20", 70% usage cap)
- plan-r9: select_lawgroup.py new 110 6 -> G62-G81 (20 batches, 113 bylaws): poljoprivreda, kriptoimovina, proračun,
  šume, revizija, dobrovoljno zdravstveno osiguranje, Fond za zaštitu okoliša, obvezni mirovinski fondovi, osiguranje,
  Obiteljski zakon, morsko ribarstvo, vode, sigurnost prometa na cestama, turistička pristojba, vatrogastvo,
  državljanstvo, trgovina, policija, tržište plina, socijalna skrb. Reviewers ran in two waves of ten, each
  adjudication started as its review landed. Usage cron eae0f39b; weekly usage 55% -> 62%.
- Results: 221 rows adjudicated: 116 confirmed (115 findings + lapse of 2023/141/1922), 97 rejected, 8 unsure.
  68 bylaws with a confirmed defect; report +114 rows (65 high, 46 medium, 3 low): now 947 bylaw findings
  (350/399/198) in 404 bylaws. Law-group final 449 (280/154/15) over 438 bylaws.
  Strongest: donor data published online without consent in four own-revenue pravilnici (G64-02/08/11/14); ministry
  consent over universities' own-revenue acts (G64-09); vehicle fee based on mileage and CO2 only (G68-15/16); owners
  made income-tax payers by registration (G65-01); notaries ordered to send anticipated directives to social welfare
  against ZJB čl. 37 (G71-14); mediators' reports to courts (G71-20); reserve-police selection "nije upravna stvar"
  (G79-16) and appeal excluded by pravilnik (G76-12); 15-day court deadline set by pravilnik (G76-07); life bans from
  timber auctions after any offence (G78-16); State liability excluded by uredba (G78-13); training-licence pravilnik
  left without basis since ZSS čl. 263 st. 4-5 was deleted (G81-09); EU traders shut out of the LNG terminal
  (G80-00); HANFA board-member ban the law dropped in 2018 (G70-15/16).
- Lapse claims rejected: 2026/4/19 and 2026/60/740 (one-off 2026 fishing suspensions) are in force and still
  unreviewed; both were published after their own application deadline (Ustav čl. 90 question).
- Cost (lawgroup_eval_G62_G81.json): review 138.5M, adjudication 246.1M = 384.6M, 3.40M per bylaw.
- Consolidation errors: ZHD čl. 26 st. 3 annulled by USRH 1993/113/2186 still shown; Zakon o osiguranju čl. 93 st. 5
  stale and čl. 220 st. 4 / 222 st. 6 missing; bylaw 2019/68/1385 misses 2020/15/321 ("1 %" vs "1‰"); Zakon o šumama
  čl. 51 stale (2024/36/576) and čl. 43 st. 2 "Služba"/"Ministarstvo"; bylaw 2019/20/418 omits čl. 7 (2024/119/1970);
  bylaw 2020/2/20 misses 2026/46/560; bylaw 2015/123/2346 omits 2022/87/1351 changes; bylaw 2021/19/432 rename partly
  applied; ZoP čl. 105 st. 1 and čl. 102 st. 22 stale (2022/152/2374); tuna pravilnik 2022/63/916 prints "ICCAT
  Preporuka 22-08" for "Narodne novine" and still shows čl. 11 st. 3 deleted by 2025/66/853; 2020/9/171 garbled;
  Zakon o sigurnosti prometa čl. 216 st. 1 t. 4 missing, čl. 222 st. 3 wrong, čl. 262 (NN 108/17) not applied
  ("redovni"/"redoviti"); Zakon o policiji ignores 2023/155/2359 čl. 52 (čl. 43, 78-83 ended 1.3.2024); bylaw
  2018/79/1604 misses 2024/117/1932 čl. 1; ZSS consolidation treats čl. 263 as unaffected by 2025/61/800 čl. 41;
  bylaw 2022/110/1624 mis-applies 2026/123/1476. In the laws themselves: Zakon o vodama čl. 211 st. 1 t. 3 cites a
  non-existent čl. 210 st. 8; MiCA implementing law čl. 33 st. 1 cites čl. 32 (probably čl. 30).
- Not cached: 2020/26/630, 2021/58/1131, 2022/111/1638 (amendments of 2018/50/1006), 2022/154/2432, 2025/123/1773
  (of 2018/50/1007; G80-06 left unsure), 2018/42/821, 2021/30/664, 2019/26/547, 2025/89/1246, 2017/20/490, NN 29/2026
  Vlada zaključak, fee rješenja 2009/55/1272, 2024/107/1833, 2009/33/745, 2022/139/2111.
- Side findings noticed by adjudicators, not reviewed: 2024/63/1110 čl. 2 st. 2 (own vs earmarked revenue, Zakon o
  vatrogastvu čl. 10 st. 5-6); 2025/95/1300 čl. 9 st. 1 (3-day deadline shorter than the law's own).

## NN 140-142/2026 and re-check (2026-12-11)
- fetch-nn-2026-140: index and texts of NN 140-142/2026 (43 acts; 143 not yet out). fetch-nn-gaps-1211: 8 acts the
  re-checks needed (corrections 2026/56/707, 2019/26/547, 2014/60/1132; 2017/20/490; matura fee decisions
  2018/110/2127, 2019/107/2144; USRH 2024/3/82, 2025/93/1274). None changes a finding.
- Impact of NN 140-142 (22 findings whose bylaw or law the new acts touch; Opus check, quotes verified):
  S26-10 holds until 31.12.2026 (new Zakon o ugostiteljskoj djelatnosti 2026/142/1782 čl. 20 st. 4 gives the Ministry
  that power from 1.1.2027; pending cases stay under the old law, čl. 75). S26-09 still holds; from 1.1.2027 cite
  the new law (old bylaw kept in force by čl. 89 st. 2 t. 4 until new pravilnici). S10-05 holds; its "čl. 87 st. 6"
  has been st. 7 since 2020/138/2625. The other 19 (S31-04/05, G73-02/08/23, G29-00/01/09/12, G65-01, S10-00/01/02,
  S17-08/10, G18-03/06, S00-06/08) are unaffected. Alignment orders: Pravilnik o porezu na dohodak within 90 days
  of 1.1.2027 (2026/142/1785 čl. 20); Pravilnik o porezu na dobit within 90 days of 17.12.2026 (2026/142/1786 čl. 9).
- Re-check of 35 selected findings against NN up to 142/2026 (five Opus checkers; all quotes re-verified): all
  bylaws in force. Narrower than adjudicated: S23-16 (equipment damage from intent or gross negligence is
  compensated, čl. 43 st. 2), G46-09 (cut-off about six years after the injury, not three), G61-01/07/13 (ZZPN
  čl. 21 st. 4: conflicting internal acts have no effect, so protection survives; internal handling stops), R184
  (ZPPI čl. 10 st. 1 t. 8 and čl. 16 st. 3 cover naming recipients; only refused applicants remain), G43-12 (since
  NN 40/2026 not conscripts or civilian staff), G76-16 (only firefighters still under ZV čl. 76). Wording or
  citation fixes: G19-13 ("if the confiscation does not stand", "before the decision is final"), G43-06 (ZSOS
  čl. 182 st. 5), S01-01/S01-02 sanction points renumbered (ZEK t. 115, ZZP t. 83), G58-17 law quote now čl. 50 st. 1.
  G31-03: caps apply from 1.1.2027. G06-08 mainly formal; G70-00 scope narrower than "high" suggests; G22-02 unsure
  (EU cattle-identification rules not cached). Same donor-publication clause as G64-02/08/11/14 in six unreviewed
  rulebooks: 2022/87/1353, 2022/132/1983, 2023/12/236, 2023/38/660, 2024/48/829, 2026/31/373.

## Round 10 (2026-12-11; matija/claude-code, maintainer: "keep going and taking new batches", user: 10 batches)
- plan-r10: select_lawgroup.py new 49 6 -> G82-G91 (10 batches, 49 bylaws): poljoprivreda, pomorsko dobro i morske
  luke, pravo na pristup informacijama, strateške robne zalihe, podaci u zdravstvu, izvršavanje kazne zatvora,
  faktoring, ustanove, zaštita prirode, međunarodna i privremena zaštita. At most three agents at a time (reviewer
  Sonnet, adjudicator Opus, both effort medium); each adjudication started as its review landed. The batch texts were
  built from the corpus with the fix-consolidation changes (not yet in corpora.zip).
- Results: 105 rows adjudicated: 59 confirmed (56 findings + lapses of 2022/52/673, 1997/51/757, 2003/167/2413),
  39 rejected, 7 unsure (EU texts not cached; Državni inspektorat consent not visible). Report +56 rows: law-group
  final 505 (307/182/16) over 487 bylaws; 267 of 413 new bylaws in force have a confirmed defect (183 a high one).
  Strongest: prison security pravilnik (G87: force for "samovoljno udaljavanje", firearms at the "vanjska ograda"
  instead of the "vanjski zid", tattoo as teška povreda, holding any person whose identity is in doubt); home entry
  by the e-monitoring service (G87-16); national-park pravilnici letting the park do habitat work on private land
  with no decision or remedy, and closing visits by the director instead of a published ministerial order (G90);
  Velebit ban on filming whose subject "ne pridonose očuvanju" (G90-14); asylum reception and legal-aid pravilnici
  not aligned with NN 59/2026 after the 180-day deadline (G91-00/01/03/07/08/10); "nije upravni postupak" with no
  appeal and removal of belongings "bez provedenog upravnog postupka" in maritime-domain pravilnici (G83-00/08);
  25 % exposure cap with no basis in Zakon o faktoringu (G88-17); workers' representative on the Upravno vijeće
  appointed by the founder (G89-10).
- Cost: the tokens recorded with task.py done (3.8M in all) are the subagents' own totals as Claude Code reports
  them, not the request-level counts of token_usage.py, so they are not comparable with earlier rounds. Weekly usage
  on this account went 37% -> 42%. token_usage.py was not run (it reads the maintainer's transcripts);
  build_all_findings.py and the private doc update are left to the maintainer.
- Consolidation errors: bylaw 2023/97/1443 misses its amendment 2025/80/1059 (čl. 16, čl. 17 st. 2 and 6).
- Not cached: the Government programme decisions behind 2024/25/386 and 2024/8/149; HANFA "Uputa" under
  2016/41/1086 čl. 9 (G88-16 unsure); EU texts (Reg. 2024/1348, 2024/1143, 2016/1191, GDPR, TFEU) only as metadata.

## Round 11 (2026-12-11; matija/claude-code, user: 10 batches, then rounds 12 and 13 without a stop)
- plan-r11: select_lawgroup.py new 49 6 -> G92-G101 (10 batches, 50 bylaws): predškolski odgoj, poljoprivreda
  (state aid), državno odvjetništvo (EPPO candidates, ID cards), sprječavanje pranja novca, upravljanje državnom
  imovinom, sigurnosno-obavještajni sustav, energija, mirovinska osiguravajuća društva, održiva uporaba pesticida,
  sudski registar. Same setup as round 10: at most three agents (reviewer Sonnet, adjudicator Opus, effort medium).
- Results: 76 rows adjudicated: 38 confirmed (31 findings + 7 lapse claims: 4 spent agricultural aid pravilnici
  in G93, 2013/48/940, 2007/109/3200, and 2012/22/592 repealed by NN 123/23), 30 rejected, 8 unsure (EU texts not
  cached; the Vlada Program behind 2023/141/1923 is not in NN; Savjet consent/proposal not visible in G97;
  Hanfa guidelines in G99). Report +31 rows: law-group final 536 (319/198/19) over 537 bylaws; 287 of 456 new
  bylaws in force have a confirmed defect (193 a high one).
  Strongest: fees with no legal basis for the preschool stručni ispit (G92-00) and the energy installer exams
  (G98-01), and register look-up fees left to a Fina price list (G95-02); striking off the trust/precious-metals
  register for a late change report (G95-05); state-property decree letting the Ministry refuse or end the 5-year
  lease the law guarantees civil-society tenants (G96-23/26) and charging the protustranka whose objection succeeded
  (G96-02); lost-card costs charged to OTC officials regardless of fault (G97-09); Hanfa prior approval of pension
  fund advertising (G99-14); "upravni spor nije dopušten" in the 1996 court-register naputak (G101-01).
  G94 (EPPO candidate pravilnici): all 5 rejected; the reviewer had read the 2008 text of ZSD čl. 9 (replaced 2012).
- Cost: 3.58M subagent tokens recorded with task.py done (same basis as round 10). Weekly usage on this account
  went 43% -> 47% while other sessions also ran.
- Consolidation errors: Zakon o predškolskom odgoju consolidation stops at 2014 (rebuilt from 2007/107, 2013/94,
  2019/98, 2022/57, 2023/101, 2026/22 in G92).
- Tooling: eval_lawgroup.py sorts batch ids numerically (G100 sorted before G92 and named the file
  lawgroup_eval_G100_G99.json); report_tables.py counts only batches whose review has landed, so batches planned
  for the next round no longer inflate the bylaw count.

## Round 12 (2026-12-11; matija/claude-code, chained after round 11)
- plan-r12: select_lawgroup.py new 49 6 -> G102-G111 (10 batches, 51 bylaws): zaštita životinja, javno-privatno
  partnerstvo, carinska služba, Vlada (uredbe o uredima, e-Pristojbe), tržište toplinske energije, poljoprivreda
  (classification, school scheme, direct support), radno vrijeme mobilnih radnika (tahografi), protuminsko
  djelovanje, odgoj i obrazovanje u osnovnoj i srednjoj školi, državne matice. Same setup as rounds 10-11. The
  5-hour usage limit stopped the G109/G111 adjudications mid-run at 18:10; they were resumed after the reset.
- Results: 91 rows adjudicated: 46 confirmed (43 findings + 3 lapse claims: 2020/145/2807, 2022/79/1150 spent;
  2000/3/20 repealed by 2017/105/2412, title only, text not cached), 35 rejected, 10 unsure (EU texts not cached;
  ZSDU čl. 38 st. 3 consent not visible; school-scheme penalties that may restate EU rules). Report +43 rows:
  law-group final 579 (339/215/25) over 588 bylaws; 314 of 504 new bylaws in force have a confirmed defect
  (208 a high one).
  Strongest: Naredba ordering sterilisation of owned dogs in 12 Međimurje settlements (G102-01, Ustavni sud
  U-I-702/2018 confirms only an inspector may order it for owned animals); bans for people with convictions or
  pending proceedings in animal shelters and boarding facilities without a law (G102-09/14); pet sales only
  "izravno iz uzgoja" (G102-17); customs officers' firearms against any "izravni napad" (G104-06) and physical
  force on grounds the law gives only for orders (G104-00); heat suppliers made the licensing authority for meter
  installers, and an appeal to HERA the law does not give (G106-05/04); school-scheme supplier exclusions with no
  basis (G107-07); tachograph workshops forced to have a test track though the law allows rollers (G108-03);
  deminer card costs and trainee insurance shifted onto individuals (G109-00/03); promoted teachers obliged to work
  for the Ministry without consent (G110-11); paper matica vjenčanih still required after NN 98/19 (G111-01).
- Cost: 3.99M subagent tokens recorded with task.py done. Weekly usage on this account 47% at the end of round 11
  and 47% after the 18:30 reset of the 5-hour window (the 5-hour limit, not the weekly one, was the constraint).
- Notes: NN 78/2024 holds no ZZŽ amendment (only U-I-702/2018), so the ZZŽ consolidation is complete; Agencija za
  JPP / AIK ceased 1 Jan 2019 (2018/115/2242) and the JPP Uredba and register Pravilnik were never aligned (G103);
  2009/96/2395 (produženi stručni postupak) kept as an orphan with its authorisation removed by NN 152/14 (G110-00).
- Not cached: text of 2017/105/2412; Rješenja NN 68/2016 and 155/2022 on deminer card costs; Državni pedagoški
  standard NN 63/08; EU texts (Reg. 165/2014, 2201/2003, 2019/1111, Dir. 2023/1791, 2010/63) only as metadata.

## Round 13 (2026-12-11; matija/claude-code, chained after round 12)
- plan-r13: select_lawgroup.py new 49 6 -> G112-G121 (10 batches, 49 bylaws): veterinarstvo, hrvatski branitelji,
  zapaljive tekućine i plinovi, izvršavanje sankcija maloljetnicima, dadilje, eksplozivne tvari i oružje, komasacija
  poljoprivrednog zemljišta, stambeno zbrinjavanje na potpomognutim područjima, morsko ribarstvo, visoko obrazovanje.
  Same setup as rounds 10-12 (reviewer Sonnet, adjudicator Opus, effort medium, at most 3 agents at once).
- Results: 97 rows adjudicated: 66 confirmed (65 findings + 1 lapse claim: 2013/113/2464 repealed by 2021/52/1050),
  28 rejected, 3 unsure (GDPR not checked for G113-22 and G120-14; G118-13 depends on whether 2015-law
  consolidation proceedings were still running in 2023). Report +63 rows: law-group final 642 (368/244/30) over 637
  bylaws; 348 of 552 new bylaws in force have a confirmed defect (227 a high one).
  Strongest: veterinary Pravilnik whose only basis (ZoV čl. 11) lapsed with the Zakon o zdravlju životinja (G112-01);
  branitelji rulebooks narrowing statutory rights to aid, stipends and grants and adding repayment grounds beyond
  čl. 189 (G113-00/03/05); a 1999 Pravilnik still defining 16 misdemeanours itself (G114-04); juvenile-sanction
  rules on letters and costs beyond the ZIKZ (G115-01/04); dadilje premises and household rules the Zakon settles
  (G116-00/01/02); Ministry may order surrender or destruction of a failed weapon (G117-00) and range approvals
  lapse without a decision (G117-03); komasacija commission bars and a duty for owners to attend (G118-02/04);
  officials may enter a tenant's home without consent, Ustav čl. 34 (G119-05) and a void-sale sanction beyond the
  price authorisation (G119-15); permanent ban on transferring state fishing licences against ZMR čl. 17 (G120-05);
  student-card fee and diploma-correction fee against "bez naknade" (G121-00/17).
- Cost: 3.80M subagent tokens recorded with task.py done (G112-G121). Weekly usage 47% at the start of the round's
  agents after the 18:30 reset and 54% at integration (21:35); 5-hour window 31%.
- Notes: Zakon o komasaciji amended by NN 78/2025 (čl. 25 st. 2: bylaws to be aligned within six months; not
  done for 2022/146/2209 and 2023/120/1670). ZVOZD amended by NN 2026/110/1308 (čl. 73 and čl. 40 st. 15 not
  merged in our consolidation). Bylaw consolidations 2023/143/1959 and 2024/3/71 only partly apply their 2026
  amendments (2026/88/1111, 2026/88/1110). Zakon o slatkovodnom ribarstvu 2001 repealed by NN 63/19, so 2019/46/908
  cites a stale basis. G117 done message gave 4/4; the script count is 5 confirmed, 3 rejected (noted on the task).
- Not checked: EU texts (GDPR, fisheries regulations, Smjernice SL C 107/2023), Zakon o proračunu exceptions.

## Round 14 (2026-12-11; matija/claude-code, chained after round 13)
- plan-r14: select_lawgroup.py new 49 6 -> G122-G130 (9 batches, 52 bylaws): lijekovi, poljoprivredno zemljište,
  mjeriteljstvo, poljoprivreda (State aid, farmer register), sustav državne uprave (energy efficiency, fuel GHG,
  official cards, earmarked pay), Kazneni zakon (security measures), sigurnost prometa na cestama, biljno zdravstvo,
  zaštita okoliša. Same setup as rounds 10-13. Planned before integrate-r13; round 13 integrated first.
- Results: 85 rows adjudicated: 43 confirmed (38 findings + 5 lapse claims: 2021/9/176, 2022/73/1083,
  2022/139/2093, 2023/53/930 spent; 2014/156/2949 repealed by 2019/84/1730), 36 rejected, 6 unsure (Reg. 536/2014
  application to old clinical-trial rules, HZZO contract template, Reg. 2016/2031, MF prior consent not visible,
  unpublished MUP rješenje of 1993 on HAK). Report +38 rows: law-group final 680 (383/266/31) over 689 bylaws;
  374 of 599 new bylaws in force have a confirmed defect (239 a high one).
  Strongest: HZZO may delete a medicine from the reimbursement list as a penalty, the law allows deletion only at
  the holder's request (G122-12); active-substance traders struck off the register with no statutory basis
  (G122-00); upkeep declaration demanded in State land sales though the law limits it to leases (G123-17) and
  pasture lessees made to meet lease conditions and file reports the law does not apply to them (G123-22/23); exam
  fee for metrology verifiers with no basis in čl. 47 (G124-12); orphan fuel-GHG pravilnik after the 2019 climate
  law was repealed (G126-17) and a "whole unmet saving" payment to the Fond (G126-10); telecom operators made to
  cancel the offender's subscription and charge remaining fees (G127-00/01) and a permanent bar for anyone merely
  prosecuted (G127-10); 8-day appeal in the HAK exam rules against ZUP's 15 (G128-01) and a HAK-set exam fee
  (G128-00); Naredba ordering clearance of abandoned private vineyards without a decision (G129-12); eco-label
  award declared "nije upravni akt" by a pravilnik (G130-10).
- Cost: 3.55M subagent tokens recorded with task.py done (G122-G130). Weekly usage 54% at the start of the round
  and 58% at integration (22:20); 5-hour window 58%.
- Notes: the 2013 ZEU was repealed by 2025/155/2318, which keeps 2021/98/1772 in force pending a replacement whose
  six-month deadline has passed; Zakon o slatkovodnom ribarstvu already noted in round 13. Bylaw consolidations
  missing or garbled: 2019/62/1219, 2013/83/1798, 2013/83/1802, 2013/80/1693 (none), 2022/104/1541 and
  2017/132/3037 čl. 9 (garbled). Law consolidation gaps: ZOPZ čl. 7 st. 6 ("i zakupu za ribnjake"), KZ čl. 383 and
  čl. 74 st. 5-6, ZSPC definitions 107-113 from NN 145/24.
- Report build: G131's review landed during integration; report_tables counts landed reviews, so the report was
  built with G131.json set aside and it enters with round 15.
- Not checked: EU texts (Dir. 2001/83, 89/105, 2010/75, 2014/32, 2014/31; Reg. 536/2014, 2016/2031, 66/2010,
  1221/2009, 2022/2472), ZEK 2008, Prekršajni zakon general items, Vlada programme decisions for State aid.

## Round 17 (2026-12-12; dorian/claude-code, user: "do another 10 batches, measure usage change")
- Law corpus rebuilt locally with the fix-consolidation changes before planning (sweep/check_consolidation.py: 0
  failing). plan-r17: select_lawgroup.py new 49 6 -> G150-G159 (10 batches, 54 bylaws): plovidba i luke unutarnjih
  voda, zaštita prirode (park pravilnici), lovstvo, ustanove (veleučilišta, Park prirode Učka), tržište rada,
  zdravstvena zaštita, HNB 1999 pravilnici, Upisnik osiguranja tražbina, igre na sreću, zaštita na radu. All 10
  reviewers (Sonnet) at once, each adjudicator (Opus) as its review landed. G146-G149 of round 16 left open.
- Results: 124 rows adjudicated: 72 confirmed (43 high, 25 medium, 3 low, 1 lapse only), 50 rejected, 2 unsure
  (G158-16 MUP consent to casino camera rules not visible; G159-14 unpublished Ministry "upute" for the poslovnik).
  Not in force: all three G156 HNB pravilnici of 1999 (2 orphans of the repealed ZoB 1998 and ZoHNB 1995, 1 replaced
  by later HNB decisions) and 2006/108/2410 (Veleučilište Slavonski Brod merged into the Sveučilište, NN 110/15).
  Strongest: Uredba that reverses ZPLUV čl. 197 st. 1 ("tereta koji nije namijenjen daljnjoj prodaji", G150-10) and
  port dues charged to agents and to people without a vessel (G150-02/03); park pravilnici making owners do habitat
  works on their own land, done by the park "bez naknade" otherwise (G151-09/13/17/20), director's unpublished bans
  on visits instead of a ministerial naredba (G151-08/12/16/19), a lifetime bar after two failed čuvar exams
  (G151-00) and a fee for using the name "Park prirode Velebit" (G151-27); HLS setting the hunting-card price
  (G152-11) and a citizenship condition for lovnik training (G152-01); seasonal farm work exempted from Zakon o radu
  records and payslips (G154-10) and work-permit thresholds not aligned after the NN 55/2026 deadline (G154-00);
  specialisation ended for "nema sklonosti" and a lifetime bar after four failed exams (G155-13/14); FINA's cost
  decision made an ovršna isprava (G157-14) and a 190 kn prigovor fee (G157-13); a 3-day limit on certificates of
  winnings (G158-13) and self-exclusion only for holders of an OIB (G158-04); exam fee left to an unpublished
  odluka (G159-03) and an asbestos-removal approval regime (G159-21); Učka decree asking the Ministry's consent
  where ZZP čl. 134 requires the Vlada's, a scheme also in ten other park decrees of NN 77/2025 and in 2026/26/293
  (G153-16).
- Report: law-group final 799 (447/317/35) over 794 bylaws in 149 batches; 441 of 702 new bylaws in force have a
  confirmed defect (278 a high one). This build also brings in round 15 (G131-G139, matija/claude-code), adjudicated
  but not integrated before. G140.json and G141.json (round 16, reviews landed, not adjudicated) were set aside
  during the build and put back.
- Cost: 4.95M subagent tokens recorded with task.py done (same basis as rounds 10-14). Weekly usage on this account
  74% (01:32, start) -> 77% (02:10, last adjudication), 1% steps: 3 points, 2-4 with rounding, for 54 bylaws.
- Coverage: 1,029 of the 2,780 bylaws in the review frame are reviewed or in planned batches (37.0%); 1,420 more
  can be picked by select_lawgroup.py new (148 groups), 331 are pre-1995 or in groups under three.
- Not cached: correction 2026/79/939 (G155-13/14/16 rely on 2026/71/858 čl. 10, 11, 32), the NN 155/23 amendment of
  ZSDU, the HNB decisions 2003/95/1213, 2005/59/1140, 2009/1/29, Pravilnik o poslovima s posebnim uvjetima rada
  NN 5/84. The G153 reviewer missed the ZVOZD amendment 2026/110/1308 (adjudicator checked it; čl. 26 st. 2 unchanged).
- Not checked: EU texts (Dir. 2005/36, 2009/148, noise directive, GDPR, TFEU free movement for G152-01 and G158-21).

## Rounds 16 and 18-23 (2026-12-14/15; integrate-r23 by dorian/claude-code)
- Batches: G140-G149 (planned in round 16 by matija/claude-code) and G160-G198, planned (plan-r18 to r21) and run by
  vvaluemedia-sudo/claude-code; G199-G228 (the rest of plan-r21, plan-r22, plan-r23) by dorian/claude-code. Same
  pipeline as rounds 10-17 (reviewer Sonnet, adjudicator Opus). Stopped after G228 at the 95% weekly usage cap.
- Results, adjudicated rows (confirmed / rejected / unsure):
  - G140-G149: 99 rows, 49/40/10 (21 high, 21 medium, 1 low, 6 lapse or repeal claims).
  - G160-G198: 435 rows, 230/182/23 (81 high, 133 medium, 7 low, 9 lapse, repeal or orphan claims; 1 lapse claim
    rejected).
  - G199-G228: 270 rows, 134/128/8 (63 high, 62 medium, 4 low, 5 lapse or repeal claims).
- Report: law-group final 1182 (609 high / 527 medium / 46 low) over 1196 bylaws in 228 batches, up from 799 over
  794; 665 of 1085 new bylaws in force have a confirmed defect (405 a high one); 81 new bylaws not in force.
- Strongest, G140-G198: GMO field-trial applications closed to individuals (G147-14); a year for a hotel quality
  mark against ZUP's 60 days (G165-19); HANFA position-report duties kept after their legal basis was deleted
  (G166-15); antiques dealers made to certify clean title and report every sale (G167-10/11); border-police data
  kept up to 15 years where the law allows 10 (G180-00); the notaries' chamber ordering courts to report to its
  archive (G182-14); a 20,000 kn cap on car-adaptation refunds the law promises at invoiced cost (G187-09); students'
  free-textbook right with no rules to claim it (G187-39); an exam fee left to an unpublished decision (G189-00).
- Strongest, G199-G228: right of appeal removed for vehicle conformity refusals (G207-08) and inspection-station
  staff taking number plates (G207-25); effective interest rate left out of business leasing contracts (G208-16);
  a criminal-record bar for water-utility jobs set by uredba (G217-04); park wardens telling a person who refuses a search to
  wait for the police, and owners told to clear their land (G216-07/12); home-stay hosts the law exempts pulled into food
  registration (G224-00) and a Croatian-seat condition for feed importers set by naputak (G224-23); police told to
  arrest anyone merely suspected of breaching a protective measure (G226-14) and a bar without time limit on treatment
  providers with any pending case or conviction (G226-04); pupils' absence for a protest "ne može se opravdati" (G227-13); a
  diplomat's spouse loses a whole year of pension insurance after more than 60 days of unjustified absence (G228-02).
- Spot check of G140-G198: 11 rows re-adjudicated blind (Opus) agree on 8. G187-27 (confirmed medium) and G195-06
  (confirmed low) were rejected blind; G167-23 (rejected: a naputak removing an inspector's card and badge outside
  ZDS čl. 126-127) was confirmed high blind; G177-14 rated high instead of medium. The outputs were not changed.
  Quotes of all 279 confirmed rows checked again by script: 558 of 558 verbatim.
- Cost: 36.6M subagent tokens recorded with task.py done (22.3M for G140-G149 and G160-G198, 14.3M for
  G199-G228), plus 0.33M for the spot check. Weekly usage on the maintainer's account 84% (12:32Z) -> 93% (14:45Z)
  for G199-G228 (155 bylaws) and the spot check.
- Notes: G200 adjudicator's side note, not adjudicated or checked: Zakon o zaštiti pučanstva od zaraznih bolesti
  čl. 62 was deleted in 2017, but the funeral rulebook čl. 11 and 19 still approve exhumations. 2026/22/257 cites "članka 86. stavka 3.", which is st. 1 since 2018 (G227).
  hier/review/scratch/check_adj_quotes.py only reads the acts a row names: G207-19's quote is in the amending act
  2019/2/42 (checked by hand).
- Consolidation gaps: the school law čl. 152 (the 2023 instruction quotes "ovog Zakona," where the text reads
  "ovoga Zakona,"); 2015/64/1232 misses part of 2025/50/648; no consolidated text for 2003/22/322 or 2009/15/316
  (rebuilt from the NN acts by the reviewers).
- Not checked: EU texts (Dir. 2000/78 for G228-01, Reg. 2017/625 for G224, GDPR for G216-09); whether ministerial
  consents under ZSDU čl. 38 were given (G224-11/24/30 unsure); unpublished ministerial decisions on hardship
  supplements (G228-04).

## Rounds 24-26 (2026-12-15; dorian/claude-code, user: "continue work in smaller batches until 98% usage")
- plan-r24/25/26: select_lawgroup.py new 24 6 each -> G229-G242 (14 batches, 76 bylaws): osiguranje, računovodstvo,
  Porezna uprava, medicinska biokemija, ustanove (Vlada uredbe), poljoprivreda, leasing, tržište kapitala, obvezni
  mirovinski fondovi, humanitarna pomoć, sigurnost prometa na cestama, policija, geodetska djelatnost, zračni promet.
  Same pipeline (reviewer Sonnet, adjudicator Opus); rounds kept small to stop near the cap.
- Results: 122 rows adjudicated: 74 confirmed (42 high, 28 medium, 1 low, 3 repeal claims: 2017/78/1924,
  2010/107/2872, 2011/6/104), 41 rejected, 7 unsure (4 on whether Visoka pomorska škola still exists under its 1998
  uredbe, G233-06 to 09; EU texts for G232-14, G236-08, G242-03).
- Report: law-group final 1251 (649 high / 555 medium / 47 low) over 1272 bylaws in 242 batches; 708 of 1158 new
  bylaws in force have a confirmed defect (432 a high one).
- Strongest: seized goods given away or destroyed before a final decision (G231-02) and tax inspectors' cards
  withdrawn for any pending case (G231-04); Fina publishing only abridged statements of small companies, the full
  set for a fee (G230-00); Hanfa demanding prior filing of all life-insurance conditions (G229-00) and quarterly
  recovery reports the law does not require (G229-10); a hard 20% exposure cap and misdemeanours created by a
  leasing pravilnik (G235-11/12); pension-fund compensation skipped below 10% of a limit breach (G237-00); the
  biochemists' chamber given consent powers over bedside testing (G232-10); the Olympic centre's board without a
  worker member (G233-00); paper-only appeals in two copies (G234-11); exempt persons still filing yearly after
  the legal basis was deleted (G236-04); a refusing operator deemed obliged to fly a foreign operator's flights
  (G242-06); HAK-set exam fees (G239-04/00) and a bar for pending misdemeanour cases (G239-03).
- Cost: 6.6M subagent tokens recorded with task.py done (G229-G242). Weekly usage 93% (14:59Z) -> 97% (17:00Z),
  including the doc refresh.
- Notes: the ZPU consolidation still shows čl. 19 st. 6, repealed by 2023/155/2359 (G231); consolidated
  2016/57/1475 misses 2017/72/1758 and 2018/86/1702 misses 2022/150/2317 (G235); 2024/105/1813 misses 2026/123/1480
  (G237). 2026/142/1793 amends 2014/101/1979 from 17 December 2026 (G237-01 then ends, G237-00 continues at 5%).
  G237 side note, not adjudicated: 2024/152/2527 Prilog 2 on the non-indexed option predates ZMOD čl. 116 st. 3-4.
- Not cached: 2024/22/353, 2018/83/1664, HAK fee decisions 2009/33/743 and 2022/126/1926. Not checked: EU texts
  (IVDR 2017/746, Dir. 2009/12, Del. Reg. 2017/565 and 153/2013, EMIR, GDPR, Reg. 2026/343-344, 617/2008).

## Rounds 27-29, part (2026-12-15; dorian/claude-code, user: "resume without stopping, use small batches")
- plan-r27/28/29: G243-G257 (15 batches). Integrated here: G243-G255 (13 batches, 68 bylaws): morsko ribarstvo,
  lijekovi, zdravlje životinja, Pomorski zakonik, obnova Vukovara, sudovi, poljoprivreda, računovodstvo neprofitnih
  organizacija, stranci, obvezno zdravstveno osiguranje, faktoring, izvršavanje kazne zatvora, hrana. G256-G262 are
  still in review or adjudication.
- Results: 111 rows adjudicated: 51 confirmed (27 high, 21 medium, 3 lapse claims: 2001/73/1260 and 2009/53/1231
  lapsed, 2022/36/436 lapsed on 2026-07-01 by the sunset in 2024/152/2517 čl. 38 st. 2), 57 rejected, 3 unsure.
  G255 (Zakon o hrani) had 0 of 5 confirmed.
- Report: law-group final 1299 (676 high / 576 medium / 47 low); 739 of 1246 new bylaws in force have a confirmed
  defect (453 a high one).
- Strongest: licence gifts limited to close family (G243-00); a ban on staff of larger pig and poultry farms keeping
  such animals at home or hunting wild boar (G245-00) and compensation limited to culls by individual rješenje (G245-09); an inspector's ban on a
  named qualified person (G244-00); a shipping-agent business ban where the law has only a fine (G246-09) and the
  navigation-safety fee charged to the owner on a date the Ministry picks (G246-02); the Vukovar contribution refund
  tied to employees' residence (G247-01); court guards seizing property (G248-01); a detained relative paying the
  others' removal costs (G251-06); liability for misuse of an unreported lost EHIC (G252-06); fees left to website
  notices (G249-13) and traders struck off by the bylaw itself (G249-17); prison officers paying for lost cards
  without fault (G254-06); a public liquidation notice with no basis (G253-02).
- Cost: 5.8M subagent tokens (G243-G255). Weekly usage 97% -> reset at 21:00Z -> low single digits.
- Notes: our consolidations miss 2022 changes to 2015/52/1021 čl. 3 st. 2 (G253), 2023/137/1863 čl. 10 st. 2-5 in
  2021/145/2502 (G251), and the 2008 amendments of the Vukovar law čl. 30.a (G247). 2025/107/1534 cites the Zakon o
  zdravlju životinja as "152/22 i 152/24" (G245). Side notes, not adjudicated: 2026/50/634 čl. 31 (HZZO central
  office as first instance) against ZOZO čl. 125 (G252); 2022/75/1103 applied to state attorney's offices although
  ZDO čl. 129 gives no security powers (G248).
- Not cached: Vlada Odluka NN 24/02, 2022/154/2444, 2018/103/2030, 2022/6/64, eel Odluke NN 124/23 and 139/25,
  Uredba 2024/22/354. Not checked: EU texts (Reg. 2016/429, 2021/2116, 1379/2013, 2023/2429, Dir. 2001/83,
  Schengen Borders Code, Reg. 1169/2011).

## Rounds 29-30, rest (2026-12-15/16; dorian/claude-code, same instruction)
- Integrated here: G256-G262 (7 batches, 38 bylaws): socijalna skrb, sigurnost prometa na cestama (HAK, Oružane
  snage), strateško planiranje, zaštita zraka, ustanove (Vlada uredbe: parks, museums), prijevoz u cestovnom
  prometu, alternativni investicijski fondovi. Round 31 (G263-G268) is in review or adjudication.
- Results: 48 rows adjudicated: 27 confirmed (8 high, 15 medium, 4 low), 17 rejected, 4 unsure (G257-13 unpublished
  HAK Naputak; G259-06 consent of the European-affairs minister not visible in NN; G260-04/06 museum headcount).
- Report: law-group final 1325 (683 high / 591 medium / 51 low); 761 of 1269 new bylaws in force have a confirmed
  defect (460 a high one).
- Strongest: dormitory-cost decisions declared "neupravni akt" (G256-00) and partial debt write-off capped at 50%
  (G256-18); municipal executives ordering any "dopunske mjere" after an emission breach (G259-11); the minister
  fixing bus-station entry prices (G261-10) and a fee for registering own-account transport (G261-00/01); a Croatian-
  language duty for third-country fund branches (G262-12) and compulsory suspension of redemptions since NN 60/26
  (G262-04); Ministry-only consent for park property deals of EUR 0.5-1M where the law requires the Vlada (G260-00/02).
- Cost: 3.3M subagent tokens (G256-G262).
- Notes: 2023/71/1177 ordered 2022/103/1510 and 2023/6/102 to be aligned within 60 days; not done (G256). The 2026
  Dinara founding uredba 2026/26/293 repeats the Ministry consent tier (G260, not adjudicated). NN 60/26 misnumbers
  paragraphs in 2019/25/503 čl. 9 and čl. 15 now points to a deleted article (G262). Our consolidations of the
  strategic-planning law (čl. 14, 26, 48 after 2022/151/2349) and of the AIF pravilnici are stale.
- Not cached: Ustavni sud U-II-2645/2021 (2021/125/2130), HAK Statut, Uredba 2024/22/354. Not checked: EU texts
  (Dir. 2004/42, 2010/75, AIFMD, Reg. 1370/2007), Geneva Convention on road traffic.

## Rounds 31-32 (2026-12-15/16; dorian/claude-code, user: "Do large batches with usage limit of 80%")
- Integrated here: G263-G273 (11 batches): ustanove (Vlada founding uredbe), pas pomagač, rodiljne i roditeljske
  potpore, invazivne strane vrste, mirovinska osiguravajuća društva, proračun, voda za ljudsku potrošnju, ceste,
  radiološka i nuklearna sigurnost, mirovinsko osiguranje 2025, privatna zaštita. Rounds now planned at
  `new 60 6` again (round 33: G274-G285, round 34: G286-G297, in review or adjudication).
- Results: 90 rows adjudicated: 39 confirmed (21 high, 12 medium, 2 low; plus 3 lapsed and 1 repealed act),
  49 rejected, 2 unsure (G264-00 castration rule depends on IGDF/ADI standards; G269-12 consent of the European-
  affairs minister not visible in NN).
- Report: law-group final 1368 (708 high / 607 medium / 53 low); 788 of 1370 new bylaws in force have a confirmed
  defect (480 a high one).
- Strongest: road-patrol work closed to every person with a disability (G270-07); retrofitting hot-water return
  lines in existing hotels, hospitals and ships by 31.12.2025 (G269-17); a personal reactor-operator licence and
  Ministry approval of plant changes and dose limits that the nuclear-safety law does not provide (G271-15/00/05);
  a lifetime exam ban after three failures, card and exam fees, and no-fault liability of inspectors for lost IDs
  (G273-01/00/03/11); a pension-review register declared "tajni podatak" (G272-04); online publication of private
  donors of cultural institutions (G268-13); duty to return assistance-dog cards within 8 days (G264-09).
- Cost: 5.2M subagent tokens (G263-G273).
- Notes: our consolidations miss NN 156/25 (repeal of Zakon o cestama čl. 9 st. 1-18) and NN 133/23 (čl. 88-89);
  the 2017 Vojna policija and 2018 nuclear pravilnici still name bodies abolished in 2018. One adjudicator (G265)
  killed a process it thought was its own; prompts now forbid stopping processes an agent did not start.
- Not cached: HAPU wind-up decision text (2000/54/1204), Ispravak 2023/88/1384, Government guarantee and travel
  decisions. Not checked: EU texts (Dir. 2020/2184, 2014/87, 2013/59, 2011/85, 2022/362, Reg. 1143/2014), IGDF/ADI
  standards.

## Round 33 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G274-G285 (12 batches): služba u Oružanim snagama, carinska služba, obrana, tržište nafte,
  vode, šumski reprodukcijski materijal, zaštita sorti, zaštita okoliša, zračni promet, životno partnerstvo,
  udomiteljstvo, rad. Round 34 (G286-G297) is in adjudication, round 35 (G298-G309) in review.
- Results: 105 rows adjudicated: 60 confirmed (38 high, 18 medium, 1 low; plus 2 repealed and 1 lapsed act),
  42 rejected, 3 unsure (G285-04 diagnosis code on the sick note depends on Ispravak 2015/39/817, not cached;
  G281 and G278 each depend on a consent or plan not visible in NN). G283 (životno partnerstvo): all 5 rejected.
- Report: law-group final 1449 (751 high / 642 medium / 56 low); 833 of 1433 new bylaws in force have a confirmed
  defect (508 a high one).
- Strongest: military police may detain a soldier up to 24 h for any breach of order, obtain operators' traffic
  and location data on an internal request, use firearms against an attack on property with no threat to life,
  and keep personal data at least 30 years (G276-12/13/15/09); specialists in training paid 85% and medals revoked
  without a statutory basis (G274); deletion from the forest seed register refused for 12 months and certificate
  fees set by the institute's own price list (G279-06/13); every occupational-medicine specialist, private doctors
  included, must sit on the HZJZ commission and the e-record of employment requested only online (G285-09/06);
  two aviation bylaws adopted without the consent of the construction or health minister (G282-09/00).
- Cost: 5.4M subagent tokens (G274-G285).
- Notes: our consolidated Zakon o radu misses USUD 2023/64/1077 (čl. 192 st. 4-6) and 2022/151/2343 čl. 52;
  the customs-laboratory tariff under EU customs law (ZPCZEU čl. 22) is left for a separate review (G275).
- Not cached: Ispravak 2015/39/817, Plan 2023/84/1335. Not checked: EU texts (Dir. 1999/105, Reg. 996/2010, EU
  flight-time rules).

## Round 34 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G286-G297 (12 batches): svjetlosno onečišćenje, naoružanje i vojna oprema, državna izmjera i
  katastar, središnji registar stanovništva, odgoj i obrazovanje (with osobna asistencija), presađivanje organa,
  hrvatski branitelji, sigurnost prometa na cestama, institucionalni okvir fondova EU, šume, ustanove, putne
  isprave. Round 35 (G298-G309) is in adjudication, round 36 (G310-G320) in review.
- Results: 103 rows adjudicated: 51 confirmed (18 high, 31 medium, 2 low), 49 rejected, 3 unsure (G289-15 depends
  on Odluka 2025/121/1725, not cached; G290-11 on the Državni pedagoški standard, not cached; G294-08 on a prior
  opinion not recorded in NN). One lapse claim rejected: Uredba 2009/64/1438 (HANDA) is still in force.
- Report: law-group final 1467 (760 high / 651 medium / 56 low); 846 of 1497 new bylaws in force have a confirmed
  defect (516 a high one). The report is built from every adjudication on disk, so batches of this round closed
  before integrate-r33 were already counted there.
- Strongest: lit billboards banned at junctions, outside settlements, in forests and near water, and compulsory
  five-yearly light measurement with reports kept permanently (G286-03/09/10); a ban on patent applications for
  inventions made under armed-forces contracts and a prior defence-ministry approval for any filing (G287-09/10),
  NATO NCAGE registration imposed on every supplier (G287-13); inspectors pay for a lost ID card whatever the cause
  (G288-07) and OIB and ID-card numbers of everyone who receives a boundary invitation (G288-11); tuition for some
  foreign pupils in public schools, a 7.50 EUR/h minimum wage for teaching assistants and early enrolment cut to
  children turning six by 31 December (G290-17/21/07); free temporary graves and repayments imposed on cemetery
  owners and removal of Vukovar memorial-cemetery monuments at the builder's cost (G292-00/02); one owner barred
  from a second inspection station in a municipality, against U-II-16/2006 (G293-00), and a HAK fee for a failed
  competence check set by HAK itself (G293-05); a ministerial pravilnik on eligible EU-fund costs with no statutory
  power (G294-07); the other parent's consent still required for a child's passport after NN 10/2023 (G297-00).
- Cost: 5.4M subagent tokens (G286-G297).
- Notes: Uredba 2009/64/1438 still names HANDA and was never harmonised after the 2017 merger (needs a full
  review); Pravilnik 2003/5/48 (armaments) and the tree-marking pravilnik 2019/71/1506 were never aligned within the
  deadlines their amending laws set. The All-findings doc tab hit the 20,000-block limit; allf_split.py now also
  renders the laws-in-force tables as bullets.
- Not cached: Odluka 2025/121/1725, Državni pedagoški standard 2008/63/2129-2130, Ispravak 2025/80/1069, Ispravak NN
  22/2010. Not checked: EU texts (Reg. 2021/1060, Reg. 765/2008, Dir. 2000/79, Reg. 2016/1191).

## Round 35 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G298-G309 (12 batches): dobrovoljni mirovinski fondovi, mirovinska osiguravajuća društva, tržište
  kapitala, Fond za zaštitu okoliša, zaštita osoba s duševnim smetnjama, lovstvo, sjeme i sadni materijal, Pomorski
  zakonik, UCITS fondovi, Vlada, poljoprivreda, alternativni investicijski fondovi. Round 36 (G310-G320) is in
  adjudication, round 37 (G321-G332) in review.
- Results: 106 rows adjudicated: 52 confirmed (29 high, 17 medium, 3 low, 3 lapse claims), 54 rejected, 0 unsure.
  Lapse claims confirmed: Odluka 2016/44/1139 (one-off aid, legal basis repealed in 2018) and Naputak 2007/126/3596
  (one-off instalment scheme) lapsed; Pravilnik 2019/39/815 repealed by 2022/150/2319 from 1 January 2023.
- Report: law-group final 1522 (791 high / 672 medium / 59 low); 883 of 1557 new bylaws in force have a confirmed
  defect (540 a high one). As before, the report counts every adjudication on disk, including round-36 batches
  already adjudicated.
- Strongest: a public register of vehicle-fee payers with name, MBG and home address of natural persons
  (G301-00); coercion of psychiatric patients on a "sigurnost" ground the law left out, and chemical sedation
  counted as restraint (G302-05/07); a government decree binding courts and the DORH to hand case files to the
  ECtHR agent on his deadlines (G307-02); banks made to file Hanfa's full periodic supervisory reports and
  governance questionnaires asking every board member's age and nationality (G300-16/09); research seed imports
  tied to supplier and producer registration, and packaging makers made to print serial numbers and report to the
  Agency (G304-00/01/02/03/04); a ministry technical certificate for every foreign ship before cabotage, island-line
  crews limited to Croatian or EEA nationals and Croatian required of every crew member on Croatian ships (G305).
- Cost: 5.95M subagent tokens (G298-G309).
- Notes: the flour pravilnik 2020/5/61 has had no legal basis since NN 52/21; one NN text has a soft hyphen inside a
  word (quote checks must normalise it); the 2001 Ustav text is not cached (G301 quoted Ustav čl. 37 from
  2010/85/2422).
- Not checked: EU texts (Reg. 3577/92, Dir. 2002/59, SOLAS, EMIR čl. 35, Reg. 2016/1191 and the EU hygiene and
  pension directives); EUR-Lex holds titles only for most of them.

## Round 36 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G310-G320 (11 batches): sustav civilne zaštite, mjeriteljstvo, higijena hrane, služba u Oružanim
  snagama, zdravstvena zaštita, zaštita na radu, socijalna skrb, sustav državne uprave, ustanove, lijekovi, obvezni
  mirovinski fondovi. Round 37 (G321-G332) and round 38 (G333-G343) are in adjudication.
- Results: 83 rows adjudicated: 39 confirmed (18 high, 20 medium, 1 low), 43 rejected, 1 unsure (G317-05: whether
  the Vijeće opinion and union consultation required by the pay law preceded the DZS decree's pay coefficients).
- Report: law-group final 1582 (819 high / 700 medium / 63 low); 930 of 1675 new bylaws in force have a confirmed
  defect (563 a high one). The report counts every adjudication on disk, so round-37 batches already closed are
  included.
- Strongest: municipalities told to fill civil-protection units from voter rolls, military records and utility
  lists, and blood group recorded for every unit member (G310-07/11); ordinary guards may search and bring in
  civilians (G313-02); the hunters' association made sole trainer and examiner of game inspectors, and shellfish
  purification allowed only in Croatian plants (G312-04/01); nurses pay for a repeat specialist exam, every breach
  of working hours a serious breach of duty, inspection powers over private defibrillator owners (G314-06/02/11);
  "nacionalnost" a mandatory field for every social-welfare user (G316-03); the metrology office given vehicle
  market surveillance and withdrawal powers by an internal-organisation decree (G317-00); adverse-reaction reports
  barred from liability proceedings, and all shortage-monitoring data kept secret (G319-08/14); the metrology office
  freed from liability for destroyed samples (G311-03); a capital-report audit with no delegation since 2018
  (G320-02).
- Cost: 5.47M subagent tokens (G310-G320).
- Notes: the Hrvatski restauratorski zavod Uredba 1997/2/27 keeps a 7-member board although 2022/83/1245 čl. 37
  st. 1 allows 3 or 5 (found by the G318 adjudicator, not yet reviewed). check_adj_quotes.py checks quotes only
  against the base bylaw; quotes taken from an amending act (G319-02, from 2015/107/2092) are verified with
  scratch/find_quote_nn.py. The G321 adjudicator reports some 4,400 NN acts published since 2024 missing from the
  cache, so in-force checks for recent acts partly rest on index titles.
- Not checked: EU texts (MDR, Dir. 2011/24, Reg. 2022/123, Reg. 2018/858, GDPR), the Uredba o nazivima radnih
  mjesta NN 22/24 (not cached).

## Round 37 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G321-G332 (12 batches): obvezno zdravstveno osiguranje, zračni promet, sigurnost prometa na
  cestama, nestale osobe, morsko ribarstvo, elektronički mediji, carinska služba, obrana, zaštita okoliša,
  poljoprivredno zemljište, odgoj i obrazovanje u školi, turistička djelatnost. Round 38 (G333-G343) is adjudicated
  except for closing; round 39 (G344-G355) is in review and adjudication.
- Results: 108 rows adjudicated: 67 confirmed (31 high, 32 medium, 4 low), 41 rejected, 0 unsure.
- Report: law-group final 1655 (852 high / 738 medium / 65 low); 978 of 1730 new bylaws in force have a confirmed
  defect (592 a high one). The report counts every adjudication on disk, so round-38 batches already closed are
  included.
- Strongest: the aviation weapons pravilnik without a legal basis since NN 84/11 but still applied, a boat-skipper
  licence demanded of seaplane commanders, landowners ordered to cut trees near aerodromes (G322-00/03/11); a
  school security worker's contract ends automatically if training is not completed, "nacionalnost" and body
  measurements recorded for every pupil, pupils with Serbian, Montenegrin or Bosnian as mother tongue barred from
  preparatory Croatian (G331-00/16/02); a TV/radio concession revoked for not replacing a promissory note,
  on-demand providers bound by broadcasters' logging duties (G326-07/10); public access to unclassified defence
  data left to the author, aerial filming of news reserved to national TV and HINA, reservists called by phone
  although the law requires delivery to the address (G328-06/16/19); review deadlines cut to 15 days for drivers
  found unfit, a ban on refilling car air-conditioning, personalised plates deregistered for an unpaid renewal fee
  (G323-02/13/04); the aquaculture water-right pravilnik never aligned with NN 57/22, tenant payments applied to
  the oldest debt whatever the tenant designates, pomace and sludge rules without a statutory basis
  (G330-11/14/07/04).
- Cost: 5.66M subagent tokens (G321-G332).
- Notes: the Zakon o provedbi Uredbe (EU) 2024/1083 (2026/27/304) repealed ZEM čl. 25 and 73-83 from 2026-03-26;
  the Naputak 2022/107/1583 lost its basis and was not repealed (G326 adjudicator). The G330 adjudicator found that
  the cached NN 127/25 text does contain the Obrazac 1 annex the reviewer thought missing.
- Not checked: EU aviation regulations, the 2018 primary-school collective agreement and the training-programme
  act 2025/70/915 (not cached), Directive 2010/13 and the Commission guidelines.

## Round 38 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G333-G343 (11 batches): plemeniti metali, ceste, policija, financiranje vodnoga gospodarstva,
  mirovinska osiguravajuća društva, sudovi, zaštita prirode, vatrogastvo, elektroničke komunikacije, nabava i
  posjedovanje oružja, osiguranje. Round 39 (G344-G355) is in review and adjudication.
- Results: 77 rows adjudicated: 40 confirmed (19 high, 18 medium, 1 low, 2 lapse claims: two water-financing
  uredbe orphaned when their basis was deleted in 2013 and 2024), 36 rejected, 1 unsure (G333-16: a hallmark fee
  that depends on whether Croatia is bound by the 1972 Vienna Hallmarking Convention; treaties are not cached).
- Report: law-group final 1655 (852 high / 738 medium / 65 low), unchanged since round 37 because the round-38
  adjudications already on disk were counted then; 978 of 1736 new bylaws in force have a confirmed defect.
- Strongest: platinum 850 left without a hallmark, fees for "other services" and for the hallmark pictures shops
  must display (G333-00/14/15); police officers liable for a lost badge without fault, psychosocial procedures
  compulsory for all ministry staff (G335-03/09); one change of pension-insurer choice per day, a 24-month
  transfer window counted the wrong way (G337-00/10); an eliminating fitness test graded by one kinesiologist for
  court police, the uniform described in an unpublished "propisnik" (G338-02/07); conservation objectives for most
  of the ecological network posted only on the Ministry website, phone costs deducted from pay without consent
  (G339-08/00); fire units charged by population for the county dispatch centre (G340-12); a mast operator made to
  rebuild its mast for a competitor (G341-10); a 15-day appeal deadline and a 3-month wait for weapons-fitness
  examinations, doctors reporting illnesses that "may" affect fitness (G342-00/01/10); an actuary appointment
  deadline that the law makes impossible to meet (G343-06); border-road transit restricted by the carrier's seat
  (G334-13); rafting and floating-object water fees without a statutory payer or basis (G336-00).
- Cost: 4.84M subagent tokens (G333-G343).
- Notes: ZEK čl. 41 was repealed by ZKS čl. 115 but our consolidated ZEK still shows it; 2026/45/523 čl. 36 keeps
  the incident pravilnik in force (G341). Some NN texts carry a soft hyphen inside words (2023/7/110); quote checks
  normalise it. The G336 adjudicator estimates the cache holds about a third of the 2024-2026 acts.
- Not checked: Solvency II, EECC, Directive 2015/1535, the EU free-movement and transport texts, the Vienna
  Hallmarking Convention.

## Round 39 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G344-G355 (12 batches): krv i krvni pripravci, državna potpora u poljoprivredi, sustav državne
  uprave, sjeme i sadni materijal, ustanove, sigurnost prometa na cestama, prijevoz opasnih tvari, šumski
  reprodukcijski materijal, HANFA, zračni promet, ovrha, služba u Oružanim snagama. Round 40 (G356-G367) is in
  review and adjudication.
- Results: 79 rows adjudicated: 38 confirmed (15 high, 9 medium, 4 low, 10 lapse claims: 8 lapsed, 2 repealed),
  38 rejected, 3 unsure (G344-02/07: whether the medical chamber's opinion was obtained and whether unpublished
  ministry instructions exist; G355-10: where the entry-test pass mark is set).
- Report: law-group final 1683 (867 high / 747 medium / 69 low); 999 of 1790 new bylaws in force have a confirmed
  defect (604 a high one).
- Strongest: blood donation limited to Croatian citizens (G344-12); Ministry approval for third-country seed
  production copied from the repealed 2005 law, fees and supervisor-approval withdrawal without a statutory basis
  (G347-15/00/02); a private sports association certifying cars for registration, lost licences announced in NN at
  the holder's cost (G349-08/13); B1 Croatian for non-citizen ADR drivers, a minimum age of 21 for safety advisers
  (G350-00/09); forest owners made to surrender seed, owners billed for supervision at the body's own tariff
  (G351-09/00); a 5 EUR register fee for promissory notes (G354-00); a seal with the state coat of arms for a school
  without public powers (G348-03).
- Cost: 5.05M subagent tokens (G344-G355).
- Notes: G345 (agricultural state aid) and parts of G346, G348 and G352 were bylaws no longer in force; the
  adjudicators distinguish "lapsed" (basis law gone, Ustavni sud U-II-4094/2005) from "orphan". The consolidated
  Zakon o građevinskoj inspekciji lacks čl. 61.a-61.f added by 2024/145/2375 (not on the SHAKY list; G356).
- Not checked: EU blood, seed and ADR directives, Reg. 1321/2014, Reg. 909/2014; NN Međunarodni ugovori.

## Round 40 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G356-G367 (12 batches): građevinska inspekcija, Fond za zaštitu okoliša, Zakon o radu, zaštita na
  radu, Pomorski zakonik, Obiteljski zakon, eksplozivne tvari i oružje, tržište kapitala, carinsko zakonodavstvo EU,
  sprječavanje pranja novca, morsko ribarstvo, zdravstvena zaštita. Round 41 (G368-G379) is in adjudication, round
  42 (G380-G391) in review.
- Results: 82 rows adjudicated: 38 confirmed (15 high, 19 medium, 2 low, 2 lapse claims), 42 rejected, 2 unsure
  (G360-02: whether the environment minister's consent was given; G363-13: depends on Reg. 909/2014 art. 24).
- Report: law-group final 1720 (882 high / 767 medium / 71 low); 1027 of 1866 new bylaws in force have a confirmed
  defect (617 a high one).
- Strongest: a 2015 family-law rulebook still routes every child under 14 through a special guardian, a rule the
  Ustavni sud struck down (G361-02); employers made to keep records and personnel files on pupils, community-service
  persons and agency workers they do not employ, workers given an 8-day reporting duty (G358-12/14/13); crypto
  providers filing monthly AML reports the law requires only on request (G365-09/10); collectors and museums made
  to install monitored alarms, a visitor log for shooting ranges (G362-00/07); mandatory online filing through the
  Chamber of Commerce portal against ZUP (G364-00); counties ordered to set a minimum number of tourist clinics
  (G367-08); officials paying for lost cards and uniforms regardless of fault against ZDS čl. 129 (G378-07/11).
- Cost: 5.21M subagent tokens (G356-G367).
- Notes: several consolidated laws were stale (Zakon o građevinskoj inspekciji čl. 57.a-61.f, Obiteljski zakon
  after U-I-3941/2015 and NN 156/23, Pomorski zakonik čl. 180); the adjudicators rebuilt the articles from the NN
  acts. G370 (izvanparnični postupak, round 41) had nothing to adjudicate.
- Not checked: Directive 89/656, CJEU C-55/18, ILO conventions, Reg. 1224/2009, Reg. 909/2014, Directive 2012/34/EU.

## Rounds 41 and 42 (2026-12-16; dorian/claude-code, same instruction)
- Integrated together (round 42 closed before the round-41 integrate started): G368-G391 (24 batches). Round 41:
  željeznice, proračun, izvanparnični postupak, zaštita od požara, predškolski odgoj, sport, zarazne bolesti,
  sjemenski materijal, radiološka i nuklearna sigurnost, Vlada, civilna zaštita, visoko obrazovanje. Round 42:
  sigurnosno-obavještajni sustav, odvjetništvo, mjeriteljstvo, osiguranje, tržište kapitala, vatrogastvo,
  poljoprivreda (hrana), sustav državne uprave, socijalna skrb, morsko ribarstvo, obrana, zračni promet. Round 43
  (G392-G404) is in adjudication.
- Results: 155 rows adjudicated: 82 confirmed (37 high, 36 medium, 5 low, and 4 status rows: 2 lapsed, 1 repealed,
  1 still in force with its only legal basis deleted), 69 rejected, 4 unsure (G380-08: whether the Vlada gave the
  ZSOS čl. 16 st. 2 consent; G381-04: Services Directive not cached; G386-00: whether the ZSDU čl. 38 st. 3
  consent was given; G386-01: EU egg marketing rules not cached). G370 had nothing to adjudicate.
- Report: law-group final 1798 (919 high / 803 medium / 76 low); 1086 of 1978 new bylaws in force have a confirmed
  defect (647 a high one).
- Strongest: municipalities sending vaccination providers the names, birth dates and addresses of everyone under 18
  and over 60, and compulsory measures beyond the closed list of the infectious-diseases law (G374); the ZSIS card
  claiming access to the premises of private persons (G380-09); Bar fees on foreign firms and extract requests that
  are not members (G381-03); Hanfa extending issuers' and board members' liability to every duty of its rulebook
  (G384-13) and a CCP rulebook whose only basis NN 123/26 deleted (G384-04); insurers made to publish the
  independent actuary's opinion (G383-04); firefighters' blood group in the national database (G385-00); a 0.3 NM
  zone around purse-seiners binding all vessels (G389-05); procedure design given to aerodrome operators at
  controlled aerodromes (G391-09); EU-certified nuclear experts needing B2 Croatian before recognition (G376-10).
  Officials paying for lost cards and uniforms regardless of fault, against ZDS čl. 129, recurs (G369-00, G371-13,
  G380-01/04/10, G387-03).
- Cost: 10.45M subagent tokens for the adjudicated batches (G368-G391) plus 0.10M for G370.
- Notes: stale consolidations rebuilt from the NN acts by the adjudicators: Zakon o obrani (U-I abolition of čl. 23
  of the 2015 amendment, 2017/110/2605, so čl. 91 st. 4 not st. 5), ZTK čl. 295, 2020/106/2001, ZSPC čl. 266. One
  adjudicator (G376) made a small string fix with an inline heredoc instead of a script file; the output was
  re-verified.
- Not checked: Reg. 883/2013, Reg. 1308/2013 and 2023/2465, Directive 2006/123, Directive 2013/59/Euratom, EU
  aviation regulations (139/2014, 2017/373, 2018/1139), EMIR art. 17; not cached: 2007/130/3730, 2012/61/1494,
  2021/80/1495.

## Round 43 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G392-G404 (13 batches): mjeriteljstvo, tajnost podataka, elektronički mediji, zaštita od požara,
  sigurnost prometa na cestama, radiološka i nuklearna sigurnost, sustav državne uprave (MVEP and other ministries),
  odgoj i obrazovanje u osnovnoj i srednjoj školi, sustav civilne zaštite, pomorsko dobro i morske luke, proračun,
  policija, plaće u državnoj službi i javnim službama. Round 44 (G405-G418) is in review and adjudication.
- Results: 82 rows adjudicated: 45 confirmed (14 high, 27 medium, 3 low, 1 lapse claim: repealed), 37 rejected,
  0 unsure.
- Report: law-group final 1840 (932 high / 829 medium / 79 low); 1110 of 2000 new bylaws in force have a confirmed
  defect (658 a high one).
- Strongest: the Državno sudbeno vijeće classifying anything that would harm its work, outside the ZTP čl. 5
  fields (G393-02); the 30% catalogue quota applied to on-demand services established abroad, and ARHIVA/SNIMKA
  labels beyond the repeat-marking delegation (G394-07/00); a school security worker's contract ending by
  operation of law if a training programme is not finished (G399-00); public-service staff with under six months'
  service left unrated and without pay points (G404-00); radiological emergency plans and response costs put on
  scrap dealers, food and water businesses and anyone at whose activity an event arose (G397-10/11); private
  hotels, malls and stadiums made to buy and display alarm posters, siren tests put on media and telecom providers
  (G400-04/01); the five port-authority founding uredbe omitting the ZPDML čl. 87 st. 2 status determination, with
  the Rijeka and Ploče boundaries depending on unpublished drawings (G401); the MVEP mission-category list, tied to
  diplomats' pay, withheld from NN since 2003 (G398-00); a pupil-driver rulebook with no legal basis since 2013
  (G396-00/01). Officials paying for lost cards and uniforms regardless of fault recurs (G396-03, G397-14,
  G400-11).
- Cost: 5.29M subagent tokens (G392-G404).
- Notes: the G393 DSV bylaw had been mapped to the wrong law (Državnoodvjetničko vijeće); the adjudicator reviewed it
  against ZTP and ZDSV. The G392 and G403 batches confirmed nothing.
- Not checked: Directive 2013/59/Euratom, AVMSD art. 13, Reg. 883/2013, Directive 2006/126 beyond the 2013
  transposition list; not cached: 2011/141/2845, 2025/74/978, the Zakon o Narodnim novinama.

## Rounds 44-46 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G405-G426 (22 batches; round 45 G419-G420, round 46 G421-G426). `select_lawgroup.py new` is
  exhausted after G426: every law left has fewer than 3 bylaws from 1995. Round 47 (G427-G440, in review) uses
  the new `pack` mode (task infra-select-pack): two or three small groups per batch, up to 5 bylaws.
- Results: 46 rows adjudicated: 25 confirmed (3 high, 9 medium, 13 lapse claims: 6 lapsed, 7 repealed),
  20 rejected, 1 unsure (G407-06: whether the IMO cargo codes made "sastavni dio" of 2018/69/1413 were published
  in NN Međunarodni ugovori, which is not cached). Six batches had nothing to adjudicate (G416, G421-G424, G426).
- Report: law-group final 1851 (935 high / 837 medium / 79 low); 1117 of 2073 new bylaws in force have a confirmed
  defect (661 a high one).
- Strongest: the cadastral-survey pravilnik never aligned with NN 152/24 although its čl. 94 ordered it within six
  months: owners still mark boundary points at their own cost (G411-06, high), disagreeing owners are sent to the
  abolished javni uvid, the justice minister's deleted consent is still required, and binding technical
  specifications sit only on the DGU website (G411-07 to -10); inspected jewellery producers and suppliers made to
  pay for testing failed samples without a legal basis (G415-00, high); trail marking in every protected area tied
  to the park institution's consent and handed to HPS by a visual-identity pravilnik (G406-02, high); the CARNet
  board still appointed by the minister although since 2020 the ZoU gives founder appointments to the Vlada
  (G405-03); the Ured predsjednika Vlade given a consent veto over the EU-funds coordinating body where the law
  says only "u suradnji" (G410-00); no procedure for the housing and schooling rights of families of killed or
  disabled police officers (G418-00); unit praise awarded by commanders the ZSOS does not name (G409-00).
- Rejected after checking: the ecological-network map as a GIS layer (the ZZP itself defines it so, G406-00); the
  Ministry as appeal body for school inspection (transitional čl. 45 of the law still applies, G412-00); the
  metrology inspector's card against the Zakon o službenoj iskaznici (a separate card under a special law, G420);
  the 2007 crew pravilnik for offshore objects (ZID 2008 extends the crew chapter to them, G407-00).
- Road-traffic homologation rulebooks (TPV; G413, G419, G421, G423-G426, 41 bylaws): no confirmed defect; 9 old
  editions confirmed repealed; recurring open questions on national homologation as a market condition after EU
  accession and on Croatian-only staff qualifications, not checkable offline.
- Cost: 5.78M subagent tokens (G405-G426, including 0.77M for the six batches without adjudication).
- Not checked: Directive 2014/32 (MID), Directives 2003/96 and 92/83 (G416 excise minima stay open questions),
  EU type-approval regulations (2018/858, 167/2013, 168/2013), Reg. 2021/1060; not cached: NN Međunarodni
  ugovori, the 2025/123/1774 correction, the framework TPV pravilnici 2009/16/339-340 (stubs only).

## Round 47 (2026-12-16; dorian/claude-code, same instruction)
- Integrated here: G427-G440, the first 14 packed batches (`select_lawgroup.py pack 60 3 5`, 60 bylaws). Round 48
  (G441-G454) and round 49 (G455-G469) are in progress; about 142 bylaws from 1995 remain unpicked after round 49.
- Results: 135 rows adjudicated: 68 confirmed (28 high, 28 medium, 4 low, 8 lapse claims: 7 lapsed, 1 repealed),
  66 rejected, 1 unsure (G431-13: residence certificate for natural-person bidders, turns on EU law not cached).
- Report: law-group final 1921 (968 high / 870 medium / 83 low); 1124 of 2210 new bylaws reviewed (G16-G440) have
  a confirmed defect.
- Strongest: the special motor-vehicle tax pravilnik 2017/1/2 (G430: proportional tax on leased foreign cars cut to
  leases of up to four years, price, power and five-year limits on the unconditional exemption for adapted vehicles,
  invoice price as base against the notified price, paperwork breaches deemed "illegal use"); a police licence,
  register and work ban for stewards with no basis in the sports-riots law (G428-01); sexual-violence victims'
  check-ups and rehabilitation narrowed beyond the 2015 law (G429-04, -06, -07); a building-manager certificate the
  law says "vrijedi neograničeno" made to lapse, and paid training forced on exam-only routes (G434-08, -09);
  the State premises sale decree still imposing the resale ban and buy-back right removed in 2018 (G435-01) and
  the associations funding decree declaring grants non-appealable (G435-09); licensed individual energy auditors
  barred from working alone (G432-11, -12); displaced persons' and refugees' status and housing cut beyond the law
  (G432-02, -04); a newcomer allowed to take a collecting society's approval and citizenship required for the
  copyright council (G437-02, -07); surveyors barred over a pending criminal case (G433-14); destruction costs of
  seized goods charged under the coffee-tax law (G438-08); new public employees obliged to activate an e-Građani
  mailbox (G436-04); a won renewable-energy tender annulled on mere suspicion (G431-14).
- Rejected after checking: the HAKOM measurement fee (ZUP costs, and a new tariff from 2027, G436-08); the emission
  charge for small installations (the Environmental Fund Act čl. 13 creates it, G434-01); the HGK FIDIC rules
  (G436-00); the 2010-2011 loan-guarantee decrees (spent, G427).
- Process: an adjudicator's grep over hier/review/*.md also matched compiled findings under hier/review/scratch/
  (G454; unrelated lines, not used). Prompts now exclude hier/review/scratch/ other than the agent's own folder.
- Cost: 6.35M subagent tokens (G427-G440).
- Not checked: Directive 2003/87 (ETS), Reg. 2018/1727 (Eurojust), GDPR, eIDAS, the 2023 HGK Statut amendment,
  the NN 110/98 correction.

## Round 48 (2026-12-16; dorian/claude-code, same instruction)

- Integrated here: G441-G454, 14 packed batches (`select_lawgroup.py pack 60 3 5`). Round 49 (G455-G469) is in
  adjudication and round 50 (G470-G486, 17 batches, 60 bylaws) in review; about 82 bylaws from 1995 remain
  unpicked after round 50.
- Results: 110 rows adjudicated: 54 confirmed (27 high, 21 medium, 6 lapse claims: 5 lapsed, 1 repealed),
  50 rejected, 6 unsure (G441-02 and -03, two in G444, one each in G445 and G452).
- Report: law-group final 1965 (995 high / 887 medium / 83 low); 1153 of 2270 new bylaws reviewed (G16-G454) have
  a confirmed defect.
- Strongest: a textbook Naputak refusing all new-year textbooks to pupils who have not returned or paid for old ones,
  with a flat 50% damage charge (G447); patent applicants charged the Zavod's conversion and bank costs (G447);
  the investment-incentive decree taking away the whole 10-year tax benefit for missing a 10% productivity rise and
  demanding the full minimum investment in the first year against the law's three years (G445); the patent and
  trademark attorney exam limited to two attempts for life (G446-00); OPZ settlement reductions barred for income
  tax and contributions (G446-09); a refund proof for discounts to small VAT-exempt businesses that ZPDV no longer
  requires (G446-18); a Paying Agency entry for historic vineyards made to wait for a positive HAPIH opinion
  (G450-08); force or jamming against drones merely for being in a restricted zone (G451-05); cybersecurity contact
  data due in 8 days where the law gives 15 (G451-11); owners' minority, Roma or disability status on mandatory
  forms with no legal basis (G451-01); a ban on class 3R/3B/4 laser pointers anywhere in public space (G441-09);
  investigation-commission members made personally liable for "svu štetu" (G441-18).
- Rejected after checking: a two-year tax refund limitation (a 2021 law now provides it, G446-01); police assistance
  in enforcement charged as a cost (Ovršni zakon čl. 48 st. 5, G451-06); the exposed-workers register (health-care
  law basis, G441-01); the wine-notice exemption (G450-15).
- Cost: 6.24M subagent tokens (G441-G454).
- Not checked: the 1984 occupational-health pravilnici (NN 5/84, 3/84), whether the telecoms minister's 2016 opinion
  was obtained (G441-02), the 2013 VAT-rulebook correction (NN 85/13), the 2023/81/1288 correction, GDPR and the
  EU directives cited.

## Rounds 49-50 (2026-12-16; dorian/claude-code, same instruction)

- Integrated here together: G455-G486, 32 packed batches (`select_lawgroup.py pack 60 3 5`). Round 51 (G487-G502,
  16 batches) is in adjudication and round 52 (G503-G509, 7 batches, the last 22 unpicked bylaws) in review; after
  round 52 no bylaw from the 1995 selection is left unpicked.
- Results: 198 rows adjudicated: 99 confirmed (50 high, 43 medium, 2 low, 4 lapse claims: 2 repealed, 1 lapsed,
  1 orphan), 97 rejected, 2 unsure (G472-06, G474-15).
- Report: law-group final 2049 (1036 high / 928 medium / 85 low); 1212 of 2391 new bylaws reviewed (G16-G486) have
  a confirmed defect.
- Strongest: population-register rules recording skin colour, height, weight and health status outside the law's
  closed data list, and EEA nationals allowed to register an address only with a deed, certified lease or owner's
  consent (G460-08, -10); prior-learning validation limited by nationality and residence against "svaki pojedinac"
  (G462-14); electricity supply contracts able to start only on the 1st of a month although the law has required
  a switch within 24 hours since 1 Jan 2026 (G471-00); asset-declaration note fields published "u cijelosti",
  including data on minors and third persons that the law bars from publication (G478-03); automatic bans and CCP
  funds taken out of the bankruptcy estate by a Hanfa pravilnik (G482-08, -09); a public tender for international
  accreditors imposed on private health providers (G472-04); tobacco classes A/B still tied to domestic tobacco
  (G456-00); Red Cross payments recomputed by a rulebook allowed only to set "način i rokove plaćanja" (G456-06);
  a filing "deemed not received" without a rješenje (G474-12) and an age ban on equipment the law does not set
  (G474-05); EEA sport-trainer qualifications recognised only if Croatia runs the same programme (G476-06); the
  asbestos pravilnik not updated for the cancers added to the law in 2026, past its six-month deadline (G473-00);
  state-aid bonuses that the 2014 law removed, letting relief reach 110% of costs (G477-05, -06).
- Rejected after checking: the HFP "Kolegij list" rule (upheld by the Ustavni sud in 2010, G472-00); suspension and
  revocation of trust-service certificates (the 2017 law and its pravilnik provide for it, G470-05); a lapse claim on
  the 2013 pre-bankruptcy settlement pravilnik (still applies to pending ZFPPN cases, G479-00); leaving an energy
  community (ZTEE čl. 26 st. 6 points to the switching rules, G471-01).
- Cost: 12.81M subagent tokens (G455-G486).
- Not checked: EU texts (Directive 2019/944, Regulations 2017/2402, 1169/2011 and 2021/23, the TFEU), the WTO
  accession date (G456), Odluka 2025/121/1725 on Regulation 2024/1183 (G470), the body of the 2016 noise amendment
  (2016/60/1516), the topography amendment 2018/46/866 (G477), and whether the Hrvatski zavod za norme made the
  required proposal (G474-15).

## Rounds 51-52 (2026-12-16; dorian/claude-code, same instruction)

- Integrated here together: G487-G509, 23 packed batches (`select_lawgroup.py pack 60 3 5`). Round 52 (G503-G509,
  22 bylaws) took the last bylaws of the 1995 selection, so the law-group pass is complete: 509 batches,
  2548 bylaws, 2364 new bylaws in force reviewed.
- Results: 95 rows adjudicated: 51 confirmed (22 high, 23 medium, 2 low, 4 lapse claims: 3 lapsed, 1 repealed),
  43 rejected, 1 unsure (G500-07). G507 had only low findings and went to no adjudication.
- Report: law-group final 2091 (1057 high / 947 medium / 87 low); 1248 of 2473 new bylaws reviewed (G16-G509) have
  a confirmed defect.
- Strongest: an OIB request accepted only in person although the law applies ZUP (G493-00); two procedural deadlines
  turned into conditions for the additional-profit-tax exemption, so missing one costs 33% tax (G493-06); leftover
  court deposits turned into state revenue on a basis that probably lapsed under Ustav čl. 88 st. 3 (G492-10);
  court security officers and other officials charged for lost cards regardless of fault (G492-07, G496); the
  patients' information sheet tied to the consent of an agency abolished in 2018 (G501-00); a leasing pravilnik
  creating misdemeanours and requiring an auditor title for internal auditors (G490-05, -06); the GMO register's
  "Svatko" inspection right narrowed and trade secrets kept out against the law (G496); ID-card remote-signing
  certificates capped at three requests (G495-00); "irrevocable" consent to publish NKD register data for "other
  purposes" (G491-05); a 70 kn fee and a retail licensing regime for bill-of-exchange forms (G497-00, -01); a
  chart-of-accounts rulebook applied from before its publication (G503-03) and the airport opening-hours rulebook
  likewise (G508-00); stateless emigrants shut out of the residence certificate (G503-05); a forest-felling ban
  issued three days after its statutory basis lapsed (G508-05); the 2026 diesel compensation decree paying money from
  the budget with no law behind it, like its four predecessors (G509-03).
- Rejected after checking: the representativeness-register notice (ZUP covers incomplete filings, G499-00); the
  notary's reward charged to the applicant (ZN čl. 252, G499-02); the civil-protection radio rules (G505); the
  compulsory medical exam for irregular migrants (Zakon o strancima, G488-11); DIP archiving rules binding local
  bodies (G489-06).
- Cost: 8.46M subagent tokens (G487-G509).
- Not checked: EU texts (Regulations 650/2012, 1286/2014, 1303/2013, 2019/1157, 552/2004 and 2018/1139, GDPR,
  TFEU), the corrections 2021/4/88, 2017/18/433, 2021/49/1017 and 2023/9/201, image-only forms, and whether the
  EU-affairs minister consented to 2024/116/1920 (G500-07).

## infra-nn-fetcher (2026-12-16; dorian/claude-code)

- `ingest/nn.py`: `editions(year)` is now fetched live for the current year and never cached. A past year is cached as `*.final.json`, which is written only after that year ends. Online, the old `*.json` lists are no longer trusted, because some were written while their year was still running: the cached 2026 list stopped at NN 139 and NN was at 146. Offline, they are still read. `last_issue(year)` (`/ajax/getEditionMaxNumber.aspx`) is a fallback for `index.py`; it has not been tested live.
- Empty responses are no longer cached. `get()` and `post_json()` take an `ok` check and do not cache a response that fails it. This covers an act page without text (`has_text`: at least 20 letters in `sl-content`; 5 of the 32,402 cached pages fail, all "Greška u prikazu"), an issue listing with no acts from that issue, and an empty `acts()` list. JSON-LD 404 markers are now kept only for acts before 2015. Online, a cached empty response is fetched again.
- `NN_OFFLINE=1` reads the cache exactly as before. The 0.4 s spacing is unchanged. New `nn.RETRIES` setting (default 3, so behaviour is unchanged) lets a fetch script stop at the first refusal. `index.py` treats an uncached listing as empty when offline.
- Tests (offline, with a fake server): 40 of 40 checks pass. `index.main(1990, 2026)` with `NN_OFFLINE=1` on a copy of the index took 0.7 s and changed nothing. `NN_OFFLINE=1 ingest/index.py 2024 2026` left `data/nn_index.jsonl` byte-identical. The live `index.py 2026` run in fetch-nn-kazalo added NN 143-146 (47 acts) and did not write the 2026 list to the cache.
- Not done: `last_issue()` has never been called live; the parser assumes the response's first integer is the issue number. The 5 cached "Greška u prikazu" pages are still in the cache; the next live run fetches them again.

## fetch-nn-kazalo (2026-12-16; dorian/claude-code)

- Kazalo fetched for 30 of 37 years into `data/raw/kazalo/kazalo_<Y>.tsv` (18 MB) with `ingest/kazalo.py fetch`. NN answers HTTP 404 "Nije pronađeno" for 1999, 2008, 2013 and 2023-2026; one retry of 2025 also got 404. No refusals and no rate limits. All requests came from one process, at least 0.4 s apart: 38 Kazalo requests and about 39 for acts and the index (about 77 in all).
- `data/nn_kazalo.jsonl`: 79,238 ELIs with official type (`vrsta`), issuer (`donositelj`), status (cjeloviti akt / izmjene / dopune / izmjene i dopune / ukidanje / ispravak), title and issue. It is rebuilt offline with `kazalo.py build`. It is not yet used by `bylaw_catalog.py` and is not yet in the `make_data_bundle.py` list (`data/raw/kazalo/` is in the bundle).
- Difference list for the 30 years (Kazalo 79,238 against our index 79,228; full list in `data/kazalo_diff.json`). Only in the Kazalo (11):
  - 1993/118/1771/1: NN 404
  - 2000/13/156a, 2000/40/902a, 902b, 903a, 903b: lettered act numbers
  - 2004/54/1223, 2004/164/2882, 2005/96/1888
  - 2016/85/2080
  - 2020/25/604: NN 404

  Only in our index (1): 2016/85/1863. NN gives 404 for it; the Kazalo lists the same pravilnik as 2016/85/2080, so 1863 looks like a bad ELI in the search listing.
- Fetched 9 of the 11 Kazalo-only acts into the cache. 4 were added to `nn_index.jsonl` (2004/54/1223, 2004/164/2882, 2005/96/1888, 2016/85/2080). The 5 lettered ELIs are cached but not indexed, because readers of the index expect a numeric act number. The 2 that return 404 were not cached. Log: `data/kazalo_fill.json`.
- No Kazalo exists for 2026, so the index was refreshed live with `ingest/index.py 2026 2026`. This added NN 143-146, 47 acts (the index went from 98,409 + 4 to 98,460 rows). 11 of the 12 new laws, bylaws and USRH decisions were fetched (HTML, plus JSON-LD for laws and bylaws). 2026/146/1838 (Pravilnik o elektroničkoj komunikaciji u prekršajnom postupku) gives HTML 404, probably because it is not out yet.
- Not done: no cross-check for the 7 years without a Kazalo. 2016/85/1863 is left in the index. The per-ELI file is not used in the catalogue, which is a separate task.

## infra-fts5-search (2026-12-16; dorian/claude-code)
- Built a stdlib sqlite3 FTS5 index (SQLite 3.50.4 has FTS5) of the NN cache: `tools/nn_fts_build.py` -> `data/nn_fts.sqlite` (git-ignored), one row per article for 32,417 cached acts (570k rows, incl. the "Na temelju ..." preamble and amending-act articles) plus our consolidated laws in force today (990 laws, 59k rows, UNVERIFIED); diacritics folded, prefix queries (`ovlašt*`). Clean build 107 s (12 processes), 1.19 GB; resumable (`--max-seconds`).
- Search CLI for agents: `NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "ovlašt* pravilnik*" --law "Zakon o lijekovima" | --laws-only | --eli-prefix 2019/ | --type pravilnik --limit 20` (BM25, snippets, `--json`, `--full`); typical query 0.01-0.5 s.
- Measured (`hier/review/scratch/fts5_measure.py`, 91 'authorisation exists' rejections of G01-G31): in 45 the adjudicator relied on an article the reviewer had already cited (misread, search adds nothing); 32 a new article of a batch law, 14 another law. With mechanical queries from the bylaw quote, the relied-on article was in the top 20 for 20/46 missed cases (43%): same law 14/32 (own-law search; top 5 only 6/46), other law 3/14. That is 20/91 (22%) of these rejections.
- Recommendation: adopt in the reviewer brief as a cheap step before any "no legal basis" claim (search own law with `--law`, then `--laws-only`; ~3k tokens per 20-hit query); embeddings not justified (no stdlib option; the larger share, misreading a cited article, is not a retrieval problem).
- Not done: briefs/prompts not edited; queries were mechanical (a reviewer writing its own queries may do better or worse); target matching is article-level and heuristic from the adjudicator's law_provision; no live test with a reviewer run.

## fetch-nn-usrh-missing, court-annulled (2026-12-21; dorian/claude-code)
- 459 Constitutional Court (USRH) acts in `nn_index.jsonl` had no cached page (U-II 48, U-III 141, U-VII 27, other 235). 457 were fetched (one process, nn.py spacing, no refusals; 1 HTTP 404, 1 page without text). The cache now holds 6,118 of 6,120.
- Every confirmed finding's bylaw was matched against all cached USRH decisions (NN issue of the bylaw cited within 600 characters after its title). 71 matches (59 findings, 35 decisions) were read in full; every quoted operative sentence was checked verbatim.
- Result: 1 finding moot. G207-01 (čl. 6 st. 1 of 2008/134/3789, town-founded companies ordering tows and fining) relies on words annulled by U-II-5696/2012 of 9.10.2018 (NN 98/2018), on the same ground; the 2019 amendment did not restore them. The review had quoted the 2008 base text. 10 findings: the Court annulled other parts of the same bylaw. 7: the Court's reasoning supports the finding. None was upheld against the finding's argument; the rest cite the bylaw only in passing.
- New `hier/review/court_annulled.json` (key, decision, operative quote); `hier/report_tables.py` drops its keys from the final lists (the adjudicators' records are unchanged) and `REPORT.md` states the correction. Final findings 2,091 -> 2,090 (high 1,057 -> 1,056).
- Limit: a decision that cites a bylaw only by an amending act's issue number is not matched.

## plan-eu1: pilot of the review against EU law, E01-E08 (2026-12-23; dorian/claude-code)
- New sources: `hier/eu_refs_bylaws.py` (1,251 of 6,690 bylaws presumed in force cite an EU act, 482 appear to transpose or implement one), `hier/eu_fetch.py` (metadata and Croatian texts from the EU Publications Office, by CELEX), `hier/eu_text.py` (reader). Laws and bylaws together cite 2,587 EU acts.
- Pilot: 11 laws and 6 bylaws against 29 EU acts, reviewer Sonnet 5.6, adjudicator Opus 5.6, briefs `EU_BRIEF.md` / `EU_ADJ_BRIEF.md`. 118 findings; 83 high or medium ones rated sigurno/argument went to adjudication: 49 CONFIRMED (23 high, 25 medium, 1 low), 26 REJECTED, 8 UNSURE. All quotes pass the mechanical check (`eu_adjudication.py check`).
- Hostile re-test (`eu_hostile/`; Opus 5.6 as counsel for the state; random 8 high + 8 other confirmed): 10 SURVIVES, 6 WEAKENED (real, but worded too broadly or too severe), 0 FALLS. The bylaw review's test gave 20 of 43 clear. Two high findings (E08-09, E08-10) should be medium and E07-03 low; use the `fix` wording when quoting any tested finding.
- UNSURE rows wait for texts that were not in the cache: Regulation 2024/1157, judgments C-350/06, C-214/10, C-337/10, C-292/12, recitals of Directive 2023/2673, EEA and Swiss agreements, and forms that NN publishes only as images.
- Consolidated EU texts carry no recitals; `eu_fetch.py recitals` fetches the text as published for directives as well.
- Limits: EU court judgments were not read; a "missing" rule means it was not found in the local cache.
- Plan for the rest (`select_eu.py`): 188 batches of laws with directives, 101 of other bylaws, 165 of laws that only implement regulations.
- Cost: 73.5M subagent tokens for the pilot (9.2M a batch, 1.5M per confirmed finding) and 13.7M for the hostile test.

## plan-eu2: laws that transpose directives, E09-E189, and the EU report (2026-12-23; dorian/claude-code)
- Part 1 of the plan is complete: with the pilot, 193 laws and 140 bylaws against 484 EU acts in 189 batches. 1,879 raw findings, 1,036 adjudicated: 565 CONFIRMED, 429 REJECTED, 42 UNSURE. 11 confirmed ones repeat another finding, so 554 stand in 193 acts (118 high, 413 medium, 23 low).
- Second look (R01-R10): UNSURE rows went to a fresh adjudicator once the missing texts (judgments, recitals, English versions) had been fetched.
- Hostile test (H1-H22, Opus 5.6 as counsel for the state): every high finding and some medium ones, 180 in all: 134 SURVIVES, 46 WEAKENED, 0 FALLS. The report prints the narrower `fix` wording. The rest had one adjudicator only.
- `hier/report_eu.py` builds `final_eu_findings.json`, `eu_findings.csv`, `eu_stats.json` and `appendix_F_eu.md`; hand decisions (duplicates, severity) are in `hier/review/eu_final.json`. `hier/report_main.py` adds the EU section to REPORT.md.
- Translation trap: the Croatian version of an EU act can itself be wrong (Directive 2010/75 prints the cement-kiln dioxin limit in mg instead of ng; an error in Directive 2014/41 led to a rejected finding). Compare the English text before calling a wrong word or number a Croatian mistake.
- Not done: 101 batches of other bylaws citing EU law and 158 batches of laws that only implement regulations. A missing Croatian rule means it was not found in the cache up to NN 146/2026.
- Cost so far of the EU work, pilot included: review 765M, adjudication 413M, second look 42M, hostile test 151M tokens.
