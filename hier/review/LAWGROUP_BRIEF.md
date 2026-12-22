# Recenzija po zakonu: više podzakonskih propisa istog zakona, jedan recenzent

Isti zadatak, pravila i oblik izlaza kao u `hier/review/PILOT_BRIEF.md` (najprije pročitajte tu datoteku i odjeljak
»Priprema« u `hier/review/BRIEF.md`). Razlike su sljedeće.

## Ulazi: `hier/review/lawgroup/<batch>/`

- U korijenu paketa svaki je zakon koji daje ovlast JEDANPUT: `law_<slug>_today_UNVERIFIED.txt` (naš pročišćeni tekst na
  snazi danas; mogu mu nedostajati izmjene), `law_<slug>_acts.txt` (svaki akt NN-a koji spominje zakon) i
  `law_<slug>_SHAKY.txt` (članci u kojima naš postupak nije uspio primijeniti izmjenu i izmjene koje nikad nije
  spojio: prije nego što se oslonite na ondje naveden članak, njegov tekst rekonstruirajte iz akata NN-a). Teksta na
  datum propisa nema: propis kakav je danas procjenjujete prema zakonu kakav je danas. Stariju inačicu rekonstruirajte iz
  akata NN-a samo ako nalaz o njoj ovisi.
- Po jedna mapa za svaki propis, `<yyyy_n_m>/`, s `bylaw_as_published.txt` i, ako je mijenjan,
  `bylaw_consolidated_UNVERIFIED.txt`. Izmjene propisa tražite u `data/nn_index.jsonl` po njegovu naslovu.
- `ustav_excerpt.txt`.

Spojeni paket (u `lawgroup_batches.json` zakon mu glasi `a+b+c`) sadrži dvije ili tri male skupine: svaki propis
procjenjujte prema zakonu ili zakonima koje navodi njegova preambula, a ne prema zakonima drugih skupina.

Radite učinkovito: zakon pročitajte jedanput, zatim idite propis po propis. Kad je datoteka duga, koristite skripte
(grep, izdvajanje članaka) umjesto čitanja cijele datoteke. Cijele datoteke ne lijepite u svoj kontekst.

## Opseg

- **Najprije provjerite je li svaki propis danas još na snazi (datum je u zadatku)**: kasniji propis s istim ili sličnim
  naslovom, stavljanje izvan snage u završnim odredbama zakona ("prestaje važiti ...") ili akt koji je po vlastitim
  odredbama potrošen (jednokratna mjera, protekla godina). Ako nije na snazi, upišite jedan unos `"category": "none"`
  čije obrazloženje počinje s "Repealed by <eli>" ili "Lapsed: <why>" i dalje ga ne recenzirajte.
- Zatim ga recenzirajte prema zakonu koji je danas na snazi, prema Ustavu i pravu EU-a, kako kaže PILOT_BRIEF.

## Pravila

- Vi ste prvi i jedini recenzent. Svaki nalaz ozbiljnosti `medium` ili `high` sa sigurnošću `sigurno` ili `argument` ide
  arbitru, koji će ga nastojati opovrgnuti. Nalazi `pitanje` i nalazi `low` bilježe se, ali o njima arbitar NE odlučuje
  (u 3. i 4. krugu održalo se samo 16 % nalaza `pitanje`). Dakle: ako možete navesti i citirati dva teksta koja su u
  sukobu, nalaz je `argument` i kad druga strana ima odgovor; `pitanje` koristite samo za sumnju koju ne možete vezati uz
  suprotan tekst. Pogrešno upućivanje ne podižite na medium.
- Prije nego što ustvrdite da u zakonu nečega nema, provjerite njegove izmjene (`law_<slug>_acts.txt`, zatim
  `nn.html(eli)`) i daje li ovlast drugi zakon (ZUP, ZUS, zakon o provedbi GDPR-a, posebni zakoni navedeni u preambuli).
- **Pretražite prije svakog nalaza »nema zakonske osnove«.** Prije nego što napišete da pravilo propisa nema osnovu u
  zakonu (nema ovlasti; naknada, dužnost, sankcija ili registar bez osnove), pretražite cijeli tekst spremljenih akata,
  najprije u zakonu koji daje ovlast, zatim u svim zakonima:
  `NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "<osnove riječi o predmetu>" --law "<naziv, slug ili ELI zakona>"`
  i `... --laws-only`. Osnove riječi pišite sa `*` (hrvatski ima padeže: `naknad* evidencij*`; `--stem` to radi umjesto
  vas; dijakritički znakovi se zanemaruju), pročitajte prvih 20 pogodaka u oba slučaja i u obrazloženju navedite koje ste
  upite pokrenuli i koje ste pogotke odbacili. Pogodak vrste `law` naš je pročišćeni tekst (UNVERIFIED): prije oslanjanja
  ga potvrdite u `nn.html(eli)`. Na 46 ranijih odbijenih nalaza kojima je promakla ovlast ova je pretraga u 20 slučajeva
  pokazala odredbu među prvih 20 pogodaka, često ispod prvih 5, pa pročitajte svih 20. Ona ne zamjenjuje čitanje članaka
  koje već navodite: većina je takvih odbijanja nastala njihovim pogrešnim čitanjem. Ako `data/nn_fts.sqlite` ne postoji,
  izradite je jedanput s `NN_OFFLINE=1 python -I -X utf8 tools/nn_fts_build.py` (oko 2 minute, 1,2 GB; samo lokalne
  datoteke).
- Svaki citat prije upisivanja skriptom provjerite prema tekstu `nn.html(eli)`.

## Pouke iz 3. i 4. kruga (arbitri su odbili 257 od 448 nalaza medium/high)

