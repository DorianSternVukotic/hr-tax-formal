# Provjera: propisi zamijenjenih zakona, propisi koji nedostaju, povratno djelovanje, pogrešna pravna osnova

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst.
**Bez živih zahtjeva prema narodne-novine.nn.hr**: radite samo iz lokalne predmemorije (`NN_OFFLINE=1`; priprema je u
odjeljku »Priprema« u `hier/review/BRIEF.md`). Za pomoćne skripte koristite samo svoju mapu
`hier/review/scratch/<pack id>/`; pišite ih alatom Write, a ne kroz bash heredoc (heredoc ovdje kvari obrnute kose crte).
Katalog podzakonskih propisa je `hier/out/bylaws.json` (u predmemoriji je svaki akt od 2015. nadalje; mnogi stariji
propisi još **nisu**: napišite to kad je važno, odluka UNSURE).

Ulaz: `hier/review/<pack>.json`. Svaka stavka ima `id` i `check`.

## Po vrsti provjere

- **H2_orphan** (stavke su obitelji: jedan zakon stavljen izvan snage, njegov nasljednik i propisi koji počivaju samo na
  tom starom zakonu). Za obitelj pročitajte prijelazne i završne odredbe zakona nasljednika (i njegovih izmjena): održava
  li stare propise na snazi ("propisi doneseni na temelju Zakona o ... ostaju na snazi do ...", "primjenjuju se ... u
  dijelu u kojem nisu u suprotnosti")? Do kada? Je li odredio rok za nove propise? Zatim za svaki propis: je li stavljen
  izvan snage ili zamijenjen (kasniji propis koji kaže "prestaje važiti ..." ili novi propis o istom predmetu na temelju
  zakona nasljednika)? Odluke po propisu:
  - CONFIRMED_ORPHAN: ne pokriva ga nijedna odredba o održavanju i nikad nije stavljen izvan snage: propis na popisu
    važećih bez pravne osnove;
  - CONFIRMED_OVERDUE: na životu ga drži samo prijelazna odredba čiji je rok za novi propis istekao (navedite rok);
  - FALSE_POSITIVE: održan na snazi bez isteklog roka ili stavljen izvan snage / zamijenjen (navedite ELI);
  - UNSURE.
- **H6_stale_law**: propis na snazi poziva se na zakon koji više nije na snazi. Djeluje li to pozivanje (pravilo o njemu
  ovisi) ili je samo povijesno (osnova u preambuli, akt koji se mijenja)? Preusmjerava li upućivanja zakon nasljednik ili
  opća odredba? CONFIRMED samo ako na zakon stavljen izvan snage upućuje odredba koja djeluje, pa čitatelj mora pogađati
  pravilo.
- **H1_deadline_missed / H1_no_bylaw_at_all**: zakon na snazi naložio je propis do određenog roka, a propis koji se poziva
  na taj članak ne postoji. Propis pod bilo kojim nazivom potražite u `hier/out/bylaws.json` i u naslovima u
  `data/nn_index.jsonl`; provjerite počiva li možda na prenumeriranom članku ili na kasnijoj inačici zakona; provjerite je
  li zakon poslije ukinuo tu dužnost. CONFIRMED: takav propis danas ne postoji, a rok je prošao (navedite broj dana
  zakašnjenja na 2026-12-04). FIXED_LATER: donesen sa zakašnjenjem (navedite ELI i kašnjenje).
- **H4_retroactive_entry / H4_retroactive_application**: Ustav čl. 90 st. 4 zabranjuje svako povratno djelovanje
  podzakonskih propisa (povratno mogu djelovati samo pojedine odredbe *zakona*). CONFIRMED ako propis stupa na snagu ili
  se primjenjuje od datuma prije objave i učinak je stvaran (uređuje činjenice prije objave). Navedite opterećuje li ili
  samo pogoduje; za podzakonske propise oboje je neustavno, a opterećenje je visoke ozbiljnosti.
- **H3_no_authorisation**: preambula navodi članak koji ne daje ovlast za taj propis. Članak provjerite u inačici koja je
  vrijedila na datum propisa (uključujući navedenu izmjenu); provjerite daje li ovlast koji drugi članak zakona.
- **abolished_body / old_ministry**: propis povjerava zadatak tijelu koje pod tim nazivom više ne postoji. CONFIRMED samo
  ako to ne rješava opća odredba o sljedništvu (npr. Zakon o ustrojstvu i djelokrugu tijela državne uprave) ili ako je
  tijelo ukinuto, a zadaci podijeljeni.

## Izlaz

JSON popis upišite na putanju iz zadatka, jedan objekt po stavci (H2: jedan po propisu):

```
{"id": "...", "eli": "bylaw eli", "verdict": "CONFIRMED|CONFIRMED_ORPHAN|CONFIRMED_OVERDUE|FIXED_LATER|FALSE_POSITIVE|UNSURE",
 "severity": "high|medium|low|null", "law_eli": "eli odlučujućeg zakona", "article": "čl. X st. Y",
 "quote": "<točan tekst iz NN-a, najviše 300>", "deadline": "yyyy-mm-dd or null", "fixed_by": "eli or null",
 "explanation": "<2-4 rečenice na engleskom>", "one_line": "<jedna rečenica na jednostavnom engleskom>"}
```

Ozbiljnost: high = prava, dužnosti, naknade ili sankcije primijenjeni bez valjane osnove ili povratno opterećenje; medium =
stvarna praznina ili upućivanje na mrtav propis koje djeluje; low = formalno. Citati moraju biti točan tekst iz NN-a,
provjeren skriptom. Završite brojem po vrsti odluke i svime sustavnim što ste primijetili.
