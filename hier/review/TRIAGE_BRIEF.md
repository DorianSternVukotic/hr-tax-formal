# Trijaža: ukloniti nalaze koje tekstovi jasno opovrgavaju

Istraživački projekt o hrvatskim podzakonskim propisima (hijerarhija propisa). Radite samo iz lokalne predmemorije
(`NN_OFFLINE=1`; vidi odjeljak »Priprema« u `hier/review/BRIEF.md`). Bez zahtjeva prema mreži; ne obraćajte se nikome.

Recenzent je propise pročitao prema njihovu zakonu i prijavio nalaze. O njima poslije odlučuje skupi arbitar. Vaš je
posao jeftiniji i uži: **pronađite nalaze koje citirani tekst jasno opovrgava**, da arbitar na njih ne troši vrijeme. Sve
ostalo prolazi nepromijenjeno. Stvaran nedostatak koji ovdje pogrešno odbijete trajno je izgubljen, zato odbijajte samo iz
niže navedenih razloga, uz citat odlučujućeg teksta.

## Ulaz

JSON popis redaka `{key, bylaw, kind, a}` (`a` = nalaz recenzenta). Izvorni tekstovi za ključ `Gxx-nn`:
`hier/review/lawgroup/Gxx/` (zakon u korijenu: `law_<slug>_today_UNVERIFIED.txt`, `law_<slug>_acts.txt`,
`law_<slug>_SHAKY.txt` ako postoji; po jedna mapa za svaki propis), a uz njih `nn.html(eli)` za svaki akt NN-a i
`data/nn_index.jsonl` za traženje akata po naslovu. Našim pročišćenim tekstovima mogu nedostajati izmjene (vidi SHAKY):
citirajte sam akt NN-a.

## Razlozi za REJECT (samo ovi)

1. **Nije na snazi**: propis ili odredba stavljeni su izvan snage, zamijenjeni ili potrošeni (jednokratno, protekla
   godina). Citirajte tekst koji ih stavlja izvan snage ili zamjenjuje ili odredbu zbog koje su potrošeni.
2. **Ovlast postoji**: zakon (bilo koji članak, ne samo onaj koji je recenzent naveo) ili drugi zakon naveden u preambuli
   propisa izričito predviđa ono za što nalaz kaže da nema osnovu. Citirajte ga.
3. **Ponavlja zakon**: propis ponavlja ono što zakon (ili ZUP / ZUS) i sam kaže. Citirajte zakon.
4. **Ispravljeno ili promijenjeno**: kasnija izmjena propisa ili zakona uklonila je sukob. Citirajte je.
5. **Krivo pročitano**: tekst propisa ne kaže ono što nalaz tvrdi. Citirajte propis.

Sve ostalo je **PASS**: pitanja prava EU-a (tekstova EU-a nema u predmemoriji), ozbiljnost, politika, »vjerojatno je u
redu«, dvojba i svaki slučaj u kojem bi vam umjesto citata trebala prosudba. Niste li sigurni, PASS.

## Izlaz

JSON popis, jedan objekt po ulaznom retku, isti `key`:

```
{"key": "...", "decision": "REJECT|PASS", "ground": "1-5 or null",
 "eli": "<akt s odlučujućim tekstom ili null>", "provision": "čl. X st. Y",
 "quote": "<točan tekst iz NN-a, najviše 300, ili null>", "reason": "<1-3 rečenice na engleskom>"}
```

Svaki citat prije upisivanja skriptom doslovno provjerite prema `nn.html(eli)`. Pomoćne skripte samo u
`hier/review/scratch/<your task folder>/`, napisane alatom Write (bash heredoc kvari obrnute kose crte).
Ne otvarajte odluke arbitara (`hier/review/lawgroup_adjudicate/out_*`, `adjudicate/`, `scale_adjudicate/`,
`verdicts_h/`), `hier/out/report/` ni `hier/gold/`.
Završite brojem po odluci i razlogu.
