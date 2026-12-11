# Croatian bylaws against their laws

A research project that checks Croatian secondary legislation (pravilnici, uredbe, odluke published in Narodne
novine) against the laws that authorise them, the Ustav and EU law: rules with no legal basis, rules that
contradict their law, rules left behind after the law changed, binding rules published only on websites, and
bylaws that are dead letters.

- **Results:** [`hier/out/report/REPORT.md`](hier/out/report/REPORT.md) with the full lists in the same folder
  (`high_findings.md`, `appendix_A_bylaws.md`, `final_*_findings.json`).
- **Method and history:** [`hier/review/STATUS.md`](hier/review/STATUS.md); the reviewer and adjudicator briefs
  are in [`hier/review/`](hier/review/). The data flow, in diagrams: [`hier/PIPELINE.md`](hier/PIPELINE.md).
- **How findings are made:** a reviewer reads a group of bylaws against their law and reports conflicts with
  verbatim quotes; a separate adjudicator, on a stronger model, tries to refute each medium or high finding from
  the official texts and confirms, rejects or leaves it unsure. Every quote is checked by script against the
  published act.
- **Earlier parts of the project:** a drafting-fault sweep of the laws (`sweep/`), a Lean model of personal
  taxation and contributions (`lean/`, `findings/`), and the NN ingestion and consolidation code (`ingest/`).

## Read this before relying on anything here

This is research, not legal advice, and no finding has been reviewed by a court or the issuing body. The
consolidated texts are machine-built and marked `UNVERIFIED`; adjudicators work from the acts as published in
Narodne novine, but they can still miss an amendment or an authorisation elsewhere. Findings on EU-law questions
are marked unsure where the EU texts were not checked.

## Contributing

Read [`AGENTS.md`](AGENTS.md) first: it has the rules (no outreach to authorities, cache-only access to Narodne
novine, standard-library Python) and the task board in `tasks/`, where work is claimed before it starts. It
applies to people and to AI agents alike.

## Data

The laws and bylaws under review are a separate public download (0.75 GB, 6.4 GB unpacked): run
`python -I -X utf8 tools/get_data.py` in the repository root. It fetches the Narodne novine cache and the
consolidated texts built from it from this repository's release, checks them and unpacks them in place. Source:
Narodne novine (narodne-novine.nn.hr), official texts; EUR-Lex data (c) European Union.
