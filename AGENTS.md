# Rad u ovom repozitoriju (ljudi i AI agenti)

Ova je datoteka jedini skup uputa za sve koji ovdje rade: ljude, Claude Code, Codex, Gemini CLI, Cursor i svakog drugog
agenta. `CLAUDE.md` i `GEMINI.md` samo upućuju ovamo. Pročitajte je cijelu prije prve izmjene.

Projekt **Pregled hrvatskog zakonodavstva** provjerava podzakonske propise (pravilnike, uredbe, odluke) prema zakonima
na temelju kojih su doneseni, prema Ustavu i prema pravu EU-a. Rezultati su u `hier/out/report/`, a povijest svakog
kruga u `hier/review/STATUS.md`. Ovo je istraživanje, a ne pravni savjet: pročišćeni tekstovi s oznakom `UNVERIFIED`
izrađeni su strojno i mogu biti pogrešni.

**Jezik.** Upute su na hrvatskom. Nalazi, obrazloženja u JSON datotekama, izvješća i poruke programa ostaju na
engleskom, da se slažu s dosadašnjima. Nazivi datoteka, naredbe, ključevi JSON-a i njihove vrijednosti (`CONFIRMED`,
`high`, `sigurno`...) ne prevode se: skripte ih čitaju.

## 1. Pravila (obvezuju svaku osobu i svakog agenta)

1. **Samo istraživanje, bez obraćanja drugima.** O nalazima se ne obraćajte nijednom tijelu vlasti ni vanjskoj strani:
   ministarstvima, Poreznoj upravi, Vladi, Saboru, Narodnim novinama, e-Savjetovanjima, sudovima, regulatorima ni
   medijima. Bez e-poruka, komentara, savjetovanja, prijava (issues) ili pull requestova drugdje. O svakom obraćanju
   odlučuje isključivo voditelj projekta.
2. **Objavljujte samo kroz ovaj repozitorij**, i samo ono što `.gitignore` propušta. Nikad `git add -f` za zanemarenu
   datoteku. Bez gistova, objava, pasteova i prijenosa projektnog materijala drugamo.
3. **Narodne novine: samo predmemorija.** Postavite `NN_OFFLINE=1`. S narodne-novine.nn.hr preuzima samo jedan za to
   određen izvršitelj (zadatak `fetch-*`, jedan proces, 2-3 zahtjeva u sekundi). Nedostaje li akt, otvorite zadatak
   `fetch-*`.
4. **Sudovi.** Ne pretražujte automatski odluke.sudovi.hr ni bilo koju stranicu čiji robots.txt to zabranjuje. U onome
   što ovdje spremate nikad ne imenujte tvrtke ni privatne osobe iz sudskih odluka.
5. **Pravo EU-a: samo predmemorija.** Metapodatke i tekstove preuzima samo zadatak `fetch-eu-*` skriptom `hier/eu_fetch.py`
   (Ured za publikacije EU-a, samo prema broju CELEX, jedan proces, najviše jedan akt u sekundi). Svi ostali čitaju
   `hier/eu_text.py`. Odredbe prava EU-a ne navodite po sjećanju kao da su provjerene.
6. **Citati:** svaki citat pravnog teksta prije upisivanja skripta doslovno provjerava prema aktu NN-a u predmemoriji.
   Napišite što niste mogli provjeriti.
7. **Python:** samo standardna biblioteka, pokretanje s `python -I -X utf8 script.py`. Skripte pišite kao datoteke, a ne
   kao heredoc u ljusci (heredoc kvari obrnute kose crte). Bez novih ovisnosti i bez izmjena varijable PATH.
8. **Slijepa recenzija:** recenzent ne otvara druge recenzije, odluke arbitara, `hier/out/report/` ni `hier/gold/`;
   arbitar ne otvara druge odluke arbitara. Tako rezultati ostaju neovisni.
9. **Red u gitu:** bez tajni; commit s GitHubovom noreply adresom; nikad force-push, prepravljanje povijesti ni brisanje
   tuđeg rada.
10. Niste li sigurni je li nešto dopušteno, nemojte to učiniti: zadatak označite s `task.py block` i upišite pitanje.

## Prvi put u ovom repozitoriju

1. Prihvatite pozivnicu na GitHubu (pravo pisanja), klonirajte i radite u korijenskoj mapi repozitorija.
2. `git config user.email <vaša GitHub noreply adresa>` i `git config task.owner "<vi>/<agent>"`.
3. `python -I -X utf8 tools/get_data.py` (preuzima 0,75 GB, na disku 6,4 GB).
4. `python -I -X utf8 tools/task.py list`, izaberite zadatak, preuzmite ga (`claim`) pa pročitajte upute koje traži.

Repozitorij se do 22. prosinca 2026. zvao `hr-tax-formal`. Stare adrese GitHub preusmjerava, a postojeći klon možete
prebaciti s `git remote set-url origin https://github.com/DorianSternVukotic/pregled-hrvatskog-zakonodavstva.git`.

## 2. Usklađivanje: najprije preuzmite zadatak, zatim redovito šaljite rad

