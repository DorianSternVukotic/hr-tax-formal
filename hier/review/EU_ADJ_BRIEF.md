# Upute arbitru: nalazi o sukobu hrvatskog propisa s pravom EU-a

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst. **Bez zahtjeva
prema mreži.** Pročitajte `hier/review/EU_BRIEF.md` (što recenzent traži i kako) i odjeljak »Priprema« u
`hier/review/BRIEF.md`. Ulaz: `hier/review/eu_adjudicate/J_<batch>.json`, popis redaka `{key, a}`, gdje je `a` nalaz jednog
recenzenta na slabijem modelu. Izvorni tekstovi su u `hier/review/eu/<batch>/`.

**Pretpostavite da je nalaz pogrešan dok ga tekstovi ne dokažu.** U ranijoj strogoj provjeri održalo se tek oko polovice
potvrđenih nalaza, a ovdje je pogreška vjerojatnija: hrvatski se propis čita prema aktu koji je pisan za 27 država.

## Za svaki redak

1. Sami pročitajte **cijeli** navedeni članak akta EU-a (`hier/eu_text.py <celex> --art N`), članak o području primjene, članak o
   razini usklađivanja, članak o prenošenju i definicije na kojima nalaz počiva. Zatim pročitajte cijeli hrvatski članak u
   HTML-u NN-a, u inačici koja danas vrijedi, i članke na koje on upućuje.
2. Pokušajte ga opovrgnuti, tim redom:
   - akt EU-a daje mogućnost (»mogu«), najmanje usklađivanje ili iznimku koju Hrvatska koristi;
   - pravilo postoji u drugom hrvatskom propisu (ponovite pretragu `tools/nn_search.py` vlastitim riječima, sa `--laws-only` i
     bez toga; pogledajte prijavljene mjere u README.txt);
   - rok za prenošenje ili primjenu još nije prošao;
   - hrvatski ili EU tekst u nalazu nije onaj koji danas vrijedi (SHAKY, kasnija izmjena, zamijenjen akt);
   - hrvatska se odredba može razumno čitati u skladu s aktom EU-a;
   - situacija je izvan područja primjene akta (npr. čisto unutarnja, izuzet sektor).
3. Odluka:
   - `CONFIRMED`: dva se teksta ne mogu pomiriti, ili obveze iz akta EU-a nema nigdje u hrvatskim propisima, i nijedna obrana
     iz točke 2. ne stoji. Izričito napišite zašto najjača obrana ne stoji.
   - `REJECTED`: stoji barem jedna obrana.
   - `UNSURE`: ovisi o presudi, činjenici ili tekstu kojeg nema u predmemoriji; napišite kojem.
4. Ozbiljnost i sigurnost prema ljestvici u EU_BRIEF.md, doslovno. Nalaz koji stoji samo na presudi ili odredbi koju niste
   pročitali ne može biti `CONFIRMED`.
5. `one_line` ne smije biti šira od dokaza: recite na koga se odnosi, od kada i do koje granice, i spomenite što osobi
   ostaje. Ako zakon na jednom mjestu ima ispravno, a na drugom pogrešno pravilo, ozbiljnost je najviše `medium`.
6. `needs`: CELEX tekstova kojih nema u predmemoriji, a odlučili bi redak (obvezno kod `UNSURE` ako ovisi o pravu EU-a).
7. `news`: je li nalaz razumljiv i važan običnom čitatelju (true/false). To ne utječe na odluku.

Ne otvarajte druge odluke arbitara, `hier/out/report/` ni `hier/gold/`. Pomoćne skripte samo u
`hier/review/scratch/adj_<batch>/`, alatom Write. Ne pokrećite git.

## Izlaz

JSON popis na putanji iz zadatka, točno jedan objekt po ulaznom retku:

```
{"key": "...", "bylaw": "yyyy/n/m", "verdict": "CONFIRMED|REJECTED|UNSURE", "confidence": "sigurno|argument|pitanje",
 "severity": "high|medium|low|null", "category": "...", "bylaw_provision": "...", "bylaw_quote": "<točno, najviše 300, ili null>",
 "eu_celex": "3....", "eu_version": "<pročitani CELEX>", "law_provision": "...", "law_quote": "<točno, najviše 300>",
 "strongest_defence": "<na engleskom: najjača obrana i zašto stoji ili ne stoji>",
 "reason": "<2-5 rečenica na engleskom>", "one_line": "<jedna rečenica na jednostavnom engleskom>",
 "needs": [], "news": true}
```

Svaki citat prije upisivanja skriptom doslovno provjerite. Završno izvješće: najviše 8 redaka (broj po vrsti odluke, najjači
potvrđeni nalazi u po jednom retku, što nije provjereno).
