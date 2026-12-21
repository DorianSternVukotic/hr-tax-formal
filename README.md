# Croatian bylaws against their laws

Croatian ministries, the Government and public bodies issue thousands of bylaws (pravilnici, uredbe, odluke,
naredbe) under the authority of a law. A bylaw may only flesh out what its law allows. This project read 2,738 of
the bylaws published in Narodne novine against the laws that authorise them, the Ustav and EU law, and lists the
places it found where a bylaw goes further than its law, contradicts it, or was left behind when the law changed.

*Ukratko na hrvatskom: [niže](#ukratko).*

## Results in numbers

| | |
|---|---|
| Bylaws read | 2,738 |
| Bylaws with at least one confirmed defect | 1,439 |
| Confirmed defects (findings) | 2,588 |
| of which high severity | 1,126, in 806 bylaws |
| The bylaw goes beyond what the law authorises (ultra vires) | 1,087 |
| The bylaw contradicts the law (contra legem) | 885 |
| The bylaw leaves binding rules to documents published only on a website (the Ustav, čl. 90, requires publication) | 150 |
| Other (missing required content, procedure, remedies, sub-delegation, EU law, retroactivity...) | 466 |

**These shares do not describe all Croatian bylaws.** About 6,700 base bylaws appear to be in force; the ones read
were mostly taken in order of risk, so "half of the bylaws read have a defect" must not be turned into "half of all
bylaws". The list is not complete either: the reviewers miss defects, also in the bylaws they read.

**High severity** means the bylaw limits a right, imposes a duty, fee or sanction, or removes a legal remedy
without a basis in law, or applies retroactively to someone's detriment.

## Where to look

- [`hier/out/report/high_findings.md`](hier/out/report/high_findings.md): every high-severity finding, one line
  each, with a link to the bylaw in Narodne novine.
- [`hier/out/report/all_findings.csv`](hier/out/report/all_findings.csv): all 2,588 findings in one table, for
  a spreadsheet.
- [`hier/out/report/appendix_A_bylaws.md`](hier/out/report/appendix_A_bylaws.md): each finding in full: the
  provision, the exact words of the bylaw and of the law, and the reasoning.
- [`hier/out/report/REPORT.md`](hier/out/report/REPORT.md): the report: what was checked, the main results,
  Constitutional Court cases, method, limits and cost.

## How to check a finding yourself

1. Take its key (e.g. `G102-09`) from either list and search for it in `appendix_A_bylaws.md`.
2. There you find the bylaw's provision and its words (»...«), the law's provision and its words, and why they
   conflict. Every quote was compared by script with the text published in Narodne novine.
3. Open the bylaw through its link (`https://narodne-novine.nn.hr/eli/sluzbeni/<year>/<issue>/<number>`) and the
   law it rests on, and read the provisions side by side. The reasoning names the amending acts that were
   checked.

## How the findings were made

The reading was done by language models (Anthropic's Claude) working from the official texts in Narodne novine:

- A **reviewer** read each bylaw together with the articles of its law (and every act amending them), the Ustav
  and, where relevant, EU law, and reported each conflict with verbatim quotes, a category, a severity and a
  confidence.
- A separate **adjudicator**, on a stronger model and told to refute the finding, re-read the texts and
  confirmed, rejected or left it unsure. Only confirmed findings are counted. (In the first 40-bylaw pilot,
  findings below high severity that two independent reviewers both reported were counted without adjudication.)
- **Scripts** checked every quote against the published text, dropped findings on bylaws later found to be
  repealed, and matched findings against the Constitutional Court decisions published in Narodne novine.
- **Checks of the checks:** 30 confirmed findings of the second round, drawn at random, went to a fresh
  adjudicator who did not see the first verdict; 26 were confirmed again (87%, including all 5 high-severity
  ones). The third and main round, which gave 2,090 of the 2,588 findings, has had only a small blind check: 11
  verdicts, of which 8 came out the same, and two confirmed findings were rejected the second time. Expect some of
  the findings listed here to be wrong. The step-by-step history, including what was tried and dropped, is in [`hier/review/STATUS.md`](hier/review/STATUS.md); the instructions given to
  reviewers and adjudicators are the `*_BRIEF.md` files in [`hier/review/`](hier/review/).

## Read this before relying on anything here

- This is research, not legal advice. A confirmed finding is a well-founded legal argument with exact quotes,
  not a court ruling, and no finding has been reviewed by a court or by the body that issued the bylaw.
- The models worked from the published texts only: no legislative history, no ministry practice, no
  unpublished acts. They can miss an amendment or an authorisation elsewhere in the law. Confidence is marked
  on each finding: *sigurno* (the text shows it), *argument* (a serious legal argument), *pitanje* (an open
  question).
- Not covered: acts published outside Narodne novine (municipal acts, many agency rules), and court practice
  other than the Constitutional Court.
- The full list of limits is in the report's [Limits](hier/out/report/REPORT.md#limits) section.

## Corrections

To report an error, open an issue with the form **Report an error in a finding** (*Issues → New issue*). Each
report is checked against the published texts and the outcome is recorded here. Corrections so far:

- [`hier/review/court_annulled.json`](hier/review/court_annulled.json): findings dropped because the
  Constitutional Court had already annulled the provision (1 so far).
- Findings on bylaws that turned out to be repealed or lapsed are dropped automatically (see `REPORT.md`).

## Ukratko

Projekt provjerava podzakonske propise (pravilnike, uredbe, odluke, naredbe) objavljene u Narodnim novinama:
imaju li uporište u zakonu na temelju kojeg su doneseni, jesu li u skladu s njim, s Ustavom i s pravom
Europske unije. Pročitano je 2.738 propisa, od oko 6.700 koji su prema našem popisu na snazi, i to uglavnom
redom prema riziku, pa se udjeli ne smiju prenositi na sve propise. U 1.439 pročitanih potvrđen je barem jedan nedostatak, ukupno 2.588
nalaza, od toga 1.126 ozbiljnih: propis bez zakonske osnove ograničava pravo, nameće obvezu, naknadu ili
sankciju, uskraćuje pravni lijek ili djeluje unatrag na štetu građana.

Nalaze su izradili jezični modeli (Claude) čitajući službene tekstove. Svaki nalaz zasebno je provjerio drugi
model kojem je zadatak bio nalaz opovrgnuti (osim dijela manje ozbiljnih nalaza iz početnog pilota, koje su
neovisno prijavila dva modela), a svaki citat skripta je usporedila s tekstom objavljenim u Narodnim novinama. Ovo nije pravni savjet ni sudska odluka: nalaz je utemeljen pravni argument s doslovnim
citatima i može biti pogrešan.

- Svi ozbiljni nalazi: [`high_findings.md`](hier/out/report/high_findings.md); svi nalazi u tablici:
  [`all_findings.csv`](hier/out/report/all_findings.csv); obrazloženja i citati:
  [`appendix_A_bylaws.md`](hier/out/report/appendix_A_bylaws.md) (potražite oznaku nalaza, npr. `G102-09`).
- Grešku možete prijaviti obrascem **Report an error in a finding** (*Issues → New issue*); obrazac je
  dvojezičan.

## What else is in this repository

| Folder | Contents |
|---|---|
| `hier/` | This review: code, catalogue of bylaws, review and adjudication records (`hier/review/`), results (`hier/out/report/`) |
| `ingest/` | Download of Narodne novine and consolidation of laws from the base act and its amendments |
| `tools/` | Data download, full-text search of the cached texts, the task board |
| `tasks/` | The task board: who worked on what |
| `sweep/` | An earlier sweep of the laws for drafting faults |
| `lean/`, `model/`, `oracles/`, `findings/` | An earlier part of the project: a formal model of Croatian personal taxation and contributions, and its report |

## Data

The laws and bylaws under review are a separate public download (0.75 GB, 6.4 GB unpacked): run
`python -I -X utf8 tools/get_data.py` in the repository root. It fetches the Narodne novine cache and the
consolidated texts built from it from this repository's release, checks them and unpacks them in place. Source:
Narodne novine (narodne-novine.nn.hr), official texts; EUR-Lex data (© European Union).

## Contributing

Read [`AGENTS.md`](AGENTS.md) first: it has the rules (no outreach to authorities, cache-only access to Narodne
novine, standard-library Python) and the task board in `tasks/`, where work is claimed before it starts. It
applies to people and to AI agents alike.

## License

Code: MIT ([`LICENSE`](LICENSE)). Reports, findings and data: CC BY 4.0 ([`LICENSE-CONTENT.md`](LICENSE-CONTENT.md)).
The texts of Narodne novine and EUR-Lex keep their own terms.