- **Ovlast na drugom mjestu (oko 35 % odbijenih).** Prije nego što napišete da zakon nešto ne predviđa, po ključnim
  riječima pretražite cijeli zakon (sve članke, ne samo onaj iz preambule) i zakone koje preambula navodi, a u
  obrazloženju napišite što ste pretražili. Posebni zakoni osnovu često imaju u stavku daleko od same ovlasti.
- **Propis ili odredba nisu na snazi (oko 15 %).** Odbijeni su svi nalazi o propisima ili odredbama koji su stavljeni
  izvan snage, zamijenjeni ili potrošeni. Najprije provjerite što je na snazi, i to odredbu po odredbu (jednokratni
  rokovi, protekle godine, prijelazna pravila).
- **Zastario tekst zakona (oko 14 %).** Većinom su to bili članci navedeni u `law_<slug>_SHAKY.txt`: najprije pogledajte
  njih.
- **Ponavljanje zakona ili ZUP-a (oko 10 %)** i **pravilo koje traži pravo EU-a (oko 4 %)**: vidi niže.
- **Dvojbeni nalazi.** Potvrđeno je samo 16 % nalaza `pitanje`, pa o njima arbitar više ne odlučuje (vidi Pravila).
  Stvarnu sumnju ipak zabilježite i u jednoj rečenici navedite koji bi je tekst razriješio.
- **Ozbiljnost.** Arbitri su 28 vaših nalaza medium podigli na high: pravilo koje bez zakonske osnove nameće naknadu,
  dužnost ili sankciju ili ukida pravni lijek jest high.

## Pouke iz prvog kruga (arbitar je odbio 38 % nalaza; ovo su bili uzroci)

- **Izmjene koje niste vidjeli.** U `law_<slug>_acts.txt` mogu nedostajati akti koji zakon mijenjaju izvana (završne
  odredbe drugog zakona, djelomično stavljanje izvan snage, prenumeriranje). Prije nego što se oslonite na članak, u
  `data/nn_index.jsonl` potražite kasnije zakone čiji tekst spominje taj zakon i pročitajte inačicu koja je danas na
  snazi. Velike reforme prenumeriraju i prepisuju članke (npr. Pomorski zakonik je u 2019/17/360 brisao čl. 117, dodao
  čl. 49.lj i prepisao čl. 376): citirajte današnji tekst, a ne stariji.
- **Ovlast u drugom stavku ili zakonu.** Prije nego što napišete »zakon ne ovlašćuje na X«, predmet potražite u cijelom
  zakonu (npr. zakon o elektroničkim komunikacijama u stavku daleko od onoga u preambuli dopušta da pravilnik o
  potrošačima obustavi uslugu) i u zakonima koje preambula navodi.
- **Ponavljanje zakona nije nedostatak.** Odredba »žalba nije dopuštena, može se pokrenuti upravni spor« samo ponavlja
  ZUP/ZSDU kad odluku donosi ministar ili područni ured (nema višeg tijela). Označite je samo ondje gdje bi žalba inače
  bila dopuštena.
- **Nejednako postupanje traži usporedbu.** Prije tvrdnje da je neka skupina u lošijem položaju provjerite srodni
  pravilnik za usporedivu skupinu (često ima isto pravilo).
- **Zakon se promijenio nakon propisa.** Potražite i obrnut slučaj: kasnija izmjena zakona daje pravo ili mogućnost (npr.
  podnošenje i na papiru, dulji rok, žalbu) koju propis, nikad usklađen, i dalje uskraćuje. Provjerite svaku izmjenu
  zakona nakon datuma propisa.
- **Pravo EU-a.** Razmotrite: diskriminaciju građana EU-a ili pružatelja usluga s poslovnim nastanom u drugim državama
  članicama (prebivalište, sjedište, naknade, priznavanje kvalifikacija), tehničke propise o kojima Komisija nije
  obaviještena (Direktiva 2015/1535) i direktive koje propis pogrešno prenosi.
- **Ozbiljnost se primjenjuje doslovno.** Pravilo koje bez zakonske osnove ograničava pravo, gasi zahtjev, nameće
  naknadu ili dužnost ili ukida pravni lijek jest `high`, i kad izgleda sitno.
- **Ozbiljnost**: high = bez zakonske osnove ograničava pravo, nameće dužnost, naknadu ili sankciju ili ukida pravni
  lijek, ili djeluje unatrag na nečiju štetu; medium = stvaran sukob koji utječe na primjenu pravila; low = pogrešno
  upućivanje ili unutarnja nedosljednost koju čitatelj razriješi.
- Čitajte samo: mapu svojeg paketa, ovdje navedene upute, `data/nn_index.jsonl`, predmemoriju NN-a kroz `nn.html` i kod u
  `ingest/`, `hier/` (datoteke `.py`). **Ne otvarajte** nijednu drugu datoteku u `hier/review/` (druge pakete,
  `scale_out/`, `pilot_out/`, `adjudicate/`, `scale_adjudicate/`, `verdicts_h/`, `lawgroup_out/`), ništa u
  `hier/out/report/` ni u `hier/gold/`. Za neke od ovih propisa postoje ranije recenzije; vaša o njima mora biti neovisna.
- Pomoćne skripte samo u `hier/review/scratch/<batch>/`, napisane alatom Write (bash heredoc kvari obrnute kose crte).
  Nigdje drugdje ne pišite osim u svoju izlaznu datoteku. Bez zahtjeva prema mreži; ne obraćajte se nikome.

## Izlaz

JSON popis (oblik iz PILOT_BRIEF) na putanji iz zadatka, s barem jednim unosom po propisu. Završite brojem po ozbiljnosti
i sigurnosti te s 3 najjača nalaza, svaki u jednom retku.
