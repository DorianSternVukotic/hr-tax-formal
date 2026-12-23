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

Stroga pravila: samo lokalna predmemorija (NN_OFFLINE=1), bez zahtjeva prema mreži, ne obraćajte se nikome. Pomoćne skripte samo u hier/review/scratch/adj_<batch>/, napisane kao datoteke (ne kao heredoc u ljusci). Svaki citat prije upisivanja skriptom doslovno provjerite prema nn.html(eli). Ne otvarajte druge recenzije ni odluke arbitara, hier/out/report/ ni hier/gold/. Ne pokrećite git. Prije potvrde svaki nalaz svojski nastojte opovrgnuti. Ljestvicu ozbiljnosti primijenite doslovno. Obrazloženja pišite na engleskom, a ključeve i vrijednosti u JSON-u ostavite kakvi jesu. Kad završite, ne ostavljajte dugotrajne skripte da rade u pozadini.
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
