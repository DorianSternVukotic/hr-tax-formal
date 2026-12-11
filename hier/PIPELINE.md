# How the data flows

This page shows, in diagrams, how a Narodne novine act becomes a finding in `hier/out/report/`. The diagrams use
the same colours throughout:

| Colour | Meaning |
|---|---|
| 🟥 red | outside sources (Narodne novine, EUR-Lex): only a designated `fetch-*` task touches them |
| 🟧 orange | the local cache (`data/`): read-only for everyone else, `NN_OFFLINE=1` |
| 🟦 blue | deterministic Python (stdlib only) in `ingest/`, `sweep/`, `hier/` |
| 🟨 yellow | built data: large, not in git, shipped in `corpora.zip` |
| 🟪 purple | LLM work: reviewer (Sonnet) and adjudicator (Opus) subagents |
| 🟩 green | what is committed to git: task board, review outputs, report |

Counts are from the 2026-12-11 snapshot (`tools/data_manifest.json` names the bundle tag).

## 1. End to end

```mermaid
flowchart TD
    classDef ext fill:#fde2e1,stroke:#c0392b,color:#7b1d14,stroke-width:2px
    classDef cache fill:#fdebd0,stroke:#e67e22,color:#7e4a0e,stroke-width:2px
    classDef code fill:#d6eaf8,stroke:#2e86c1,color:#154360
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef llm fill:#e8daef,stroke:#8e44ad,color:#4a235a,stroke-width:2px
    classDef git fill:#d5f5e3,stroke:#229954,color:#145a32,stroke-width:2px

    NN["Narodne novine<br/>narodne-novine.nn.hr"]:::ext
    EU["EUR-Lex SPARQL<br/>by CELEX only"]:::ext

    subgraph FETCH["fetch-* task (one process, 2-3 req/s)"]
        IDX["ingest/index.py<br/>issue listings"]:::code
        FB["ingest/fetch_bylaws.py<br/>bylaws, laws, USRH"]:::code
        NNPY["ingest/nn.py<br/>cached client"]:::code
        EUPY["hier/eurlex.py"]:::code
    end

    subgraph CACHE["nn-cache.zip  ->  data/"]
        RAW["data/raw/<br/>~47k responses: HTML + ELI JSON-LD"]:::cache
        INDEX["data/nn_index.jsonl<br/>~98k acts: eli + title"]:::cache
        EUC["data/eurlex/"]:::cache
    end

    NN --> IDX --> INDEX
    NN --> FB --> NNPY --> RAW
    INDEX --> FB
    EU --> EUPY --> EUC

    subgraph BUILD["consolidation and catalogues"]
        BA["sweep/build_all.py<br/>+ ingest/consolidate.py"]:::code
        CAT["hier/bylaw_catalog.py"]:::code
        BB["hier/bylaw_build.py"]:::code
        AUTH["hier/authorisations.py<br/>usrh.py, eu_refs.py, ..."]:::code
        CHK["hier/bylaw_checks.py<br/>H1-H6 mechanical checks"]:::code
    end

    subgraph CORP["corpora.zip"]
        LAWS["sweep/corpus/&lt;law&gt;/<br/>~990 consolidated laws"]:::built
        BYL["hier/out/bylaws.json<br/>~21.9k bylaw-type acts"]:::built
        BYC["hier/bylaw_corpus/&lt;eli&gt;/<br/>~2.9k consolidated bylaws"]:::built
        HOUT["hier/out/*.json<br/>authorisations, deadlines,<br/>candidates, USRH, EU refs"]:::built
    end

    RAW --> BA --> LAWS
    RAW --> CAT --> BYL
    BYL --> BB --> BYC
    RAW --> BB
    LAWS --> AUTH --> HOUT
    EUC --> AUTH
    BYL --> CHK --> HOUT
    LAWS --> CHK

    REV["Batch review pipeline<br/>(section 3)"]:::llm
    LAWS --> REV
    BYC --> REV
    BYL --> REV
    HOUT --> REV

    subgraph GIT["in git"]
        OUT["hier/review/lawgroup_out/<br/>lawgroup_adjudicate/"]:::git
        REP["hier/out/report/<br/>REPORT.md + appendices"]:::git
        ST["hier/review/STATUS.md"]:::git
    end
    REV --> OUT --> REP
    REP --> ST
```

