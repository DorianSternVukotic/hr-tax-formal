# Napomena arbitrima u recenziji po zakonu

Slijedite `hier/review/ADJ_BRIEF.md`, uz ove razlike:

- Svaki redak ima samo jednog recenzenta (`a`; `b` je null), i to na slabijem modelu nego u ranijim krugovima. Očekujte
  više grešaka: krivo pročitane ovlasti, previđene izmjene, citate koji tvrdnju ne dokazuju. Budite barem jednako strogi
  kao u pilotu. Do vas dolaze samo nalazi medium i high.
- Izvorni tekstovi su u `hier/review/lawgroup/<batch>/`: svaki zakon koji daje ovlast jedanput u korijenu paketa (današnji
  pročišćeni tekst, UNVERIFIED, i popis njegovih akata u NN-u) i po jedna mapa za svaki propis. K tome `nn.html(eli)`.
- Najprije provjerite je li propis danas još na snazi (2026-12-05): zakoni stavljaju propise izvan snage u završnim
  odredbama ("prestaje važiti Pravilnik o ..."), zamjenjuju ih kasniji propisi, a jednokratni akti su potrošeni. Ako je
  stavljen izvan snage ili potrošen, odluka je REJECTED s razlogom "repealed by <eli>" ili "lapsed: ...".
- Retci vrste `lapse_claim`: recenzent tvrdi da je propis stavljen izvan snage ili je prestao vrijediti i nije ga
  recenzirao. Tu tvrdnju provjerite u tekstovima NN-a. Upišite uobičajeni objekt s odlukom CONFIRMED ako propis doista
  više nije na snazi (stavljen izvan snage, zamijenjen ili potrošen), REJECTED ako je još na snazi, i dodajte polje
  `"status": "repealed|lapsed|orphan|in_force"`. "orphan" = pravna osnova mu je brisana ili stavljena izvan snage, ali
  propis ništa nije stavilo izvan snage niti ga koja prijelazna odredba održava: tada u `reason` navedite i nameće li još
  dužnosti ili ograničava prava (to je samo po sebi nedostatak u hijerarhiji). Za odbijenu tvrdnju o prestanku u `reason`
  napišite da propis još treba recenzirati.
- Našim pročišćenim tekstovima zakona mogu nedostajati izmjene; provjerite izmjene u NN-u.
- Ne otvarajte druge recenzije ni odluke arbitara (`scale_out/`, `pilot_out/`, `adjudicate/`, `scale_adjudicate/`,
  `verdicts_h/`, druge `lawgroup_adjudicate/out_*`), `hier/out/report/` ni `hier/gold/`. Za neke od ovih propisa postoje
  ranije recenzije; vaša odluka o njima mora biti neovisna.
- Pomoćne skripte pišite samo u `hier/review/scratch/adj_<batch>/`, alatom Write (bash heredoc ovdje kvari obrnute kose
  crte).
