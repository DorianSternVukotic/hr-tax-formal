# Upute recenzentu: provjera strojno pronađenih kandidata (pregled hrvatskih propisa)

Istraživački projekt. Ne obraćajte se nikome, ništa ne objavljujte i nijednoj usluzi ne šaljite nikakav tekst.
**Bez živih zahtjeva prema narodne-novine.nn.hr**: radite samo iz lokalne predmemorije.

## Priprema

Python pokrećite kao `NN_OFFLINE=1 python -I -X utf8 script.py` iz korijenske mape repozitorija (`python3` ondje gdje je
`python` Python 2; na Windowsima koristite Git Bash). Tekstovi dolaze iz `tools/get_data.py` (vidi AGENTS.md, odjeljak 5).
U skriptama: `sys.path[:0] = ["ingest", "hier", "sweep", "audit"]`, zatim:

- `import nn, parse`
- `nn.html(eli)`: HTML akta iz NN-a, npr. `nn.html("2026/87/1100")`. Ako akt nije u predmemoriji, javlja
  FileNotFoundError.
- `parse.parse_act(html, eli)` vraća `{title, articles: [{num, heading, paras}]}`.
- `parse.parse_amending(html, eli)` vraća upute iz izmjena i dopuna.
- `data/nn_index.jsonl`: svaki akt NN-a kao `{eli, title}`, 1990.–2026. Sve izmjene zakona tražite po naslovu (npr.
  naslovi koji sadrže "Zakona o proračunu").
- `sweep/corpus/<slug>/versions/<date>.json`: **naš** pročišćeni tekst zakona, a `sources.json` navodi akte koje smo
  primijenili. **Ne vjerujte mu.** Nedostaju mu izmjene preimenovanih zakona i neke neuspjele upute. Uvijek potvrdite u
  aktima NN-a.
- `hier/common.py` ima pomoćne funkcije: `law_text(slug)`, `sources(slug)`, `labelled(paras)`.
- Akti EU-a: `hier/eurlex.py` ima `lookup([celex, ...])`, koji Uredu za publikacije EU-a šalje samo brojeve CELEX.
  Rezultati se spremaju, a broj upita je ograničen. Koristite ga štedljivo, samo da utvrdite na koji se akt misli.

## Za svakog kandidata u vašem paketu

1. **Pronađite tekst u NN-u kako je objavljen.** Utvrdite koji je akt (osnovni zakon ili izmjena) uveo navedene riječi.
   Navedite njegov ELI i članak.
2. **Provjerite vrijedi li i danas** (2026-12-04). Pregledajte svaku kasniju izmjenu tog zakona u `nn_index.jsonl`,
   uključujući one koje naš korpus nema. Pogledajte i odluke Ustavnog suda o njemu ako su u predmemoriji. Ako ga je
   kasniji akt ispravio, odluka je FIXED_LATER, uz taj ELI.
3. **Pokušajte ga opovrgnuti.** Pretpostavite da detektor griješi dok tekst ne dokaže suprotno. Opravdano ponavljanje,
   namjerna riječ, upućivanje koje zakon rješava na drugom mjestu: sve je to FALSE_POSITIVE.
4. **Procijenite ozbiljnost.**
   - high: mijenja prava, dužnosti, sankcije ili pravnu sigurnost, npr. kaznena odredba koja upućuje na pogrešan akt
     EU-a ili cijeli zakon s povratnim djelovanjem.
   - medium: stvaran nedostatak koji čitatelj uz trud može razriješiti.
   - low: površinska greška, npr. tipfeler ili zastario naziv koji zakon rješava općom odredbom.

## Izlaz

JSON popis upišite na putanju navedenu u zadatku. Jedan objekt po kandidatu:

```
{"id": "...", "verdict": "CONFIRMED|FIXED_LATER|FALSE_POSITIVE|UNSURE", "severity": "high|medium|low|null",
 "eli_source": "yyyy/n/m", "article": "čl. X st. Y", "quote": "<točan tekst iz NN-a, najviše 300 znakova>",
 "fixed_by": "eli or null", "explanation": "<2-4 rečenice na engleskom; hrvatski pravni pojmovi su u redu>",
 "fix_suggestion": "<kratko>"}
```

Citate prepišite točno iz HTML-a NN-a, a ne iz našeg korpusa. Završite kratkim sažetkom: broj po vrsti odluke i sve
sustavno što ste primijetili.