Everything above the "in git" box can be rebuilt from `data/raw/`. Nothing reaches Narodne novine except the
`fetch-*` box.

## 2. Consolidating one law

A law is its base text (or the latest official pročišćeni tekst) plus every later amending act, applied as
instructions in the order they take effect. The result is a dated series of versions; every instruction is logged.

```mermaid
flowchart LR
    classDef cache fill:#fdebd0,stroke:#e67e22,color:#7e4a0e,stroke-width:2px
    classDef code fill:#d6eaf8,stroke:#2e86c1,color:#154360
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef ok fill:#d5f5e3,stroke:#229954,color:#145a32
    classDef warn fill:#fdebd0,stroke:#ca6f1e,color:#784212
    classDef bad fill:#fadbd8,stroke:#c0392b,color:#78281f

    BASE["base act or pročišćeni tekst<br/>data/raw"]:::cache
    AM["amending acts<br/>title index + ELI 'changed_by'"]:::cache
    PARSE["ingest/parse.py<br/>blocks, articles, instructions"]:::code
    EIF["entry_into_force()<br/>date per instruction,<br/>incl. 'osim članka N ...' exceptions"]:::code
    PATCH["patch_amending_acts()<br/>instructions that amend an<br/>amending act, not the law"]:::code
    APPLY["Consolidator.apply_one()<br/>OPS regex table:<br/>replace, insert, delete, renumber"]:::code

    BASE --> PARSE
    AM --> PARSE --> EIF --> PATCH --> APPLY

    APPLY --> S1["applied / widened / repaired"]:::ok
    APPLY --> S2["own / amending-act / ignored"]:::warn
    APPLY --> S3["failed / unparsed"]:::bad

    S1 --> VER["versions/&lt;date&gt;.json<br/>articles: num, heading,<br/>part, chapter, paras"]:::built
    S2 --> LOG["log.json<br/>one row per instruction"]:::built
    S3 --> LOG
    S3 --> SHAKY["hier/review/make_shaky.py<br/>law_&lt;slug&gt;_SHAKY.txt"]:::bad
    APPLY --> LOG
    VER --> SRC["sources.json, excluded.json"]:::built
```

Reviewers get the SHAKY list with every law and must rebuild those articles from the NN acts themselves. The
regression check is `NN_OFFLINE=1 python -I -X utf8 sweep/check_consolidation.py`.

## 3. One round of law-group batches

```mermaid
flowchart TD
    classDef code fill:#d6eaf8,stroke:#2e86c1,color:#154360
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef llm fill:#e8daef,stroke:#8e44ad,color:#4a235a,stroke-width:2px
    classDef git fill:#d5f5e3,stroke:#229954,color:#145a32,stroke-width:2px
    classDef board fill:#eaeded,stroke:#566573,color:#1c2833

    P["plan-r&lt;n&gt;<br/>select_lawgroup.py new TARGET 6"]:::code
    PB["lawgroup_batches.json<br/>lawgroup_bylaws.json"]:::git
    T["tasks/G&lt;nn&gt;.md<br/>open"]:::board
    P --> PB --> T

    subgraph BATCH["each batch G&lt;nn&gt; (one owner)"]
        C["task.py claim"]:::board
        MT["make_group_texts.py<br/>law once + its bylaws + SHAKY<br/>+ Ustav excerpt"]:::code
        LG["hier/review/lawgroup/G&lt;nn&gt;/<br/>(local only)"]:::built
        R["Reviewer, Sonnet<br/>LAWGROUP_BRIEF.md"]:::llm
        RO["lawgroup_out/G&lt;nn&gt;.json<br/>findings with verbatim quotes"]:::git
        MA["make_group_adjudication.py<br/>high + medium + lapse claims"]:::code
        J["J_G&lt;nn&gt;.json"]:::git
        A["Adjudicator, Opus<br/>ADJ_BRIEF.md, tries to refute"]:::llm
        AO["out_G&lt;nn&gt;.json<br/>confirmed / rejected / unsure"]:::git
        D["task.py done --tokens"]:::board
        C --> MT --> LG --> R --> RO
        RO -->|"task.py beat --add"| MA --> J --> A --> AO --> D
    end
    T --> C

    subgraph INT["integrate-r&lt;n&gt; (one owner)"]
        EV["eval_lawgroup.py<br/>token_usage.py"]:::code
        RT["report_tables.py<br/>report_main.py"]:::code
        REP["hier/out/report/<br/>STATUS.md round section"]:::git
        EV --> RT --> REP
    end
    D --> EV
```

