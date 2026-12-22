# Vodič za recenzente: kandidati za greške u izradi hrvatskih zakona

Recenzirate kandidate koje su izdvojili automatski detektori pokrenuti nad svakim hrvatskim zakonom na snazi (tekstovi iz
Narodnih novina, NN). Za svakog kandidata odlučite je li to **stvarna greška u objavljenom tekstu** ili **artefakt našeg
postupka** (raščlanjivanje / pročišćavanje / logika detektora).

Radna mapa: korijen repozitorija. Python pokrećite kao `python -I -X utf8 …` (Git Bash). **Bez pristupa mreži**: koristite
samo niže navedene alate, koji čitaju lokalnu predmemoriju. Ne mijenjajte nijednu datoteku osim vlastite datoteke (ili
datoteka) s odlukama.

## Ulazi

`sweep/review/batch_NNN.json` je popis stavki. Zajednička polja: `cid`, `kind`, `review_category`, `law` (naslov), `slug`,
`notes`.

* **REF** (upućivanje na jedinicu koja ne postoji): `reference` (navedene riječi), `problem`, `status` (dangling =
  jedinice nema; deleted = jedinica postoji kao "Brisan."; misplaced = pogrešna riječ za razinu), `citing_paragraph`,
  `published_in` (ELI akta NN-a čiji tekst doslovno sadrži upućivanje), `target_law`, `target_article_then` (ciljni članak
  u našoj pročišćenoj inačici na zadnji provjereni datum), `dates` [prvi, zadnji datum na koji problem postoji],
  `unit_last_existed` (datum zadnje inačice u kojoj je navedena jedinica postojala; null = nikad u našim podacima),
  `target_article_change_log` (svaka uputa iz izmjena koju smo primijenili na taj članak, sa statusom),
  `target_law_sources` (ELI osnovnog akta i njegovih izmjena), `citing_text_in_force_today`.
* **F3** (uputa iz izmjene koja se ne može provesti): `instruction`, `why`, `locator`, `article_before` (članak kakav smo
  imali neposredno prije), `article_change_log`, `law_sources`, `target_in_published_acts`.
* **CIT** (navod službenog lista "(»Narodne novine«, br. …)"): `type`, `cited`, `context`, `issues`, `issue_titles`
  (naslovi svih akata u tom broju NN-a), `cited_law_publications` (ELI akata navedenog zakona).
* **F4 / F5 / META / STALE**: polja `evidence` / `context`.

## Alati (samo predmemorija)

```
python -I -X utf8 sweep/show.py <eli> --grep "text" [--context 2]   # blokovi akta koji sadrže tekst
python -I -X utf8 sweep/show.py <eli> --art 19                       # jedan članak akta kako je objavljen
python -I -X utf8 sweep/show.py <eli>                                # cijeli akt, numerirani blokovi
python -I -X utf8 sweep/show.py --law <slug> --date 2026-12-03 --art 19   # naš pročišćeni članak na određeni datum
grep '"eli": "2013/' data/nn_index.jsonl | grep '"2013/168/' # naslovi u jednom broju (kazalo: jedan JSON po aktu)
```
ELI = godina/broj/redni broj akta, npr. `2016/115/2525` = NN 115/2016, akt 2525. Osnovni zakoni i izmjene su u
`target_law_sources` / `law_sources`.

## Kako prosuditi

Prosuđujte prema **objavljenom tekstu NN-a**, a ne prema našem pročišćenom tekstu; on vam je samo putokaz. Tipični
artefakti:
* raščlanjivanje je propustilo jedinicu: stavci koji nisu označeni s "(1)", "(2)", nego su pisani kao obični odlomci;
  točke označene s "a)" umjesto "1."; podstavci s "–"; članak čiji je broj neobično otisnut;
* upućivanje je na **drugi zakon** (npr. "članka 5. Zakona o X" ondje gdje ga je detektor shvatio kao "ovoga Zakona", ili
  stariji zakon istog naziva, prepoznatljiv po navodu NN-a koji slijedi);
* jedinicu je umetnula izmjena koju naš postupak nije uspio primijeniti (pogledajte `target_article_change_log` / izmjene);
* uputa iz izmjene je u redu, ali ju je naš postupak smjestio na pogrešno mjesto.

**Greška jest** kad bi pažljiv pravnik čitajući objavljene tekstove utvrdio da navedena jedinica ne postoji (ili ju je
izmjena brisala / prenumerirala, a upućivanje nije usklađeno), da se uputa ne može provesti kako je napisana (navedene
riječi nisu u navedenoj jedinici, jedinica nedostaje), da je navod službenog lista nemoguć ili pogrešan, da su oznake
udvostručene ili preskočene ili da navodnici / zagrade u otisnutom tekstu nisu upareni. Upućivanje koje je samo neprecizno,
ali nedvosmisleno, i dalje je greška ako navedena jedinica ne postoji; takve slučajeve označite s
`"severity": "clerical"`.

Odluke za slučajeve koji se ponavljaju (primjenjujte ih dosljedno):
* **Citati koji se zamalo podudaraju** u uputi iz izmjene (drugi oblik riječi, "ili" umjesto "i", izostavljena ili dodana
  riječ): uputa se ne može provesti kako je napisana → `fault`, `unappliable-text-not-in-unit`, `clerical`.
* **Jedinica postoji na drugoj razini** (navedena "točka" je podtočka, "stavak" je točka, "podstavak 10." ondje gdje
  postoje točke 1–10): `fault`, `wrong-unit-level`, `clerical`.
* **Stavke s crticom navedene po redoslijedu** kao "podtočka N" / "podstavak N" / "alineja N", a N-ta stavka s crticom
  postoji: **nije** greška (uobičajena praksa) → `artefact`, uzrok "detector: positional dash item".
