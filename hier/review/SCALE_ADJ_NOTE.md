# Napomena arbitrima u proširenoj recenziji

Slijedite `hier/review/ADJ_BRIEF.md`, uz ove razlike:

- Svaki redak ima samo jednog recenzenta (`a`; `b` je null). Drugog recenzenta nije bilo, pa ste vi jedina provjera.
  Budite barem jednako strogi kao u pilotu.
- Izvorni tekstovi su u `hier/review/scale/<yyyy_n_m>/` (ne u `pilot/`), a uz njih `nn.html(eli)`.
- Najprije provjerite je li propis još na snazi: zakoni mogu propise staviti izvan snage u završnim odredbama ("prestaje
  važiti Pravilnik o ..."), a mogu ih zamijeniti i kasniji propisi. Ako je propis stavljen izvan snage prije današnjeg
  dana (2026-12-04), odluka je REJECTED s razlogom "repealed by <eli>", osim ako je nedostatak prouzročio štetu dok se
  propis primjenjivao i nalaz to navodi (tada CONFIRMED s ozbiljnošću najviše medium, uz riječ "historical").
- Našim pročišćenim tekstovima zakona mogu nedostajati izmjene; provjerite izmjene u NN-u.
- Pomoćne skripte pišite samo u `hier/review/scratch/<your batch id>/`, alatom Write (bash heredoc ovdje kvari obrnute
  kose crte).
