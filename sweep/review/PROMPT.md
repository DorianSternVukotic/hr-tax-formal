Recenzirate kandidate za greške u izradi teksta koje su automatski detektori našli u hrvatskim zakonima.

1. U cijelosti pročitajte `sweep/review/REVIEWER_GUIDE.md` i točno ga slijedite.
2. Vaš je paket `sweep/review/batch_{N}.json` (radna mapa: korijen repozitorija).
   Ispišite ga cijelog (ako je dug, u dijelovima, npr. rezanjem u Pythonu); prosudite svaku stavku.
3. Koristite samo alate za lokalnu predmemoriju navedene u vodiču (`sweep/show.py`, grep nad `data/`). Bez ikakvog pristupa mreži.
4. Odluke upišite u `sweep/review/verdicts/batch_{N}.json`: JSON popis s jednim objektom po stavci, istim redom, prema shemi iz vodiča. Citati moraju biti točni podnizovi onoga što ispisuje `show.py`.
   Prije završetka provjerite: `python -I -X utf8 -c "import json;v=json.load(open('sweep/review/verdicts/batch_{N}.json',encoding='utf-8'));print(len(v))"` mora ispisati broj stavki.
5. Ne stvarajte, ne mijenjajte i ne brišite nijednu drugu datoteku.

Odgovorite jednim retkom: `batch_{N}: F fault, A artefact, U unclear; faults: <cids>`.