* **Članak s jednim stavkom naveden kao "stavak N"** uz N > 1, a članak ima N rečenica: `fault`,
  `reference-to-nonexistent-unit`, `clerical` (napišite na koju se rečenicu vjerojatno mislilo), **ali samo za akte
  objavljene od 2000. nadalje.** Mrežni tekst starijih akata u NN-u kasniji je prijepis (prelomljeni retci, greške
  prepoznavanja poput "č" umjesto "ć") koji otisnute odlomke često spaja u jedan; ondje je odluka `unclear`, uzrok
  "digitisation: paragraph breaks possibly lost". Isto vrijedi za svaku grešku prije 2000. koja počiva samo na strukturi
  odlomaka ili redaka (neoznačeni stavci, alineje); greške koje počivaju na riječima, brojevima ili oznakama ostaju.
* **Ista izmjena najprije prenumerira**: ako je ranija uputa istog akta brisala/umetnula/prenumerirala jedinice, a uputa
  koja ne uspijeva s time je usklađena (staro ili novo numeriranje, kako akt kaže), to je naš `artefact`. Ako je akt sam u
  sebi nedosljedan (koristi novi broj ondje gdje kaže "dosadašnji", ili obrnuto), to je `fault`.
* **Raniji neuspjeh u našem postupku**: ako raniju izmjenu nismo primijenili, a objavljeni tekstovi pokazuju da su ciljne
  riječi/jedinica postojale kad je uputa stupila na snagu → `artefact` ("consolidation: earlier amendment not applied").
* Paket ispišite cijeli (po potrebi u dijelovima); nikad ne prosuđujte stavku koju niste vidjeli.

Za **CIT issue-without-act** (kategorija "B+ CIT …"): zakon navodi "Zakon o X (»Narodne novine«, br. …, N/YY …)", ali
nijedan akt u broju N/YY (vidi `issue_titles`) nije akt Zakona o X, a pretraga teksta tog broja nije našla akt koji ga
spominje. Provjerite `cited_law_publications` (stvarne brojeve tog zakona):
* zamijenjena znamenka ili pogrešan broj (npr. 11/03 umjesto 111/03; prepisan broj drugog zakona) → `fault`,
  `wrong-gazette-issue`, `clerical`; napišite na što se mislilo;
* u broju je odluka Ustavnog suda, ispravak ili vjerodostojno tumačenje koje se odnosi na zakon, ili akt koji zakon mijenja
  pod drugim naslovom → `artefact` ("catalogue: act not in law family");
* naziv se odnosi na drugi zakon (stariji zakon istog naziva, drugi "Zakon o X i Y") → `artefact` ("scope: another law").
Akte u tom broju čitajte s `grep '"eli": "YYYY/N/' data/nn_index.jsonl` i `show.py <eli> --grep`.

Za **F5 quote-closed-mid-insertion**: uputa umeće više članaka ("članci 126.a i 126.b koji glase:"), ali objavljeni tekst
navodnike »…« zatvara (« ili «.) na kraju ranijeg umetnutog članka, sljedeći otiskuje izvan navodnika i na kraju ih ponovno
zatvara. Potvrdite s `show.py <eli> --art <članak izmjene>`; ako je tako → `fault`, `unbalanced-quote`, `clerical`,
citing_quote = blok koji se prerano zatvara.

Za REF s popunjenim `unit_last_existed` provjerite koja je izmjena jedinicu uklonila ili prenumerirala i je li ona (ili
koja kasnija) uskladila tekst koji na nju upućuje; ako nije, to je greška vrste `dangling-after-amendment`.

## Izlaz

Upišite **jednu JSON datoteku po paketu**: `sweep/review/verdicts/batch_NNN.json`, popis s jednim objektom po stavci, istim
redom:

```json
{"cid": "C01234",
 "verdict": "fault" | "artefact" | "unclear",
 "fault_type": "dangling-after-amendment | reference-to-nonexistent-unit | reference-to-deleted-unit | wrong-unit-level | wrong-article-number | unappliable-text-not-in-unit | unappliable-unit-missing | unappliable-wrong-locator | nonexistent-gazette-issue | wrong-gazette-issue | omitted-gazette-issue | misnamed-law | duplicate-label | skipped-label | unbalanced-quote | unbalanced-paren | stale-reference | metadata | other",
 "artefact_cause": "kratak izraz na engleskom, samo za artefakte (npr. 'parser: unlabelled stavci', 'scope: another law', 'consolidation: insert not applied')",
 "severity": "substantive | clerical",
 "explanation": "1–3 rečenice na engleskom: što nije u redu i na što se vjerojatno mislilo",
 "evidence": {"citing_eli": "…", "citing_quote": "doslovne riječi iz tog akta",
              "target_eli": "…", "target_quote": "doslovne riječi koje pokazuju stvarno numeriranje/sadržaj"}}
```
* `citing_quote` / `target_quote` moraju biti **točni podnizovi** teksta akta kako ga ispisuje `show.py` (jedan blok, bez
  izostavljanja, 5–40 riječi), da ih stroj može provjeriti. Za F3 izmjenu upišite u `citing_eli`, a riječi upute u
  `citing_quote`; akt koji je zadnji odredio ciljni tekst upišite u `target_eli`, a tekst koji ondje stvarno stoji u
  `target_quote`.
* Izostavite polja `evidence` koja ne možete popuniti; kod artefakata izostavite `fault_type`/`severity`. Budite odlučni;
  "unclear" koristite samo kad objavljeni tekstovi to doista ne rješavaju.
* Radite učinkovito: mnoge se stavke mogu prosuditi iz same stavke; `show.py` koristite kad stavka ostavlja dvojbu, a za
  greške uvijek, da dobijete doslovne citate.
