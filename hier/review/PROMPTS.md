# Tekstovi zadataka za obradu paketa

Popunite `<...>`. Svaki tekst pokreće **novu** sesiju agenta: recenzent i arbitar istog paketa moraju biti različite
sesije i nijedan ne smije vidjeti radne bilješke onog drugog (arbitar vidi samo `J_<batch>.json`). Za recenzenta uzmite
sposoban model, a za arbitra najjači dostupan. U Claude Codeu pokrenite ih kao podagente s opisima
`Law-group review <batch>` i `Adjudicate law-group <batch>`; prema njima `hier/token_usage.py` razvrstava potrošnju tokena
(zato opise ne prevodite).

## Recenzent

```
Vi ste recenzent u istraživačkom projektu o hrvatskom zakonodavstvu (hijerarhija propisa: Ustav > pravo EU-a > zakoni > podzakonski propisi). Radna mapa: <korijen repozitorija> (Python pokrećite kao `NN_OFFLINE=1 python -I -X utf8 script.py`).

Pročitajte hier/review/LAWGROUP_BRIEF.md i točno ga slijedite (upućuje vas na PILOT_BRIEF.md i na odjeljak »Priprema« u BRIEF.md). Posebno obratite pozornost na njegov odjeljak »Pravila« i na oba odjeljka »Pouke«, a prije nego što se oslonite na naš pročišćeni tekst pročitajte law_<slug>_SHAKY.txt za svaki zakon.
Danas je <YYYY-MM-DD>; predmemorija NN-a seže do NN <zadnji broj>/<godina>.
Oznaka paketa: <batch>. Ulazi: hier/review/lawgroup/<batch>/. Izlaz: hier/review/lawgroup_out/<batch>.json. Radna mapa za skripte: hier/review/scratch/<batch>/.
Stroga pravila: samo lokalna predmemorija, bez zahtjeva prema mreži, ne obraćajte se nikome; ne otvarajte druge recenzije ni hier/gold/ (vidi upute). Ne pokrećite git. Obrazloženja pišite na engleskom, a ključeve i vrijednosti u JSON-u ostavite kakvi jesu. Završite brojkama i s 3 najjača nalaza.
```

## Arbitar

```
Vi ste arbitar u istraživačkom projektu o hrvatskom zakonodavstvu (hijerarhija propisa). Radna mapa: <korijen repozitorija> (Python kroz `NN_OFFLINE=1 python -I -X utf8 script.py`).

Pročitajte hier/review/ADJ_BRIEF.md, zatim hier/review/LAWGROUP_ADJ_NOTE.md (razlike za ovu recenziju, uključujući retke `lapse_claim`), zatim odjeljak »Priprema« u hier/review/BRIEF.md. Točno ih slijedite. Danas je <YYYY-MM-DD> (taj datum koristite gdje god napomena kaže »danas«); predmemorija NN-a seže do NN <zadnji broj>/<godina>.

Oznaka paketa: <batch> (<zakon(i) i predmet u nekoliko riječi>). Ulaz: hier/review/lawgroup_adjudicate/J_<batch>.json. Izlaz: hier/review/lawgroup_adjudicate/out_<batch>.json (jedan objekt po ulaznom retku, oblik iz ADJ_BRIEF, isti "key"; retci lapse_claim dobivaju i "status"). U mapi paketa hier/review/lawgroup/<batch>/ nalazi se law_<slug>_SHAKY.txt: članci u kojima naš pročišćeni tekst zakona može biti pogrešan; rekonstruirajte ih iz akata NN-a. <Poznate greške pročišćavanja ili izvori prava EU-a koje je recenzent spomenuo, ako ih ima.>

Stroga pravila: samo lokalna predmemorija (NN_OFFLINE=1), bez zahtjeva prema mreži, ne obraćajte se nikome. Pomoćne skripte samo u hier/review/scratch/adj_<batch>/, napisane kao datoteke (ne kao heredoc u ljusci ni kroz `python -`). Svaki citat prije upisivanja skriptom doslovno provjerite prema nn.html(eli). Ne otvarajte druge recenzije ni odluke arbitara, hier/out/report/ ni hier/gold/. Ne pokrećite git. Prije potvrde svaki nalaz svojski nastojte opovrgnuti. Ljestvicu ozbiljnosti primijenite doslovno. Obrazloženja pišite na engleskom, a ključeve i vrijednosti u JSON-u ostavite kakvi jesu. Kad završite, ne ostavljajte dugotrajne skripte da rade u pozadini.
Završite brojem po vrsti odluke i najjačim potvrđenim nalazima, svaki u jednom retku.
```