Ploča zadataka su datoteke `tasks/<ID>.md`, po jedna za svaki zadatak, a vodi ih `tools/task.py`. Svaka naredba najprije
povuče promjene (pull) i odmah pošalje svoje (push), pa svi vide preuzimanje u roku od nekoliko sekundi.

```
git config task.owner "<osoba>/<agent>"      # jednom po klonu, npr. alice/claude-code, bob/codex
python -I -X utf8 tools/task.py list         # otvoreni i preuzeti zadaci
python -I -X utf8 tools/task.py claim G44    # počnite TEK kad ispiše "CLAIMED G44"
python -I -X utf8 tools/task.py beat G44 "review done: 14 findings, 9 to adjudicate" --add hier/review/lawgroup_out/G44.json
python -I -X utf8 tools/task.py done G44 "6 confirmed, 3 rejected" --add <izlazne datoteke> --tokens 2.1M
python -I -X utf8 tools/task.py release G44 "zašto"      # odustajete: zadatak je opet otvoren
python -I -X utf8 tools/task.py block G44 "što je potrebno"
python -I -X utf8 tools/task.py note G44 "napomena"      # bilo tko, na bilo kojem zadatku
python -I -X utf8 tools/task.py new fix-zkp-409a --title "..." --body "opseg, ulazi, kad je gotovo"   # prijedlog posla
```

- **Preuzmite zadatak prije početka** svega što traje dulje od nekoliko minuta ili piše datoteke koje drugi čitaju. Ako
  `claim` javi da je zadatak zauzet ili ispiše `LOST RACE`, netko je bio brži: izaberite drugi zadatak. Dva istodobna
  preuzimanja ne mogu oba uspjeti; alat onoga tko izgubi odbacuje njegovo preuzimanje i ne dira mu datoteke.
- **Šaljite rad u hodu.** Na svakoj prekretnici pokrenite `beat` s `--add` za datoteke koje ste izradili, da djelomični
  rezultati budu sigurni i vidljivi. Javite se barem svaka 3 sata rada i prije nego što završite za taj dan.
- **Preuzimanje istječe** 12 sati nakon zadnjeg `beat` (`--hours N` uz `claim` ili `beat` za dulje korake). Tada zadatak
  može preuzeti netko drugi s `claim --takeover`, što se bilježi. Vratite li se vlastitom isteklom zadatku, preuzmite ga
  ponovno.
- **Jedan po jedan zadatak** po vlasniku. Iznimka je voditelj koji usporedno vodi više paketa: najprije preuzme sve,
  zatim pokrene izvršitelje.
- **Git pokreće samo glavna sesija.** Podagenti i izvršitelji pišu datoteke, a sprema ih kroz `task.py` sesija koja je
  preuzela zadatak. Tako s jednog računala ide malo pushova, i to redom.
- **Ne mijenjajte zadatke koji nisu vaši**, osim naredbom `note`. Našli ste problem u tuđem rezultatu? Dodajte `note` na
  njegov zadatak ili otvorite zadatak `fix-*`; ne mijenjajte tuđe datoteke.
- **Oznake zadataka:** `G<nn>` za paket propisa istog zakona, `E<nn>` za paket prema pravu EU-a (recenzija i odluka arbitra
  zajedno); inače prefiks i kratko ime: `plan-r<n>`, `integrate-r<n>`, `fix-*`, `infra-*`, `fetch-*`, `data-*`, `docs-*`.
- **Bez mreže ili push ne uspijeva?** Ne počinjite posao koji niste preuzeli. Zadatak koji već držite smijete nastaviti.

## 3. Obrada paketa

**Planiranje (zadatak `plan-r<n>`, jedan vlasnik).** Izaberite sljedeće pakete i izradite im zadatke u jednom pushu:

```
NN_OFFLINE=1 python -I -X utf8 hier/review/select_lawgroup.py new 60 6
python -I -X utf8 tools/task.py new G44 G45 G46 --title "law-group batch" \
    --add hier/review/lawgroup_batches.json hier/review/lawgroup_bylaws.json
```

Ako `new` javi sukob, netko je istodobno birao pakete: pokrenite
`git checkout -- hier/review/lawgroup_batches.json hier/review/lawgroup_bylaws.json` pa planirajte ponovno.
Kad `new` više ništa ne izabere (svim preostalim zakonima ostalo je manje od 3 propisa), planirajte s
`select_lawgroup.py pack 60 3 5`: dvije ili tri male skupine po paketu, najviše 5 propisa.

**Svaki paket `G<nn>` (jedan vlasnik):**

1. `task.py claim G44`
2. `NN_OFFLINE=1 python -I -X utf8 hier/review/make_group_texts.py G44` izrađuje `hier/review/lawgroup/G44/` (samo
   lokalno; potrebni su podaci, odjeljak 5), uključujući `law_<slug>_SHAKY.txt`.
3. Recenzent (tekst zadatka u `hier/review/PROMPTS.md`) piše `hier/review/lawgroup_out/G44.json`.
   Zatim `task.py beat G44 "review: ..." --add hier/review/lawgroup_out/G44.json`.
