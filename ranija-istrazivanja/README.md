# Ranija istraživanja

Prvi dio projekta, iz prosinca 2026.: hrvatsko porezno pravo zapisano u formalnom jeziku, tako da računalo provjerava gdje
tekst zakona ne radi. **Ovo nisu nalazi o podzakonskim propisima**; oni su u
[`hier/out/report/`](../hier/out/report/).

| Mapa | Sadržaj |
|---|---|
| [`findings/REPORT.md`](findings/REPORT.md) | Izvješće (na engleskom): greške u izradi poreznih propisa, provjera modela, pragovi na kojima dodatna zarada osiromašuje kućanstvo, usporedba oblika poslovanja. Uz njega su izračuni u JSON-u |
| `lean/` | Model i dokazi u jeziku Lean 4, uključujući potvrde za greške iz pregleda svih zakona (`sweep/`) |
| `model/` | Skripte koje parametre modela izvlače iz teksta zakona |
| `oracles/` | Službeni primjeri izračuna Porezne uprave na kojima je model provjeren |
| [`literature/LITERATURE.md`](literature/LITERATURE.md) | Pregled literature, nomotehničkih pravila i sudske prakse (na engleskom) |

Provjera dokaza (Lean 4 v4.35.0, nekoliko minuta), iz mape `ranija-istrazivanja/lean`:

```
lake build
```