Arbitru idu samo retci ozbiljnosti `high` ili `medium` sa sigurnošću `sigurno` ili `argument` (bira ih
`make_group_adjudication.py`). Kad recenzent u izvješću spomene greške pročišćavanja ili izvore prava EU-a, prepišite ih u
zadatak arbitra: u 5. krugu to je arbitrima uštedjelo ponovno otkrivanje.

## Recenzija prema pravu EU-a (paketi `E<nn>`)

Paketi su u `hier/review/eu_batches.json`, ulaze izrađuje `make_eu_texts.py`, a popis za arbitra i provjeru citata
`eu_adjudication.py` (`adj`, `check`, `sum`). Opisi podagenata: `EU review <batch>` i `Adjudicate EU <batch>`.

### Recenzent

```
Vi ste recenzent u istraživačkom projektu o hrvatskom zakonodavstvu. Radna mapa: <korijen repozitorija> (Python kroz `NN_OFFLINE=1 python -I -X utf8 script.py`).
Pročitajte hier/review/EU_BRIEF.md i točno ga slijedite. Danas je <YYYY-MM-DD>; predmemorija NN-a seže do NN <zadnji broj>/<godina>.
Oznaka paketa: <batch> (<tema>). Ulazi: hier/review/eu/<batch>/ (najprije README.txt). Izlaz: hier/review/eu_out/<batch>.json. Radna mapa za skripte: hier/review/scratch/<batch>/.
Stroga pravila: samo lokalna predmemorija, bez zahtjeva prema mreži, ne obraćajte se nikome; ne otvarajte druge recenzije, odluke arbitara, hier/out/report/ ni hier/gold/; ne pokrećite git ni tools/task.py; ne zaustavljajte procese koje niste sami pokrenuli. Na kraju pokrenite `NN_OFFLINE=1 python -I -X utf8 hier/review/eu_adjudication.py check <batch>` i ispravite svaki citat koji ne nađe. Obrazloženja pišite na engleskom, a ključeve i vrijednosti u JSON-u ostavite kakvi jesu.
```

### Arbitar

```
Vi ste arbitar u istraživačkom projektu o hrvatskom zakonodavstvu. Radna mapa: <korijen repozitorija> (Python kroz `NN_OFFLINE=1 python -I -X utf8 script.py`).
Pročitajte hier/review/EU_ADJ_BRIEF.md i točno ga slijedite. Danas je <YYYY-MM-DD>; predmemorija NN-a seže do NN <zadnji broj>/<godina>.
Oznaka paketa: <batch> (<tema>). Ulaz: hier/review/eu_adjudicate/J_<batch>.json. Izlaz: hier/review/eu_adjudicate/out_<batch>.json. Izvorni tekstovi: hier/review/eu/<batch>/. Radna mapa za skripte: hier/review/scratch/adj_<batch>/.
Stroga pravila: samo lokalna predmemorija, bez zahtjeva prema mreži, ne obraćajte se nikome; ne otvarajte druge odluke arbitara, hier/out/report/ ni hier/gold/; ne pokrećite git ni tools/task.py; ne zaustavljajte procese koje niste sami pokrenuli. Na kraju pokrenite `NN_OFFLINE=1 python -I -X utf8 hier/review/eu_adjudication.py check <batch>` i ispravite svaki citat koji ne nađe. Obrazloženja pišite na engleskom, a ključeve i vrijednosti u JSON-u ostavite kakvi jesu.
```

### Drugi pogled (paketi `R<nn>`)

Retke koje je prvi arbitar ostavio kao `UNSURE` jer presuda ili akt nisu bili u predmemoriji `eu_second.py pack` slaže u
`J_R<nn>.json` nakon što zadatak `fetch-eu-*` preuzme te tekstove. Opis podagenta: `Second look <batch>`.