4. `python -I -X utf8 hier/review/make_group_adjudication.py G44` piše `lawgroup_adjudicate/J_G44.json`.
5. Arbitar, zasebna sesija na najjačem modelu, piše `lawgroup_adjudicate/out_G44.json`. Provjerite da ima točno jedan
   redak za svaki ključ iz `J_G44.json`.
6. `task.py done G44 "C confirmed, R rejected, U unsure" --add hier/review/lawgroup_adjudicate/J_G44.json
   hier/review/lawgroup_adjudicate/out_G44.json --tokens <ukupno za recenziju i arbitra>`

**Objedinjavanje (zadatak `integrate-r<n>`, jedan vlasnik, kad su svi paketi kruga gotovi).** Samo taj vlasnik ponovno
izrađuje i sprema `hier/out/report/`, `hier/review/lawgroup_eval*.json` i `hier/out/token_usage.json`:

```
python -I -X utf8 hier/token_usage.py
python -I -X utf8 hier/review/eval_lawgroup.py G16-G<zadnji>
python -I -X utf8 hier/review/eval_lawgroup.py G01-G15
python -I -X utf8 hier/report_tables.py
python -I -X utf8 hier/report_main.py
python -I -X utf8 hier/review/scratch/build_all_findings.py
```

Zatim u istom pushu dodajte kratak odjeljak o krugu u `hier/review/STATUS.md` (što se promijenilo, brojke, trošak).
`hier/token_usage.py` čita zapise Claude Codea s računala voditelja projekta, pa zbrojevi tokena s drugih računala dolaze
iz polja `tokens:` koje upisuje `task.py done`.

## 4. Napomene po agentu

- **Claude Code:** recenzente i arbitre pokrećite kao podagente u pozadini, recenzenta na modelu Sonnet, arbitra na
  modelu Opus, s opisima iz `PROMPTS.md`. `task.py` pokreće samo nadređena sesija. Za `--tokens` zbrojite tokene
  podagenata.
- **Codex, Gemini CLI, Cursor i drugi:** svaki korak pokrenite kao novu sesiju s tekstom zadatka iz `PROMPTS.md`; nikad
  isti paket ne recenzirajte i ne presuđujte u istoj sesiji. Model navedite u oznaci vlasnika (`bob/codex-<model>`), a
  tokene prijavite ako ih vaš alat prikazuje.
- **Svi:** držite se datoteka svojeg paketa. Pročitajte upute (`LAWGROUP_BRIEF.md`, `ADJ_BRIEF.md`, `BRIEF.md`); u njima
  su pravna metoda, ljestvica ozbiljnosti i pouke iz ranijih krugova.

## 5. Što je u gitu i gdje su podaci

U gitu: kod, upute, ploča zadataka, rezultati recenzenata i arbitara, izvješća. Sami tekstovi zbog veličine nisu u gitu,
nego se javno preuzimaju:

```
python -I -X utf8 tools/get_data.py      # oba paketa, provjera SHA-256, raspakiravanje na mjesto
```

- `nn-cache.zip`: `data/raw/` (svaki akt Narodnih novina i njegovi ELI metapodaci kako su preuzeti),
  `data/nn_index.jsonl` (kazalo objava u NN-u), `data/eurlex/` (metapodaci i hrvatski tekstovi akata EU-a na
  koje se pozivaju hrvatski propisi).
- `corpora.zip`: ono što je izrađeno iz predmemorije: pročišćeni zakoni `sweep/corpus/<zakon>/`, pročišćeni podzakonski
  propisi `hier/bylaw_corpus/<eli>/`, porezni korpus `corpus/` i katalozi u `hier/out/*.json` (propisi, ovlasti, što je
  na snazi).

Akti se čitaju kroz `ingest/nn.py` (`nn.html(eli)`); za svaki paket `make_group_texts.py` kopira potrebne tekstove u
`hier/review/lawgroup/<paket>/`. Podatkovni paketi snimka su stanja (oznaka i zadnji obuhvaćeni broj su u
`tools/data_manifest.json`); voditelj projekta osvježava ih s `tools/make_data_bundle.py` nakon zadatka `fetch-*`. Nikad
ne spremajte podatke u git; `.gitignore` ih drži izvan njega. Izvor: Narodne novine (narodne-novine.nn.hr), službeni
tekstovi; podaci EUR-Lexa (c) Europska unija. Kopije tekstova sa zakon.hr i sudski materijal ne dijele se.

## 6. Dogovori za git

- Svi rade na grani `main` u malim commitovima; `task.py` prije svakog pusha povlači s `--rebase --autostash`.
- Commitove ploče piše `task.py`. Ostali commitovi: `<oznaka zadatka>: <što je promijenjeno>`.
- Sukob izvan mape `tasks/`: riješite ga ručno, zadržite rad obiju strana i dodajte `note` na zadatak drugog vlasnika.
- Završetke redaka ujednačava `.gitattributes`; datoteke pišite u kodiranju UTF-8.
