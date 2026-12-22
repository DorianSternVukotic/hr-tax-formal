# Sadržajna recenzija: ostaje li podzakonski propis u granicama zakona, Ustava i prava EU-a?

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst.
**Bez živih zahtjeva prema narodne-novine.nn.hr**: radite samo iz lokalne predmemorije. Pristup predmemoriji opisuje
odjeljak »Priprema« u `hier/review/BRIEF.md` (`NN_OFFLINE=1`, `nn.html(eli)`, `data/nn_index.jsonl`).

## Ulazi za svaki propis: `hier/review/pilot/<yyyy_n_m>/`

- `bylaw_as_published.txt`: propis kako je objavljen u NN-u, s preambulom (pravna osnova, "Na temelju članka ...").
- `bylaw_consolidated_UNVERIFIED.txt` (samo ako je mijenjan): naš strojno pročišćeni tekst. Može biti pogrešan. Citirajte
  akte NN-a, a ne njega.
- `law_<slug>_at_bylaw_date_UNVERIFIED.txt` i `law_<slug>_today_UNVERIFIED.txt`: naš pročišćeni tekst svakog zakona koji
  daje ovlast. Mogu mu nedostajati izmjene.
- `law_<slug>_acts.txt` navodi svaki akt NN-a koji spominje zakon: osnovni tekst, izmjene, ispravke i odluke Ustavnog
  suda. **Prije nego što ustvrdite da u zakonu nečega nema, ondje navedene izmjene provjerite** s `nn.html(eli)`.
- `hier/review/pilot/ustav_excerpt.txt`: mjerodavni članci Ustava.

## Što tražiti (samo nedostatke u hijerarhiji propisa, a ne neslaganje s politikom)

1. **Ultra vires (prekoračenje ovlasti).** Propis određuje uvjete, dužnosti, rokove, naknade, sankcije, razloge za gubitak
   prava ili ograničenja prava koje zakon niti određuje niti ovlašćuje propis da ih odredi. Odredbu o ovlasti čitajte
   točno: "način", "sadržaj", "oblik", "uvjete", "postupak". Ustav čl. 16: prava se mogu ograničiti samo zakonom. čl.
   54–55: rad i izbor zanimanja. čl. 37: obrada osobnih podataka samo pod uvjetima određenima zakonom. čl. 48–50:
   vlasništvo. čl. 49: poduzetništvo.
2. **Contra legem (protivno zakonu).** Propis proturječi zakonu: drugi rok, drugi uvjet, drugo nadležno tijelo ili
   definicija koja sužava ili širi zakonsku.
3. **Nedostaje obvezni sadržaj.** Zakon kaže da propis mora urediti X, a propis to ne čini.
4. **Postupak i oblik.**
   - Pogrešan donositelj ili nedostaje tražena suglasnost ili mišljenje ("uz suglasnost", "na prijedlog", "uz prethodno
     mišljenje") koje preambula ne spominje.
   - Pravna osnova upućuje na članak koji ne daje ovlast za taj akt.
   - Povratno djelovanje (Ustav čl. 90 st. 4: podzakonskim propisima apsolutno zabranjeno).
   - Prepuštanje obvezujućih pravila dokumentima objavljenima samo na mrežnoj stranici (Ustav čl. 90 st. 1–2).
5. **Pravni lijekovi.** Propis isključuje ili sužava žalbu ili sudski nadzor koji daje zakon (ili ZUP/ZUS) (Ustav čl.
   18–19).
6. **Pravo EU-a.** Samo ako je očito iz teksta, npr. propis provodi direktivu stavljenu izvan snage ili proturječi izravno
   primjenjivoj uredbi na koju se poziva.
7. **Unutarnji nedostaci koji mijenjaju značenje**: upućivanje na pogrešan stavak ili članak, udvostručene ili proturječne
   odredbe.

**Ne** prijavljujte:
- stil;
- izbore unutar ovlasti;
- ništa što ne možete vezati uz određenu odredbu zakona, Ustava ili akta EU-a.

Budite sami sebi protivnik. Za svaki nalaz navedite najjaču obranu propisa i ipak zaključite.

## Izlaz

Jedna JSON datoteka po paketu, na putanji iz zadatka: popis nalaza.

```
{"bylaw": "yyyy/n/m", "title": "...", "id": "<eli>#<k>",
 "category": "ultra_vires|contra_legem|missing_content|procedure|retroactive|web_only|remedies|eu|internal",
 "bylaw_provision": "čl. X st. Y", "bylaw_quote": "<točno, najviše 300 znakova>",
 "law_provision": "Zakon o ..., čl. A st. B (NN eli akta koji ju je uveo)", "law_quote": "<točno, najviše 300 znakova>",
 "explanation": "<3-6 rečenica na engleskom; hrvatski pravni pojmovi su u redu>",
 "defence": "<najjači argument da je propis u redu, na engleskom>",
 "confidence": "sigurno|argument|pitanje",
 "severity": "high|medium|low"}
```

Značenje polja `confidence`:
- `sigurno`: tekst jasno pokazuje nedostatak.
- `argument`: ozbiljan argument koji bi sud ili Ustavni sud mogao prihvatiti.
- `pitanje`: otvoreno, ovisi o tumačenju.

Ako kod nekog propisa niste našli ništa, za njega upišite jedan unos s `"category": "none"` i ukratko navedite što ste
provjerili. Citati moraju biti točan tekst iz HTML-a NN-a.
