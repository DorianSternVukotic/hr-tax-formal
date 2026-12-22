# Kako podaci teku

Ova stranica u dijagramima pokazuje kako akt iz Narodnih novina postaje nalaz u `hier/out/report/`. Dijagrami svugdje
koriste iste boje:

| Boja | Značenje |
|---|---|
| 🟥 crvena | vanjski izvori (Narodne novine, EUR-Lex): dira ih samo određeni zadatak `fetch-*` |
| 🟧 narančasta | lokalna predmemorija (`data/`): svima ostalima samo za čitanje, `NN_OFFLINE=1` |
| 🟦 plava | deterministički Python (samo standardna biblioteka) u `ingest/`, `sweep/`, `hier/` |
| 🟨 žuta | izrađeni podaci: veliki, nisu u gitu, dolaze u `corpora.zip` |
| 🟪 ljubičasta | rad jezičnih modela: podagenti recenzent (Sonnet) i arbitar (Opus) |
| 🟩 zelena | ono što se sprema u git: ploča zadataka, rezultati recenzija, izvješće |

Brojke su iz snimke od 11. prosinca 2026. (oznaku paketa navodi `tools/data_manifest.json`).

## 1. Od početka do kraja

```mermaid
flowchart TD
    classDef ext fill:#fde2e1,stroke:#c0392b,color:#7b1d14,stroke-width:2px
    classDef cache fill:#fdebd0,stroke:#e67e22,color:#7e4a0e,stroke-width:2px
    classDef code fill:#d6eaf8,stroke:#2e86c1,color:#154360
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef llm fill:#e8daef,stroke:#8e44ad,color:#4a235a,stroke-width:2px
    classDef git fill:#d5f5e3,stroke:#229954,color:#145a32,stroke-width:2px

    NN["Narodne novine<br/>narodne-novine.nn.hr"]:::ext
    EU["Ured za publikacije EU-a<br/>samo prema broju CELEX"]:::ext

    subgraph FETCH["zadatak fetch-* (jedan proces, 2-3 zahtjeva u sekundi)"]
        IDX["ingest/index.py<br/>popisi po brojevima NN-a"]:::code
        FB["ingest/fetch_bylaws.py<br/>podzakonski propisi, zakoni, USRH"]:::code
        NNPY["ingest/nn.py<br/>klijent s predmemorijom"]:::code
        EUPY["hier/eurlex.py"]:::code
    end

    subgraph CACHE["nn-cache.zip  ->  data/"]
        RAW["data/raw/<br/>~47 tisuća odgovora: HTML + ELI JSON-LD"]:::cache
        INDEX["data/nn_index.jsonl<br/>~98 tisuća akata: eli + title"]:::cache
        EUC["data/eurlex/"]:::cache
    end

    NN --> IDX --> INDEX
    NN --> FB --> NNPY --> RAW
    INDEX --> FB
    EU --> EUPY --> EUC

    subgraph BUILD["pročišćeni tekstovi i katalozi"]
        BA["sweep/build_all.py<br/>+ ingest/consolidate.py"]:::code
        CAT["hier/bylaw_catalog.py"]:::code
        BB["hier/bylaw_build.py"]:::code
        AUTH["hier/authorisations.py<br/>usrh.py, eu_refs.py, ..."]:::code
        CHK["hier/bylaw_checks.py<br/>strojne provjere H1-H6"]:::code
    end

    subgraph CORP["corpora.zip"]
        LAWS["sweep/corpus/&lt;zakon&gt;/<br/>~990 pročišćenih zakona"]:::built
        BYL["hier/out/bylaws.json<br/>~21,9 tisuća podzakonskih akata"]:::built
        BYC["hier/bylaw_corpus/&lt;eli&gt;/<br/>~2,9 tisuća pročišćenih propisa"]:::built
        HOUT["hier/out/*.json<br/>ovlasti, rokovi,<br/>kandidati, USRH, upućivanja na EU"]:::built
    end

    RAW --> BA --> LAWS
    RAW --> CAT --> BYL
    BYL --> BB --> BYC
    RAW --> BB
    LAWS --> AUTH --> HOUT
    EUC --> AUTH
    BYL --> CHK --> HOUT
    LAWS --> CHK

    REV["Recenzija po paketima<br/>(odjeljak 3)"]:::llm
    LAWS --> REV
    BYC --> REV
    BYL --> REV
    HOUT --> REV

    subgraph GIT["u gitu"]
        OUT["hier/review/lawgroup_out/<br/>lawgroup_adjudicate/"]:::git
        REP["hier/out/report/<br/>REPORT.md + dodaci"]:::git
        ST["hier/review/STATUS.md"]:::git
    end
    REV --> OUT --> REP
    REP --> ST
```

