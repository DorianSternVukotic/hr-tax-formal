# Provjera: odluke Ustavnog suda i odredbe s povratnim djelovanjem naspram zakonodavca

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst.
**Bez živih zahtjeva prema narodne-novine.nn.hr**: radite samo iz lokalne predmemorije (`NN_OFFLINE=1`; priprema je u
`hier/review/BRIEF.md`). Za skripte koristite vlastitu mapu `hier/review/scratch/<your pack id>/`.

Ulaz: `hier/review/<pack>.json`, popis kandidata s poljima `id` i `check`:

- **U1_lapsed_without_replacement**: Ustavni sud ukinuo je odredbe (ili cijeli akt) s odgodom ("prestaju važiti s danom
  ..."), a naša pretraga nije našla akt zakonodavca (ili donositelja, kod podzakonskih propisa) koji ih je do tog datuma
  zamijenio.
  Pitanja: jesu li odredbe prestale vrijediti? Je li zamjena objavljena prije tog datuma? Ako je zakasnila, koliko je
  trajala praznina i što je ostalo neuređeno? I zamjena objavljena poslije znači prazninu (datum iz odluke obvezuje).
- **U2_reenacted / U2_reenacted_bylaw**: nakon ukidanja zakonodavac ili donositelj ponovno je donio isto ili u bitnome isto
  pravilo. Ukinuti tekst usporedite s novim i s razlozima Suda. Nedostatak je ponovno donošenje ukinutog pravila bez
  uklanjanja razloga ukidanja (Ustavni zakon o Ustavnom sudu čl. 31, 77).
- **U3_corpus_not_applied**: naš korpus još prikazuje ukinuti tekst. To je provjera **naših** podataka, a ne
  zakonodavstva. Potvrdite da je ukidanje nastupilo i kratko to napišite; odluka DATA_ONLY.
- **U4_warning**: Sud je zakonodavcu uputio upozorenje ili nalog (npr. "nalaže se", "upozorava se", rok). Je li po njemu
  postupljeno? Kojim aktom i kada?
- **R_retroactive**: odredba zakona stupa na snagu ili se primjenjuje od datuma prije objave. Ustav čl. 90 st. 4–5: nema
  povratnog djelovanja, osim pojedinih odredaba zakona iz posebno opravdanih razloga. Pitanja: je li riječ o cijelom aktu
  ili o pojedinim odredbama? Opterećuje li koga (smanjuje pravo, nameće dužnost ili davanje) ili samo pogoduje? Je li
  odredba danas još na snazi? Je li o njoj odlučivao Ustavni sud (spremljene odluke pretražite po nazivu zakona i broju
  NN-a)?

Odluke: tražite ih u `data/nn_index.jsonl` (naslovi "Odluka Ustavnog suda ..." / "Rješenje Ustavnog suda ...", često samo
broj predmeta) i u `hier/out/usrh_decisions.json` (izdvojene točke izreke). Razloge odluke pročitajte u `nn.html(eli)`.

## Izlaz

JSON popis upišite na putanju iz zadatka, jedan objekt po kandidatu:

```
{"id": "...", "verdict": "CONFIRMED|FIXED_LATER|FALSE_POSITIVE|DATA_ONLY|UNSURE",
 "severity": "high|medium|low|null", "decision": "eli or null", "act": "eli of the affected act",
 "gap": "yyyy-mm-dd..yyyy-mm-dd or null", "fixed_by": "eli or null",
 "quote": "<točan tekst iz NN-a, najviše 300>", "explanation": "<2-5 rečenica na engleskom>",
 "one_line": "<jedna rečenica na engleskom za čitatelja koji nije pravnik>"}
```

Ozbiljnost: high = pravna praznina u pravima, izborima, porezima ili sankcijama ili ponovno doneseno ukinuto pravilo;
medium = praznina ili povratno opterećenje ograničenog opsega; low = formalno. Citati moraju biti točan tekst iz NN-a,
provjeren skriptom. Završite brojem po vrsti odluke i najjačim stavkama, svaka u jednom retku.