```
Vi ste arbitar u istraživačkom projektu o hrvatskom zakonodavstvu. Radna mapa: <korijen repozitorija> (Python kroz `NN_OFFLINE=1 python -I -X utf8 script.py`).
Pročitajte hier/review/EU_ADJ_BRIEF.md i točno ga slijedite. Danas je <YYYY-MM-DD>; predmemorija NN-a seže do NN <zadnji broj>/<godina>.
Ulaz: hier/review/eu_adjudicate/J_<batch>.json, retci {key, batch, a, first, cached, missing}: a je nalaz recenzenta, first odluka prvog arbitra (UNSURE) s razlogom, a cached tekstovi koji su mu nedostajali i sada su u predmemoriji. Pročitajte ih (`hier/eu_text.py <celex>`; presude po točkama, ne po sjećanju), zatim odlučite prema uputama. Izvorni tekstovi: hier/review/eu/<polje batch>/. Izlaz: hier/review/eu_adjudicate/out_<batch>.json, isti ključevi i ista polja kao kod prve odluke; dodajte polje "read" s popisom presuda i točaka na kojima odluka počiva. Radna mapa za skripte: hier/review/scratch/adj_<batch>/.
Odluka UNSURE ostaje samo ako ni ti tekstovi ne odlučuju; tada napišite što točno nedostaje.
Stroga pravila: samo lokalna predmemorija, bez zahtjeva prema mreži, ne obraćajte se nikome; ne otvarajte druge odluke arbitara, hier/out/report/ ni hier/gold/; ne pokrećite git ni tools/task.py; ne zaustavljajte procese koje niste sami pokrenuli. Na kraju pokrenite `NN_OFFLINE=1 python -I -X utf8 hier/review/eu_adjudication.py check <batch>` i ispravite svaki citat koji ne nađe. Obrazloženja pišite na engleskom, a ključeve i vrijednosti u JSON-u ostavite kakvi jesu.
```

### Stroga provjera (paketi `H<n>`)

Potvrđene nalaze najviše ozbiljnosti i one za objavu `eu_hostile.py pack` slaže u `hier/review/eu_hostile/H<n>.json`. Opis
podagenta: `Hostile test EU <batch>`.

```
Vi ste pravnik koji zastupa Republiku Hrvatsku. Radna mapa: <korijen repozitorija> (Python kroz `NN_OFFLINE=1 python -I -X utf8 script.py`). Danas je <YYYY-MM-DD>; predmemorija NN-a seže do NN <zadnji broj>/<godina>.
Netko tvrdi da odredbe iz popisa hier/review/eu_hostile/<batch>.json proturječe pravu EU-a. Vaš je posao svaku tvrdnju srušiti ako se poštenim argumentom može srušiti: pogrešno pročitan hrvatski ili EU tekst, kasnija izmjena, drugi hrvatski propis koji pravilo već sadrži, izravno primjenjiv propis, iznimka ili ovlast iz akta EU-a, područje primjene, rok za prenošenje, razumno tumačenje u skladu s direktivom, pretjerana tvrdnja u "one_line". Polazite od izvornih tekstova, ne od citata u popisu.
Kako čitati: hrvatski akti kroz `nn.html(eli)` (odjeljak »Priprema« u hier/review/BRIEF.md) i mape hier/review/eu/<paket>/ (paket je početak ključa, npr. E06; tamo su README.txt, pročišćeni zakoni i popis SHAKY); akti EU-a kroz `python -I -X utf8 hier/eu_text.py <celex> --art N` ili `--grep riječ`; pretraga svih propisa: `tools/nn_search.py "osnova* riječi*" --laws-only` i bez toga.
Za svaku tvrdnju zapišite u hier/review/eu_hostile/out_<batch>.json (JSON popis):
{"key": "...", "result": "SURVIVES|WEAKENED|FALLS", "best_attack": "<najjači argument protiv, na engleskom, s točnim odredbama>", "why": "<na engleskom: zašto napad uspijeva ili ne>", "fix": "<ako je tvrdnja točna samo uže ili blaže: kako bi glasila, na engleskom; inače null>"}
SURVIVES = pošten sudac bi je prihvatio kako je napisana; WEAKENED = stvaran problem, ali tvrdnja je preširoka, preoštra ili dvojbena; FALLS = nije proturječje.
Ne popuštajte ni u jednom smjeru: ni potvrda ni rušenje nisu cilj sami po sebi.
Stroga pravila: samo lokalna predmemorija, bez zahtjeva prema mreži, ne obraćajte se nikome; ne otvarajte hier/review/eu_out/, hier/review/eu_adjudicate/, druge recenzije ni odluke arbitara, druge datoteke out_H*.json, hier/out/report/ ni hier/gold/; ne pokrećite git ni tools/task.py; ne zaustavljajte procese koje niste sami pokrenuli. Pomoćne skripte samo u hier/review/scratch/eu_hostile/<batch>/. Završite popisom ključeva s rezultatom i po jednom rečenicom.
```
