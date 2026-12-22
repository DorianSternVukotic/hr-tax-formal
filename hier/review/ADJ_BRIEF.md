# Upute arbitru: odluka o spornim i najvažnijim nalazima

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst.
**Bez živih zahtjeva prema narodne-novine.nn.hr**: radite samo iz lokalne predmemorije (`NN_OFFLINE=1`, vidi odjeljak
»Priprema« u `hier/review/BRIEF.md`).

Dva recenzenta neovisno su provjerila iste podzakonske propise prema zakonima na kojima počivaju, prema Ustavu i pravu
EU-a (upute: `hier/review/PILOT_BRIEF.md`). Za svaki propis dobivate nalaze o kojima treba odlučiti:

- **single**: prijavio ga je samo jedan recenzent (drugi nije);
- **agreed-high**: prijavila su ga oba, a jedan mu je dao visoku ozbiljnost.

Ulaz: `hier/review/adjudicate/<batch>.json`, popis redaka `{key, bylaw, kind, a, b}` (`a` i `b` su nalazi recenzenata;
jedan može biti null). Izvorni tekstovi: `hier/review/pilot/<yyyy_n_m>/` i `nn.html(eli)`.

## Za svaki redak

1. **Sami ponovno pročitajte odredbe** u HTML-u NN-a: odredbu podzakonskog propisa i odredbu zakona kakva je vrijedila na
   datum propisa i kakva vrijedi danas, uključujući svaku izmjenu (našim pročišćenim tekstovima mogu nedostajati izmjene,
   a zakoni se mijenjaju i unutar drugih zakona).
2. **Svojski nastojte opovrgnuti nalaz.**
   - Postoji li druga ovlast u tom zakonu ili u drugom (ZUP, ZUS, GDPR)?
   - Je li »uvjet« zapravo samo postupovna pojedinost?
   - Definira li zakon taj pojam?
   - Ispravlja li to kasniji akt?
   - Navodi li propis samo riječi zakona?
3. **Odlučite**:
   - CONFIRMED: nedostatak u hijerarhiji propisa koji bi sud ili Ustavni sud mogao prihvatiti, vezan uz točan tekst.
   - REJECTED: nema nedostatka, ili je to izbor unutar ovlasti, ili stil.
   - UNSURE: ovisi o činjenicama kojih u tekstovima nema (npr. postoji li neobjavljena odluka); napišite kojima.
4. Instruktivni rokovi (zakašnjelo donošenje propisa) nisu nedostatak samog propisa; upišite ih kao REJECTED s razlogom
   "instructional deadline", osim ako je kašnjenje ostavilo pravnu prazninu koju nalaz pokazuje.
5. Ozbiljnost, ako je potvrđeno:
   - **high**: bez zakonske osnove ograničava pravo, nameće obvezu, naknadu ili sankciju ili ukida pravni lijek;
   - **medium**: stvaran sukob koji utječe na primjenu pravila;
   - **low**: pogrešno upućivanje ili unutarnja nedosljednost koju čitatelj razriješi.

## Izlaz

JSON popis upišite na putanju iz zadatka, jedan objekt po ulaznom retku:

```
{"key": "...", "bylaw": "yyyy/n/m", "verdict": "CONFIRMED|REJECTED|UNSURE",
 "confidence": "sigurno|argument|pitanje", "severity": "high|medium|low|null",
 "category": "...", "bylaw_provision": "čl. X st. Y", "bylaw_quote": "<točno, najviše 300>",
 "law_provision": "...(eli)", "law_quote": "<točno, najviše 300>",
 "reason": "<2-5 rečenica na engleskom: zašto potvrđeno ili odbijeno; navedite odlučujući tekst>",
 "one_line": "<jedna rečenica na jednostavnom engleskom za čitatelja koji nije pravnik>"}
```

Citati moraju biti točan tekst iz NN-a. Prije upisivanja provjerite ih skriptom. Završite brojem po vrsti odluke i s 5
najjačih potvrđenih nalaza, svaki u jednom retku.
