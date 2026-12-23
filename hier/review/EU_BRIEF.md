# Recenzija prema pravu EU-a: slaže li se hrvatski zakon ili podzakonski propis s aktom EU-a?

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst.
**Bez zahtjeva prema mreži**: i tekstovi Narodnih novina i tekstovi EU-a su u lokalnoj predmemoriji. Najprije pročitajte
odjeljak »Priprema« u `hier/review/BRIEF.md` (`NN_OFFLINE=1`, `nn.html(eli)`, `data/nn_index.jsonl`).

## Ulazi: `hier/review/eu/<batch>/`

- `README.txt`: koji se hrvatski akti provjeravaju prema kojim aktima EU-a, sa stanjem svakog akta EU-a (na snazi,
  zamijenjen čime, koji je tekst pročitan), hrvatskim mjerama prijavljenima Komisiji i brojevima presuda Suda EU-a.
- `law_<slug>_today_UNVERIFIED.txt`, `law_<slug>_acts.txt`, `law_<slug>_SHAKY.txt`: zakon (naš pročišćeni tekst, može biti
  pogrešan; članke navedene u SHAKY rekonstruirajte iz akata NN-a).
- `<yyyy_n_m>/bylaw_*.txt`: podzakonski propis, ako je u paketu.
- `eu_<celex>.txt`: hrvatski tekst akta EU-a. Prvi redci kažu koja je inačica pročitana. Broj CELEX koji počinje s 0
  pročišćeni je tekst Ureda za publikacije, a s 3 tekst kako je objavljen (tada mogu nedostajati izmjene).
  Dugi prilozi su skraćeni; cijele čitajte s `python -I -X utf8 hier/eu_text.py <celex> --art 5` ili `--grep riječ`.

## Što tražiti

1. **eu_contra**: hrvatska odredba proturječi jasnoj odredbi akta EU-a: drugi rok, prag, iznos, uvjet, uža ili šira
   definicija, iznimka koju akt ne dopušta, pravo koje je uskraćeno.
2. **eu_missing**: jasna i bezuvjetna obveza ili pravo iz direktive koje nijedan hrvatski propis ne sadrži.
3. **eu_goldplating**: akt potpuno usklađuje područje ili je riječ o uredbi, a hrvatski propis dodaje uvjet, dužnost ili
   naknadu koju akt ne dopušta ili prepravlja sadržaj uredbe.
4. **eu_free_movement**: uvjet državljanstva, prebivališta, sjedišta ili domaće isprave koji građane ili tvrtke iz drugih
   država članica stavlja u lošiji položaj.
5. **eu_penalties**: uredba ili direktiva traži nadležno tijelo, sankcije ili pravni lijek, a hrvatski ih propis nema ili
   upućuju na pogrešan članak.
6. **eu_stale**: hrvatsko pravilo i dalje provodi akt EU-a koji je stavljen izvan snage, **i** se zato sadržajno razlikuje od
   onoga što danas vrijedi. Samo zastario broj bez posljedice je `low`.

## Prije nego što nalaz upišete, pokušajte ga opovrgnuti

- **Države članice »mogu«**: je li riječ o mogućnosti, a ne o obvezi? Pročitajte i članak o razini usklađivanja (najmanje
  ili potpuno usklađivanje) te uvodne izjave.
- **Preneseno drugdje**: pretražite sve hrvatske propise prije svakog nalaza `eu_missing`:
  `NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "<osnove riječi>" --laws-only` i isto bez `--laws-only`. Pročitajte
  prvih 20 pogodaka (`nn_search` traži cijele riječi: osnovama dodajte zvjezdicu, npr. `"odmor* bolest*"`). U README.txt pogledajte prijavljene hrvatske mjere. U obrazloženju navedite upite.
- **Rok**: je li rok za prenošenje prošao i primjenjuje li se odredba već (danas je datum iz zadatka)? Ima li Hrvatska
  prijelazno razdoblje ili odstupanje?
- **Inačica**: je li pročitani tekst EU-a zadnji? Ako README.txt kaže da je akt zamijenjen, usporedite s novim aktom.
- **Tumačenje u skladu s direktivom**: može li se hrvatska odredba razumno čitati u skladu s aktom EU-a? Ako može, nalaz je
  najviše `pitanje`.
- **Naš tekst**: je li članak u SHAKY ili ga je kasnija izmjena promijenila?
- Presude Suda EU-a i druge odredbe koje nisu u ulazima **ne navodite po sjećanju kao provjerene**. Ako se na njih
  oslanjate, napišite "not checked" u obrazloženju; nalaz ne smije stajati samo na njima.

Neprecizan prijevod, drukčiji redoslijed ili izostavljen programski članak nisu nedostatak. Ne prijavljujte ono što ne možete
vezati uz dva točna citata (kod `eu_missing`: citat EU-a i upiti kojima ste tražili hrvatsku odredbu).

## Ozbiljnost i sigurnost

- `high`: osobi uskraćuje pravo iz prava EU-a ili joj nameće dužnost, naknadu, sankciju ili uvjet koji pravo EU-a zabranjuje.
- `medium`: stvaran sukob ili praznina koja utječe na primjenu.
- `low`: pogrešan broj, zastarjelo upućivanje ili formalna razlika koju čitatelj razriješi.
- `sigurno`: dva teksta jasno se ne mogu pomiriti. `argument`: ozbiljan argument koji bi sud mogao prihvatiti.
  `pitanje`: ovisi o tumačenju ili o činjenicama kojih nema u tekstovima.

## Pravila rada

- Ne otvarajte druge recenzije ni odluke arbitara (ništa u `hier/review/` osim svoje mape, navedenih uputa i datoteka
  `.py`), `hier/out/report/` ni `hier/gold/`.
- Pomoćne skripte samo u `hier/review/scratch/<batch>/`, napisane alatom Write (heredoc kvari obrnute kose crte). Drugdje ne
  pišite osim u svoju izlaznu datoteku. Ne pokrećite git.
- Dugačke datoteke pretražujte skriptama; ne lijepite cijele zakone u svoj kontekst.
- Svaki citat prije upisivanja skriptom provjerite: hrvatski prema `nn.html(eli)` akta koji je riječi uveo, a EU prema
  `eu_<celex>.txt` ili `eu_text.act(celex)`.

## Izlaz

JSON popis na putanji iz zadatka. Barem jedan unos po hrvatskom aktu; ako nema nalaza, `"category": "none"` s kratkim opisom
što je provjereno.

```
{"id": "<batch>-<k>", "bylaw": "<ELI osnovnog hrvatskog akta>", "title": "...",
 "category": "eu_contra|eu_missing|eu_goldplating|eu_free_movement|eu_penalties|eu_stale|none",
 "bylaw_provision": "čl. X st. Y (<ELI akta koji je riječi uveo>)", "bylaw_quote": "<točno, najviše 300; null kod eu_missing>",
 "eu_celex": "3....", "law_provision": "Direktiva/Uredba ... čl. A st. B", "law_quote": "<točno, najviše 300>",
 "searched": "<upiti i odbačeni pogodci, obvezno kod eu_missing>",
 "explanation": "<3-6 rečenica na engleskom>", "defence": "<najjači argument da nema sukoba, na engleskom>",
 "confidence": "sigurno|argument|pitanje", "severity": "high|medium|low"}
```

Završite brojem po ozbiljnosti i sigurnosti te s 3 najjača nalaza, svaki u jednom retku.