The reviewer and the adjudicator are separate sessions and never see each other's notes (blind review, AGENTS.md
rule 8). Every quote in either output is checked by script against `nn.html(eli)` before it is written.

## 4. The task board

```mermaid
stateDiagram-v2
    classDef sOpen fill:#eaeded,stroke:#566573
    classDef sClaimed fill:#d6eaf8,stroke:#2e86c1
    classDef sDone fill:#d5f5e3,stroke:#229954
    classDef sBlocked fill:#fadbd8,stroke:#c0392b

    [*] --> open: task.py new
    open --> claimed: claim (first push wins)
    claimed --> claimed: beat --add (push partial results)
    claimed --> open: release
    claimed --> blocked: block with a question
    blocked --> claimed: claim
    claimed --> claimed: expired after 12 h, claim --takeover
    claimed --> done: done --tokens
    done --> [*]

    class open sOpen
    class claimed sClaimed
    class done sDone
    class blocked sBlocked
```

Every `task.py` command pulls with `--rebase --autostash` and pushes at once, so a claim is visible within seconds.
Only the session that claimed a task runs git; subagents only write files.

## 5. What lives where

```mermaid
flowchart LR
    classDef cache fill:#fdebd0,stroke:#e67e22,color:#7e4a0e,stroke-width:2px
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef git fill:#d5f5e3,stroke:#229954,color:#145a32,stroke-width:2px
    classDef local fill:#f2f3f4,stroke:#909497,color:#424949,stroke-dasharray: 4 3

    subgraph G["git (public repo)"]
        G1["code: ingest/ sweep/ hier/ tools/"]:::git
        G2["briefs, tasks/, review + adjudication JSON"]:::git
        G3["hier/out/report/, STATUS.md"]:::git
    end
    subgraph R["GitHub release (tools/get_data.py, SHA-256 checked)"]
        Z1["nn-cache.zip, ~0.75 GB together<br/>data/raw, nn_index.jsonl, data/eurlex"]:::cache
        Z2["corpora.zip<br/>sweep/corpus, hier/bylaw_corpus,<br/>corpus/, hier/out/*.json"]:::built
    end
    subgraph L["local only, never committed"]
        L1["hier/review/lawgroup/G&lt;nn&gt;/"]:::local
        L2["hier/review/scratch/&lt;batch&gt;/ helpers"]:::local
        L3["data/zakonhr/, fetch logs"]:::local
    end
    CL["your clone: data/, sweep/corpus/,<br/>hier/bylaw_corpus/, hier/out/*.json"]:::built
    G1 -->|"maintainer: make_data_bundle.py"| Z2
    Z1 -->|"get_data.py"| CL
    Z2 -->|"get_data.py"| CL
    CL --> L1
```

A change to the consolidation code (`ingest/consolidate.py`) only reaches other people's texts once the maintainer
rebuilds `corpora.zip`; until then everyone else reviews against the previous build.