Sve iznad okvira »u gitu« može se ponovno izraditi iz `data/raw/`. Do Narodnih novina dolazi samo okvir `fetch-*`.

## 2. Izrada pročišćenog teksta jednog zakona

Zakon je njegov osnovni tekst (ili zadnji službeni pročišćeni tekst) i svaka kasnija izmjena, primijenjena kao niz uputa
redom kojim stupaju na snagu. Rezultat je niz datiranih inačica, a svaka se uputa bilježi.

```mermaid
flowchart LR
    classDef cache fill:#fdebd0,stroke:#e67e22,color:#7e4a0e,stroke-width:2px
    classDef code fill:#d6eaf8,stroke:#2e86c1,color:#154360
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef ok fill:#d5f5e3,stroke:#229954,color:#145a32
    classDef warn fill:#fdebd0,stroke:#ca6f1e,color:#784212
    classDef bad fill:#fadbd8,stroke:#c0392b,color:#78281f

    BASE["osnovni akt ili pročišćeni tekst<br/>data/raw"]:::cache
    AM["izmjene i dopune<br/>kazalo naslova + ELI 'changed_by'"]:::cache
    PARSE["ingest/parse.py<br/>blokovi, članci, upute"]:::code
    EIF["entry_into_force()<br/>datum za svaku uputu,<br/>uklj. iznimke 'osim članka N ...'"]:::code
    PATCH["patch_amending_acts()<br/>upute koje mijenjaju<br/>izmjenu, a ne zakon"]:::code
    APPLY["Consolidator.apply_one()<br/>tablica izraza OPS:<br/>zamjena, umetanje, brisanje, prenumeriranje"]:::code

    BASE --> PARSE
    AM --> PARSE --> EIF --> PATCH --> APPLY

    APPLY --> S1["applied / widened / repaired"]:::ok
    APPLY --> S2["own / amending-act / ignored"]:::warn
    APPLY --> S3["failed / unparsed"]:::bad

    S1 --> VER["versions/&lt;datum&gt;.json<br/>članci: num, heading,<br/>part, chapter, paras"]:::built
    S2 --> LOG["log.json<br/>jedan redak po uputi"]:::built
    S3 --> LOG
    S3 --> SHAKY["hier/review/make_shaky.py<br/>law_&lt;slug&gt;_SHAKY.txt"]:::bad
    APPLY --> LOG
    VER --> SRC["sources.json, excluded.json"]:::built
```

Recenzenti uz svaki zakon dobivaju popis SHAKY i te članke moraju sami rekonstruirati iz akata NN-a. Regresijska provjera:
`NN_OFFLINE=1 python -I -X utf8 sweep/check_consolidation.py`.

## 3. Jedan krug paketa po zakonu

```mermaid
flowchart TD
    classDef code fill:#d6eaf8,stroke:#2e86c1,color:#154360
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef llm fill:#e8daef,stroke:#8e44ad,color:#4a235a,stroke-width:2px
    classDef git fill:#d5f5e3,stroke:#229954,color:#145a32,stroke-width:2px
    classDef board fill:#eaeded,stroke:#566573,color:#1c2833

    P["plan-r&lt;n&gt;<br/>select_lawgroup.py new CILJ 6"]:::code
    PB["lawgroup_batches.json<br/>lawgroup_bylaws.json"]:::git
    T["tasks/G&lt;nn&gt;.md<br/>open"]:::board
    P --> PB --> T

    subgraph BATCH["svaki paket G&lt;nn&gt; (jedan vlasnik)"]
        C["task.py claim"]:::board
        MT["make_group_texts.py<br/>zakon jednom + njegovi propisi + SHAKY<br/>+ izvadak iz Ustava"]:::code
        LG["hier/review/lawgroup/G&lt;nn&gt;/<br/>(samo lokalno)"]:::built
        R["Recenzent, Sonnet<br/>LAWGROUP_BRIEF.md"]:::llm
        RO["lawgroup_out/G&lt;nn&gt;.json<br/>nalazi s doslovnim citatima"]:::git
        MA["make_group_adjudication.py<br/>high + medium + tvrdnje o prestanku"]:::code
        J["J_G&lt;nn&gt;.json"]:::git
        A["Arbitar, Opus<br/>ADJ_BRIEF.md, nastoji opovrgnuti"]:::llm
        AO["out_G&lt;nn&gt;.json<br/>confirmed / rejected / unsure"]:::git
        D["task.py done --tokens"]:::board
        C --> MT --> LG --> R --> RO
        RO -->|"task.py beat --add"| MA --> J --> A --> AO --> D
    end
    T --> C

    subgraph INT["integrate-r&lt;n&gt; (jedan vlasnik)"]
        EV["eval_lawgroup.py<br/>token_usage.py"]:::code
        RT["report_tables.py<br/>report_main.py"]:::code
        REP["hier/out/report/<br/>odjeljak kruga u STATUS.md"]:::git
        EV --> RT --> REP
    end
    D --> EV
```

