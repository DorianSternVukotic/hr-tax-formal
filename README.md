# Pregled hrvatskog zakonodavstva

Ministarstva, Vlada i javna tijela na temelju zakona donose tisuće podzakonskih propisa: pravilnika, uredbi, odluka i
naredbi. Takav propis smije samo razraditi ono što zakon dopušta. Ovaj projekt pročitao je 2.738 podzakonskih propisa
objavljenih u Narodnim novinama, usporedio ih sa zakonima na kojima počivaju, s Ustavom i s pravom Europske unije te
popisao mjesta na kojima propis ide dalje od zakona, proturječi mu ili je zaostao kad se zakon promijenio. U drugom dijelu
usporedio je 193 zakona koji prenose direktive EU-a s tekstovima tih direktiva.

*In English: [below](#in-english).*

## Rezultati u brojkama

| | |
|---|---|
| Pročitani podzakonski propisi | 2.738 |
| Propisi s barem jednim potvrđenim nedostatkom | 1.439 |
| Potvrđeni nedostaci (nalazi) | 2.588 |
| od toga visoke ozbiljnosti | 1.126, u 806 propisa |
| Propis izlazi izvan ovlasti koju daje zakon (ultra vires) | 1.087 |
| Propis proturječi zakonu (contra legem) | 885 |
| Obvezna pravila prepuštena dokumentima objavljenima samo na mrežnoj stranici (Ustav, čl. 90., traži objavu) | 150 |
| Ostalo (nedostaje propisani sadržaj, postupak donošenja, pravni lijekovi, prijenos ovlasti, pravo EU-a, povratno djelovanje…) | 466 |

**Ovi udjeli ne opisuju sve hrvatske podzakonske propise.** Prema našem popisu na snazi je oko 6.700 osnovnih
podzakonskih propisa, a pročitani su birani uglavnom redom prema riziku. Zato se »polovica pročitanih propisa ima
nedostatak« ne smije pretvoriti u »polovica svih propisa«. Popis nije ni potpun: recenzenti propuštaju nedostatke i u
propisima koje su pročitali.

**Visoka ozbiljnost** znači da propis bez zakonske osnove ograničava pravo, nameće obvezu, naknadu ili sankciju, ukida
pravni lijek ili djeluje unatrag na nečiju štetu.

## Zakoni prema direktivama EU-a

Pročitana su 193 zakona na snazi koji sami navode da prenose direktive, s 140 podzakonskih propisa donesenih na
temelju njih, i uspoređeni s 484 akta EU-a.

| | |
|---|---|
| Potvrđeni nalazi | 554, u 193 propisa |
| od toga visoke ozbiljnosti | 118 |
| Hrvatsko pravilo proturječi pravilu EU-a | 353 |
| Pravilo EU-a nije pronađeno u hrvatskom pravu | 88 |
| Kazna nedostaje ili je niža od propisane | 38 |
| Dodatni uvjet koji akt EU-a ne dopušta | 30 |
| Uvjet sjedišta, prebivališta ili državljanstva | 31 |
| Pravilo ili upućivanje koje je novije pravo EU-a pregazilo | 14 |

Sve nalaze visoke ozbiljnosti i dio srednjih, ukupno 180, pokušao je pobiti model u ulozi zastupnika države: 134 je
ostalo kako je napisano, 46 je suženo (objavljen je uži tekst), a nijedan nije pao. Ostale je provjerio samo jedan
arbitar. »Nije pronađeno« znači da pravila nema u tekstovima koje imamo; možda je u aktu koji nismo našli. Zakoni koji samo
provode uredbe EU-a nisu pregledani.

## Gdje što pronaći

- [`hier/out/report/high_findings.md`](hier/out/report/high_findings.md): svi nalazi visoke ozbiljnosti, svaki u jednom
  retku, s poveznicom na propis u Narodnim novinama.
- [`hier/out/report/all_findings.csv`](hier/out/report/all_findings.csv): svih 2.588 nalaza u jednoj tablici.
- [`hier/out/report/appendix_A_bylaws.md`](hier/out/report/appendix_A_bylaws.md): svaki nalaz u cijelosti: odredba,
  točne riječi propisa i zakona te obrazloženje.
- [`hier/out/report/eu_findings.csv`](hier/out/report/eu_findings.csv) i
  [`hier/out/report/appendix_F_eu.md`](hier/out/report/appendix_F_eu.md): nalazi prema pravu EU-a, u tablici i u cijelosti
  (s najjačom obranom države).
- [`hier/out/report/REPORT.md`](hier/out/report/REPORT.md): izvješće: što je provjereno, glavni rezultati, predmeti
  Ustavnog suda, metoda, ograničenja i trošak.

Izvješće i obrazloženja nalaza napisani su na engleskom, a citati propisa na hrvatskom.

## Kako sami provjeriti nalaz

1. Uzmite oznaku nalaza (npr. `G102-09`) s bilo kojeg popisa i potražite je u `appendix_A_bylaws.md`.
2. Ondje su odredba podzakonskog propisa i njezine riječi (»...«), odredba zakona i njezine riječi te zašto su u sukobu.
   Svaki citat skripta je usporedila s tekstom objavljenim u Narodnim novinama.
3. Otvorite propis preko poveznice (`https://narodne-novine.nn.hr/eli/sluzbeni/<godina>/<broj>/<akt>`) i zakon na kojem
   počiva pa pročitajte odredbe usporedno. U obrazloženju piše koje su izmjene i dopune provjerene.

## Kako su nalazi nastali

Čitali su jezični modeli (Claude, tvrtka Anthropic), i to službene tekstove iz Narodnih novina:

- **Recenzent** je svaki propis pročitao zajedno s člancima njegova zakona (i svim izmjenama), s Ustavom i, gdje je
  trebalo, s pravom EU-a te prijavio svaki sukob uz doslovne citate, vrstu, ozbiljnost i sigurnost.
- Zaseban **arbitar**, jači model sa zadatkom da nalaz opovrgne, ponovno je pročitao tekstove i nalaz potvrdio, odbio
  ili ostavio otvorenim. Broje se samo potvrđeni nalazi. (U početnom pilotu od 40 propisa bez arbitra su se brojili
  nalazi niže ozbiljnosti koje su neovisno prijavila oba recenzenta.)
- **Skripte** su provjerile svaki citat prema objavljenom tekstu, izbacile nalaze o propisima za koje se pokazalo da
  više ne vrijede i usporedile nalaze s odlukama Ustavnog suda objavljenima u Narodnim novinama.
- **Provjera provjere:** 30 nasumce izabranih potvrđenih nalaza drugog kruga dobio je novi arbitar koji nije vidio prvu
  odluku; ponovno je potvrdio 26 (87 %, među njima svih 5 visoke ozbiljnosti). Treći i glavni krug, iz kojeg je 2.090
  od 2.588 nalaza, imao je samo malu takvu provjeru: od 11 odluka 8 je bilo isto, a dva potvrđena nalaza drugi su put
  odbijena. Očekujte da su neki od ovdje popisanih nalaza pogrešni. Povijest rada korak po korak, uključujući ono što
  je isprobano i odbačeno, u [`hier/review/STATUS.md`](hier/review/STATUS.md) je (na engleskom); upute dane
  recenzentima i arbitrima datoteke su `*_BRIEF.md` u [`hier/review/`](hier/review/). Recenzenti su radili prema
  engleskim izvornicima tih uputa, koji su sačuvani u povijesti repozitorija (prevedene su 22. prosinca 2026.).

## Pročitajte prije nego što se oslonite na išta odavde

- Ovo je istraživanje, a ne pravni savjet. Potvrđeni nalaz utemeljen je pravni argument s točnim citatima, a ne sudska
  odluka. Nijedan nalaz nije pregledao sud ni tijelo koje je propis donijelo.
- Modeli su radili samo prema objavljenim tekstovima: bez povijesti donošenja zakona, prakse ministarstava i
  neobjavljenih akata. Mogu previdjeti izmjenu ili ovlast na drugom mjestu u zakonu. Uz svaki nalaz stoji koliko je
  siguran: *sigurno* (vidi se iz teksta), *argument* (ozbiljan pravni argument), *pitanje* (otvoreno pitanje).
- Nije obuhvaćeno: akti objavljeni izvan Narodnih novina (općinski akti, mnoga pravila agencija) i sudska praksa osim
  prakse Ustavnog suda.
- Potpun popis ograničenja nalazi se u odjeljku [Limits](hier/out/report/REPORT.md#limits) izvješća.

## Ispravci

Grešku prijavite obrascem **Prijava greške u nalazu** (*Issues → New issue*). Svaka prijava provjerava se prema
objavljenim tekstovima, a ishod se bilježi ovdje. Dosadašnji ispravci:

- [`hier/review/court_annulled.json`](hier/review/court_annulled.json): nalazi izbačeni jer je Ustavni sud odredbu već
  ukinuo (dosad 1).
- Nalazi o propisima za koje se pokazalo da su stavljeni izvan snage ili su prestali vrijediti izbacuju se automatski
  (vidi `REPORT.md`).

## Što je još u repozitoriju

| Mapa | Sadržaj |
|---|---|
| `hier/` | Ovaj pregled: kod, katalog podzakonskih propisa, zapisi recenzenata i arbitara (`hier/review/`), rezultati (`hier/out/report/`). Tijek obrade u dijagramima: [`hier/PIPELINE.md`](hier/PIPELINE.md) |
| `ingest/` | Preuzimanje Narodnih novina i izrada pročišćenih tekstova iz osnovnog zakona i izmjena |
| `tools/` | Preuzimanje podataka, pretraživanje cijelog teksta, ploča zadataka |
| `tasks/` | Ploča zadataka: tko je na čemu radio |
| `sweep/`, `audit/`, `crosscheck/` | Raniji pregled zakona na snazi: greške u izradi teksta (pogrešna upućivanja, neprovedive izmjene) i njihova provjera |

## Podaci

Tekstovi zakona i podzakonskih propisa preuzimaju se zasebno (0,75 GB, raspakirano 6,4 GB): u korijenskoj mapi
repozitorija pokrenite `python -I -X utf8 tools/get_data.py`. Skripta preuzima predmemoriju Narodnih novina i iz nje
izrađene pročišćene tekstove, provjerava ih i raspakira na njihova mjesta. Izvor: Narodne novine
(narodne-novine.nn.hr), službeni tekstovi; podaci EUR-Lexa (© Europska unija).

## Kako sudjelovati

Najprije pročitajte [`AGENTS.md`](AGENTS.md): ondje su pravila (bez obraćanja tijelima vlasti, Narodne novine samo iz
predmemorije, samo standardna biblioteka Pythona) i opis ploče zadataka u mapi `tasks/`, na kojoj se posao preuzima
prije početka. Vrijedi jednako za ljude i za AI agente.

## Licenca

Kod: MIT ([`LICENSE`](LICENSE)). Izvješća, nalazi i podaci: CC BY 4.0 ([`LICENSE-CONTENT.md`](LICENSE-CONTENT.md)).
Tekstovi Narodnih novina i EUR-Lexa zadržavaju vlastite uvjete.

## In English

This project (*Review of Croatian Legislation*, formerly `hr-tax-formal`) checks Croatian bylaws published in Narodne
novine against the laws that authorise them, the Constitution and EU law. Language models read 2,738 bylaws, mostly in
order of risk, out of about 6,700 apparently in force, and 1,439 of them have at least one confirmed defect: 2,588
findings, 1,126 of high severity. A separate model tried to refute each finding (except some lower-severity findings of
the first pilot, which two models reported independently), and a script checked every quote. This is
research, not legal advice, and some findings will be wrong. The shares must not be read as shares of all bylaws.

A second part compares 193 laws that transpose EU directives with 484 EU acts: 554 findings, 118 of high severity
([`appendix_F_eu.md`](hier/out/report/appendix_F_eu.md)). A model acting for the state also tried to knock down 180 of them, every high one
included: none fell, 46 were narrowed.

The [report](hier/out/report/REPORT.md) and the reasoning of every finding
([`appendix_A_bylaws.md`](hier/out/report/appendix_A_bylaws.md)) are in English; the instructions are in Croatian. Error
reports in English are welcome.
