# Proširena sadržajna recenzija: jedan recenzent po propisu

Isti zadatak, pravila i oblik izlaza kao u `hier/review/PILOT_BRIEF.md` (najprije pročitajte tu datoteku). Razlike:

- Ulazi su u `hier/review/scale/<yyyy_n_m>/` (iste datoteke kao u mapama pilota), a uz njih je
  `hier/review/scale/ustav_excerpt.txt`.
- Vi ste jedini recenzent ovih propisa. Sve što ocijenite kao `sigurno` ili `argument` uz ozbiljnost `medium` ili `high`
  ide arbitru, koji će to nastojati opovrgnuti. Zato:
  - prije tvrdnje da u zakonu nečega nema provjerite njegove izmjene (`law_<slug>_acts.txt`, zatim `nn.html(eli)`);
  - provjerite daje li ovlast drugi zakon (ZUP, ZUS, zakon o provedbi GDPR-a, posebni zakoni navedeni u preambuli);
  - citate prije upisivanja skriptom provjerite prema tekstu `nn.html(eli)`.
- Ne otvarajte `hier/gold/` ni izlazne mape drugih recenzenata.
- Za pomoćne skripte koristite vlastitu mapu `hier/review/scratch/<your batch id>/`; osim u izlaznu datoteku nigdje
  drugdje ne pišite.
- Izlazni JSON upišite na putanju iz zadatka. Završite brojem po ozbiljnosti i sigurnosti te s 3 najjača nalaza, svaki u
  jednom retku.