Recenzent i arbitar zasebne su sesije i nikad ne vide bilješke onog drugog (slijepa recenzija, pravilo 8 u AGENTS.md).
Svaki citat u oba rezultata prije upisivanja skripta provjerava prema `nn.html(eli)`.

## 4. Ploča zadataka

```mermaid
stateDiagram-v2
    classDef sOpen fill:#eaeded,stroke:#566573
    classDef sClaimed fill:#d6eaf8,stroke:#2e86c1
    classDef sDone fill:#d5f5e3,stroke:#229954
    classDef sBlocked fill:#fadbd8,stroke:#c0392b

    [*] --> open: task.py new
    open --> claimed: claim (dobiva prvi push)
    claimed --> claimed: beat --add (šalje djelomične rezultate)
    claimed --> open: release
    claimed --> blocked: block uz pitanje
    blocked --> claimed: claim
    claimed --> claimed: isteklo nakon 12 h, claim --takeover
    claimed --> done: done --tokens
    done --> [*]

    class open sOpen
    class claimed sClaimed
    class done sDone
    class blocked sBlocked
```

Svaka naredba `task.py` povlači s `--rebase --autostash` i odmah šalje, pa je preuzimanje vidljivo za nekoliko sekundi.
Git pokreće samo sesija koja je preuzela zadatak; podagenti samo pišu datoteke.

## 5. Što gdje stoji

```mermaid
flowchart LR
    classDef cache fill:#fdebd0,stroke:#e67e22,color:#7e4a0e,stroke-width:2px
    classDef built fill:#fcf3cf,stroke:#d4ac0d,color:#6e5a06
    classDef git fill:#d5f5e3,stroke:#229954,color:#145a32,stroke-width:2px
    classDef local fill:#f2f3f4,stroke:#909497,color:#424949,stroke-dasharray: 4 3

    subgraph G["git (javni repozitorij)"]
        G1["kod: ingest/ sweep/ hier/ tools/"]:::git
        G2["upute, tasks/, JSON recenzenata i arbitara"]:::git
        G3["hier/out/report/, STATUS.md"]:::git
    end
    subgraph R["izdanje na GitHubu (tools/get_data.py, provjera SHA-256)"]
        Z1["nn-cache.zip, zajedno ~0,75 GB<br/>data/raw, nn_index.jsonl, data/eurlex"]:::cache
        Z2["corpora.zip<br/>sweep/corpus, hier/bylaw_corpus,<br/>corpus/, hier/out/*.json"]:::built
    end
    subgraph L["samo lokalno, nikad u gitu"]
        L1["hier/review/lawgroup/G&lt;nn&gt;/"]:::local
        L2["hier/review/scratch/&lt;paket&gt;/ pomoćne skripte"]:::local
        L3["data/zakonhr/, zapisi preuzimanja"]:::local
    end
    CL["vaš klon: data/, sweep/corpus/,<br/>hier/bylaw_corpus/, hier/out/*.json"]:::built
    G1 -->|"voditelj: make_data_bundle.py"| Z2
    Z1 -->|"get_data.py"| CL
    Z2 -->|"get_data.py"| CL
    CL --> L1
```

Izmjena koda za pročišćavanje (`ingest/consolidate.py`) do tuđih tekstova dolazi tek kad voditelj projekta ponovno izradi
`corpora.zip`; dotad svi ostali recenziraju prema prethodnoj izradi.
