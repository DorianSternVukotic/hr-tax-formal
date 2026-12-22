# Literature, official rules and case law for the drafting-fault sweep

*Notes of 3 December 2026 for `sweep/REPORT.md` (§1, §4). Read-only research: nothing was posted, filed or sent, and no one was contacted. Quotes are kept under 25 words.*

**Sources.** Each source is marked by how it was read:
- **[NN cache]**: read from the project's own NN cache with `sweep/show.py`.
- **[fetched]**: opened by me in this pass.
- **[helper]**: opened by a helper agent in this pass. I re-checked two of these (Lexifina and Colombo et al.); the rest are as it reported them.
- **[project court check]**: a court decision that the project's parallel court check (`courts/`) had already downloaded. I read only the local copy.

---

## Key points

1. **Renumbering.** The Sabor's drafting rules (NN 74/15) *require* renumbering after a stavak is inserted or deleted, and after a točka is inserted (čl. 55). For a deleted točka they allow either keeping the gap or renumbering expressly (čl. 66 st. 4). Articles must *not* be renumbered (čl. 54, 66 st. 5). So the renumbering in NN 151/25 was permitted and correctly worded. **The rules contain no explicit duty to update cross-references elsewhere in the law.** This gap is the main reason our dominant fault type exists. EU and German manuals do contain such a duty (§2.4).
2. **Our Zakon o Poreznoj upravi finding is an artefact.** (REPORT §2.5 now records this too; the drafting-rule analysis in §1.5 agrees.)
   - The Zakon o plaćama u državnoj službi i javnim službama (NN 155/23, čl. 52 st. 1 t. 4) repealed ZPU čl. 19 st. 6 with effect from 1 March 2024.
   - So when NN 152/24 added new stavci 6–8 on 1 January 2025, the old stavak 6 was no longer in force.
   - So finding S-Ca078d1e8 ("two stavci 6 in force") is not a live duplicate. Our consolidator does not apply partial repeals made by *other* laws (see §1.6).
3. **A court has already noticed one of our faults.**
   - The Općinski prekršajni sud u Splitu (Pp-10445/2024-13, 8 October 2026, not final) acquitted under Zakon o gospodarenju otpadom čl. 166 st. 1. It held that the provision "postaje neprimjenjiva" (becomes inapplicable) because it points to non-existent stavci of čl. 184.
   - Two other first-instance courts convicted under the same provision (§3.1).
4. **The Constitutional Court has said a lot about the underlying problem**, though not in a case exactly like ours:
   - two reports to the Sabor on renumbering and consolidated texts (U-X-80/2005 and U-X-1435/2011);
   - the precision test of U-I-722/2009;
   - the 2024 annulment of a penal provision that did not say which conduct it punished (U-I-4598/2017).

   I found no published Visoki prekršajni sud or Vrhovni sud decision on a penal provision citing a deleted article.
5. **Literature.** Croatian scholarship describes faults like ours qualitatively, most fully Đerđa & Antić (2017), but no Croatian study counts them. Internationally, two counts are comparable to ours: Colombo et al. (2024, Italy, 144 citations of repealed articles) and Lexifina (2026, US Title 26, 138 faults).

---

## 1. Official drafting rules

### 1.1 The instruments

| Instrument | Where | Status |
|---|---|---|
| **Jedinstvena metodološko-nomotehnička pravila za izradu akata koje donosi Hrvatski sabor** ("Pravila") | NN 74/2015-1410, in force 1 September 2015. https://narodne-novine.nn.hr/clanci/sluzbeni/2015_07_74_1410.html [fetched] | The ELI metadata (https://narodne-novine.nn.hr/eli/sluzbeni/2015/74/1410/json-ld) lists no amending act [fetched]. I found no later version. |
| **Poslovnik Hrvatskoga sabora** | NN 81/13, https://narodne-novine.nn.hr/clanci/sluzbeni/2013_06_81_1709.html [fetched]. Article numbers checked against the 2020 consolidated text: https://www.sabor.hr/sites/default/files/uploads/inline-files/PROCISCENI_POSLOVNIK_HS_2020.pdf [fetched] | Amended by NN 113/16 … 86/23. The articles cited below are unchanged in the 2020 text. |
| **Poslovnik Vlade** (excerpt, čl. 28–32, version NN 154/11, 121/12, 7/13) | https://zakonodavstvo.gov.hr/UserDocsImages//arhiva//Poslovnik%20Vlade%20Republike%20Hrvatske%20-%20%C4%8Dl.%2028.-32..pdf [fetched] | Only this older excerpt was read. |
| **Uredba o Uredu za zakonodavstvo** | NN 8/2025-56, https://narodne-novine.nn.hr/clanci/sluzbeni/2025_01_8_56.html [fetched] | Current. |
| Government drafting manual ("Priručnik za izradu propisa") | — | **Not found.** I found no Croatian government drafting manual. The Ured za zakonodavstvo applies the Pravila. The Uredba o procjeni učinaka propisa and the Zakon o instrumentima politike boljih propisa (NN 155/23) deal with impact assessment, not drafting technique. |

**How the instruments connect:**
- **Who must follow the Pravila.** Poslovnik HS čl. 174 requires every bill to comply with them: "mora biti izrađen u skladu s jedinstvenim metodološko-nomotehničkim pravilima". The same article requires the bill to reproduce the text of the provisions it amends.
- **Who interprets them.** Pravila čl. 68 gives the Odbor za zakonodavstvo the power to interpret the Pravila. Poslovnik HS čl. 62 makes it responsible for "jedinstvenu pravnu tehniku".
- **Government drafts.** Poslovnik Vlade čl. 29 requires drafts to contain all parts the Poslovnik HS prescribes and to carry an opinion of the Ured za zakonodavstvo.
- **The Ured's mandate.** The Uredba o Uredu, čl. 2 st. 1, gives the Ured the task of applying "jedinstveno-nomotehnička pravila" when shaping Government drafts, and of preparing "ispravke tiskarskih pogrešaka" (corrections of printing errors).

### 1.2 The rules relevant to our faults (Pravila, NN 74/15)

**Renumbering versus letter suffixes**
- **čl. 54 st. 2** (inserted articles): an inserted article takes the number of the article it follows plus a letter: "Iza članka 6. dodaju se članci 6.a i 6.b".
- **čl. 54 st. 4** (why): the letter suffix is "nužno" because it keeps "postojeća numeracija članaka osnovnog propisa".
- **čl. 53 st. 2**: the same letter-suffix rule applies to inserted dijelovi, glave and poglavlja (e.g. "poglavlje III.a").
- **čl. 55 st. 1** (stavak added after the last one): "Iza stavka x. dodaje se stavak y. koji glasi:".
- **čl. 55 st. 2** (stavak inserted between existing ones):
  - the formula is "Iza stavka x. dodaje se novi stavak y." plus "Dosadašnji stavak y. postaje stavak z.";
  - "dakle vrši se renumeracija potonjeg ili potonjih stavaka";
  - this rule also applies "u slučaju brisanja bilo kojeg stavka prije zadnjega".
- **čl. 55 st. 3** (later changes to a renumbered stavak): "U dosadašnjem stavku y. koji postaje stavak z. …".
- **čl. 55 st. 4**: the same rules apply "na jednak način na dodavanje podstavaka, točaka i podtočaka". The wording covers *adding* točke; the deletion clause of st. 2 names only stavci.
- **čl. 66 st. 3–5** (deletions in a pročišćeni tekst):
  - a deleted article keeps its number, marked as deleted;
  - a deleted stavak, podstavak, točka or podtočka keeps its label, marked as deleted. Only "ako je propisano da sljedeća odredba dobiva njezino mjesto" does the text say "stavak x je brisan, a stavak y. postao je stavak x." (st. 4). So for parts of articles both a gap and express renumbering are lawful;
  - this shifting "ne smije se primijeniti na članke".

**Cross-references**
- **čl. 43 st. 1**: the form of an internal reference is "iz članka x. ovoga Propisa" or "iz stavka x. ovoga članka".
- **čl. 43 st. 3**: references to a provision that itself refers onwards are not acceptable.
- **čl. 43 st. 5**: a reference to another regulation gives its full title and NN number, and "nužno navesti i članke i njihove dijelove".
- **čl. 43 st. 6**: if the regulation referred to has been amended, the reference must also cite the amendments (and any authentic interpretation, Constitutional Court decision or pročišćeni tekst), with full title and NN number.
- **čl. 17 st. 3**: a grouped authorisation article must have "točnim pozivanjem na članke".
- **čl. 39 st. 1**: wording must be precise, with legal consequences that are "nedvojbeno jasne".
- **čl. 18 st. 2** (penal provisions): drafters must "posebno precizno odrediti … radnje koje čine prekršaj".
- **čl. 18 st. 3**: where a law imposes obligations, penal provisions are mandatory.
- **No rule on consequential updating.** No provision requires an amending act to update references elsewhere in the law when it deletes or renumbers a unit. Commentary has noticed the risk. Šamanić Matijević (2025, §2.2 below, p. 187) warns of the „lančanoj" posljedici (chain effect) that inserting a stavak has on references. She cites the *French* guide for this, not the Pravila.

**How amending instructions must quote the text**
- **čl. 52 st. 2 c)** (replacing words): »U članku x. stavku y. riječi: »a, b, c« zamjenjuju se riječima: »c, d, f«.
- **čl. 52 st. 3 c)** (deleting words): »… riječi: »a, b i c brišu se«.
- **čl. 52 st. 4**: the same forms apply to podstavci, točke and podtočke.
- **čl. 56 st. 1**: an addition is written as added "iza neke odredbe", which presupposes that the provision exists.
- **čl. 56 st. 2**: words are "zamjenjuju se"; "stavlja se" is wrong.
- **Verbatim quoting is presumed, not stated.** The rules imply that the quoted words are those of the text, but no rule says in so many words that the quote must be verbatim.
- **čl. 54 st. 3** (quotation marks when articles are inserted): the opening mark goes before the first inserted article and the closing mark after the last. Our five "quote closed too early" findings (REPORT §4.4) break this rule.
- **čl. 61 st. 1–2** (ispravak): a correction cures only differences between the signed and the published text. "Ispravkom se ne mogu otklanjati nedostaci uočeni u izvornom tekstu."
- **čl. 65 st. 2** (pročišćeni tekst): a consolidated text may not "ispravljati pogreške koje nisu ispravljene ispravkom propisa".

**Citation lists of NN issues**
- **čl. 51 st. 1**: article 1 of an amending act gives the full title of the law and the NN issue of the base text.
- **čl. 51 st. 3**: if the law has been amended before, article 1 must also list every earlier amending issue, including authentic interpretations, Constitutional Court decisions, pročišćeni tekst and "ispravak, ako je dan". The reason given: even a missing letter "može u biti značiti izmjenu smisla".
- **čl. 21 st. 2** (repeal clauses): "precizno navođenje broja službenog glasila", "radi osobite važnosti za pravnu sigurnost".
- **čl. 43 st. 5–6**: as above, for references to other laws.
- **čl. 64 st. 2 c)** (pročišćeni tekst): must list the NN issues of the base text and of all amendments.

**Pročišćeni tekst (consolidated text)**
- **What it is.** Pravila čl. 63:
  - the consolidated text "nije propis" (it is not a regulation; st. 2);
  - it is the "vjerodostojni izvor sadržaja propisa" and a "tehničko pomagalo" (st. 3).
- **When.** Pravila čl. 63 st. 4: "u pravilu" after larger amendments, "kada su ti propisi najmanje tri puta izmjenjeni ili dopunjeni".
- **Who.** Poslovnik HS čl. 62: the Odbor za zakonodavstvo "utvrđuje i izdaje pročišćene tekstove … kada su ti akti najmanje tri puta izmijenjeni ili dopunjeni".
- **Not a binding duty.** The Pravila say "u pravilu", and the Poslovnik is the Odbor's competence, not an enforceable obligation. Most heavily amended laws have no official consolidated text.
- **Content and form.** Pravila čl. 64–66: the numbering may not change (čl. 65 st. 4); each changed article carries a note of the NN issue that changed it (čl. 66 st. 1).
- **Related rule on frequency.** Pravila čl. 48 st. 3–4:
  - if more than half of the articles change, a new law should be passed;
  - "u pravilu nakon treće izmjene" a new law should be passed.

### 1.3 Mapping of our fault types to the rules

| Fault type (REPORT §1, §4) | Rule(s) it breaks | Notes |
|---|---|---|
| Reference left pointing to a deleted or renumbered article, stavak or točka | čl. 39 st. 1, čl. 43 st. 1 and 5; for penal provisions čl. 18 st. 2; for authorisations čl. 17 st. 3 | **No explicit consequential-amendment rule.** The fault breaks the general precision rules, not a specific instruction. Constitutional Court: U-X-1435/2011 t. 8.2 (§3.3). |
| Reference to a unit that never existed (wrong article or number) | čl. 39 st. 1, čl. 43 st. 1 and 5, čl. 18 st. 2 | Same as above. |
| Wrong unit level ("stavak" for "točka") | čl. 30 st. 1 (hierarchy članak › stavak › podstavak/točka › podtočka), čl. 43 st. 1 | |
| Amending instruction whose quoted words are not in the unit (near-miss) | čl. 52 st. 2 c), čl. 52 st. 3 c), čl. 56 st. 2 | Cannot be cured by ispravak (čl. 61 st. 2) or by a pročišćeni tekst (čl. 65 st. 2). The Constitutional Court says nobody may correct such slips without express authority (U-X-1435/2011 t. 8.2). |
| Amending instruction for a unit that does not exist (e.g. točka 15 of a 13-point list) | čl. 52 st. 2–4, čl. 56 st. 1 | |
| Duplicate labels (two articles 41, two stavci 13) | čl. 29 st. 4 ("redoslijedom"), čl. 30 st. 4, čl. 54 st. 2 and 4 (articles), čl. 55 st. 2 (stavci) | See §1.6 for the ZPU case. |
| Unbalanced quotation marks in multi-article insertions | čl. 54 st. 3, čl. 55 st. 1 | |
| Wrong or omitted NN issue in citation lists | čl. 51 st. 1 and 3, čl. 43 st. 5–6, čl. 21 st. 2 | Đerđa & Antić (2017) document the same fault (§2.2). |
| Misnamed law in a citation ("Zakon o zaštiti spašavanju") | čl. 43 st. 5 ("puni naziv"), čl. 50 st. 1 | |
| ELI metadata (wrong `amends`, missing `amended_by`) | **None.** The Pravila do not govern NN metadata. | No Croatian drafting rule found. ELI is an EU-level metadata standard; the Council conclusions on it were not opened in this pass. |
| Misspelt NN register titles | **None** directly; čl. 6 governs the title of the act itself, not register entries. | Register entries are NN d.d. metadata. |
| Penal provisions citing deleted obligations | čl. 18 st. 2–3, together with the above | Constitutional-law consequences: §3. |

### 1.4 Question 1: did the rules allow NN 151/25 to renumber točke in Zakon o reviziji čl. 19 st. 1?

**Yes. The rules allow it; they do not strictly require it for a deleted točka.**
- Pravila čl. 55 st. 2 requires renumbering when "bilo koji stavak prije zadnjega" is deleted. čl. 55 st. 4 extends the article to točke, but only "na dodavanje" (for additions).
- čl. 66 st. 4 assumes that a deleted točka either keeps its label or, where "propisano da sljedeća odredba dobiva njezino mjesto", is replaced by the next one. Express renumbering of točke is therefore lawful.
- NN 151/25 čl. 9 used exactly the prescribed form: "U članku 19. stavku 1. točka 1. briše se. Dosadašnje točke 2. do 6. postaju točke 1. do 5." [NN cache, 2025/151/2255].
- The Constitutional Court accepts renumbering when the amending act states it expressly: U-X-1435/2011, t. 5 and 6.2 (written about consolidated texts).
- **Corollary for REPORT §2.5** (four deletions of a točka without renumbering, set to "unclear"): the Pravila do not forbid a gap after a deleted točka (čl. 55 st. 4 speaks only of additions; čl. 66 st. 4 accepts a gap). "Unclear" or "no fault" is right for točke. A deleted *stavak* before the last without renumbering would depart from čl. 55 st. 2.
- Only *articles* must keep their numbers (čl. 54 st. 4; čl. 65 st. 4; čl. 66 st. 5).

**The fault is the failure to update čl. 19 st. 2** ("stavka 1. točaka 4. i 6."). The renumbering itself was correct. Several things should have caught it:
- The Government draft of 20 November 2025 reproduces the old čl. 19 text, *including* st. 2 with "točaka 4. i 6.", in its annex of provisions being amended (Poslovnik HS čl. 174). Source: https://vlada.gov.hr/UserDocsImages/2016/Sjednice/2025/Studeni/128_sjednica_VRH/128%20-%204.docx [fetched].
- In the same draft, articles 4, 8, 12, 15 and 16 fix stale references in čl. 14.b, 16, 47, 95 and 99, each "radi osiguranja usklađenosti i nomotehničke točnosti teksta". The drafters checked for consequential references but missed the one inside the article they renumbered.
- The note to article 9 (the renumbering) says the change achieves "nomotehnička jasnoća".

### 1.5 Question 2: what do the rules prescribe for NN 152/24 and Zakon o Poreznoj upravi čl. 19?

**If the old stavak 6 had still been in force**, the Pravila would have required renumbering:
- čl. 55 st. 2 requires "Iza stavka 5. dodaju se novi stavci 6., 7. i 8." followed by "Dosadašnji stavak 6. postaje stavak 9.";
- later references would then use the čl. 55 st. 3 form.

**But it was not in force.**
- Zakon o plaćama u državnoj službi i javnim službama, NN 155/23, čl. 52 st. 1 t. 4 [NN cache, 2023/155/2359]: "Dana 1. ožujka 2024. u državnoj službi prestaju važiti …", followed by the list item "4. članak 19. stavak 6. Zakona o Poreznoj upravi …".
- NN 152/24 took effect on 1 January 2025. By then the old stavak 6 had ceased to be in force, so stavak 5 was the last stavak in force.
- Adding "Iza stavka 5. … stavci 6., 7. i 8." therefore follows čl. 55 st. 1, which needs no renumbering clause.

**What remains is a reused number, not a duplicate.**
- The Pravila do not say whether an amending act may reuse the number of a unit that has ceased to be in force.
- The Constitutional Court says that in a pročišćeni tekst a deleted unit's number must not be given to another unit unless the act says so expressly (U-X-1435/2011 t. 6 and 6.2, applied "i za stavke … i točke"). That report addresses consolidated texts, not amending acts. NN 152/24 numbers the new stavci 6–8 expressly.
- The EU Joint Practical Guide 18.2 and the Slovenian guidelines advise against refilling gaps (§2.4; see also Šamanić Matijević 2025, p. 186).

**Conclusion.** S-Ca078d1e8 is a consolidator artefact: the consolidator does not apply cross-law partial repeals. REPORT §2.5 has already re-adjudicated it the same way. The same cross-law check is worth running on the other duplicate-label findings, such as the two stavci (13) and two stavci (4) in the Zakon o tržištu toplinske energije.

### 1.6 Consequence for the sweep

The consolidator applies neither Constitutional Court decisions nor corrections (REPORT §7.2). It evidently also misses **partial repeals made in the final provisions of other laws**, in the form "prestaju važiti … članak X. stavak Y. Zakona o …", as in NN 155/23 čl. 52.

---

## 2. Academic literature

### 2.1 Did anyone quantify errors like ours?

**Croatia: no one has counted them across the statute book.**
- Đerđa & Antić (2017) list instances in and around one law.
- Garačić (2016) counts amendments, not faults.

**Elsewhere, several items give counts:**

| Study | Count |
|---|---|
| Colombo, Bernasconi & Ceri (2024) | 144 cases in the Italian corpus of a repealed article used as a legal basis. Not manually verified. |
| Yahya / Lexifina (2026) | 138 faults in US Title 26: 67 stale references, 9 duplicate numbers, 8 wrong-level words. Triaged by AI agents only; not reviewed by a lawyer. |
| Biel & Pytel (2021) | 39 % of corrigenda to Polish versions of EU regulations (2015–2017) correct drafting errors, including wrong cross-references. |
| Adedjouma et al. (2014) | 8 "anomalies in the text" among 928 cross-references in Luxembourg income-tax law. |
| Huynh (2023) | 1 forgotten renumbering among 334 UNECE amending instructions. |
| Schmolke (SaDaBa, to 2013) | A catalogue of about 440 errors in German federal law. Not a statistic. |

### 2.2 Croatian items (most relevant first)

1. **Đerđa, D. & Antić, T. (2017).** "Izrada pravnih propisa u Hrvatskoj – studija slučaja." *Zbornik Pravnog fakulteta Sveučilišta u Rijeci* 38(1): 93–130. https://pravri.uniri.hr/files/zbornik/v_38_1_2017/04%20Djerdja.pdf [fetched]
   - *Relevance:* the closest Croatian precedent. A case study of the Zakon o komunalnom gospodarstvu covers:
     - 23 interventions in about 20 years;
     - **omitted NN issues in citation lists**, in two of its amending acts (NN 79/09 and 2012) and in six other laws that refer to it (fn. 65);
     - citation lists that include Government uredbe no longer in force (fn. 66);
     - a pročišćeni tekst (NN 26/03) that renumbered articles, after which later amendments followed its numbers.
   - It ties these faults to the USUD reports in §3.3. Qualitative, with no counts across laws.
2. **Šamanić Matijević, P. (2025).** *Unaprjeđenje kvalitete propisa i instrumenti politike bolje regulacije.* Doctoral thesis, Pravni fakultet Sveučilišta u Rijeci (supervisor D. Đerđa). https://pravri.uniri.hr/wp-content/uploads/2026/01/Doktorskirad_PaulaSM.pdf [fetched]
   - *Relevance:* the most recent analysis of the Pravila.
   - On renumbering (p. 186–192) it compares the Pravila with the French, German, Slovenian and EU guides.
   - It notes that the Pravila do not say how numbering works when units are deleted.
   - It warns of the chain effect of an inserted stavak on references, and says a vacated number must not be "zauzme" (taken) by a new unit (citing the Slovenian and EU guides).
   - It criticises the Pravila for not distinguishing "brisati" from "ukinuti".
3. **Đerđa, D. (2019).** "Kvaliteta propisa upravnog prava u Hrvatskoj: ocjena stanja i prijedlozi za unaprjeđenje." *Zbornik PFRi* 40(1): 113–145. doi:10.30925/zpfsr.40.1.5. https://hrcak.srce.hr/file/320063 [fetched]
   - *Relevance:* a survey of quality failures in administrative-law statutes and of the institutions meant to prevent them.
   - It reports the view that the Pravila themselves contain "očigledne pogreške" (obvious errors), citing Livaja & Milotić.
4. **Livaja, A. & Milotić, I. (2015).** *Komentar jedinstvenih nomotehničkih pravila.* Zagreb: RRiF-plus, 112 pp. Publisher page: https://www.rrif.hr/komentar_jedinstvenih_nomotehnickih_pravila-234-knjiga/ [fetched; the book itself was not read]
   - *Relevance:* the only article-by-article commentary on NN 74/15. According to the publisher's description, its preface finds "ozbiljnim nedostatcima" (serious shortcomings) in the Pravila.
   - Companion article: Livaja, A. (2015), "Jedinstvena nomotehnička pravila – preporuke za primjenu", *Pravo i porezi* 9/2015, p. 34. https://www.rrif.hr/clanak-16540/ [fetched; abstract only, behind a paywall]
5. **Bošnir, M. (2024).** "Analiza učestale izmjene zakonodavstva u RH." *Pravo i porezi* 1/2024, p. 83. https://www.rrif.hr/clanak-22966/ [fetched; abstract only]
   - *Relevance:* on the **frequency of amendments**. It analyses legislative activity in 2015–2019 and repeated amendments of the same laws. The abstract gives no figures.
6. **Garačić, A. (2016).** "Kako prečeste izmjene kaznenih zakona utječu na pravnu sigurnost." *Informator* br. 6401, 18 January 2016. https://informator.hr/strucni-clanci/kako-preceste-izmjene-kaznenih-zakona-utjecu-na-pravnu-sigurnost [fetched]
   - *Relevance:* written by a Vrhovni sud judge on frequent amendment and legal certainty, with counts:
     - KZ/97 amended 13 times in 14 years;
     - the Zakon o izvršavanju kazne zatvora amended 15 times in 16 years.
   - She reports a money-laundering offence left **without a penalty for over four years**, a drafting failure with penal consequences.
7. **Juras, D. & Gulan, T. (2026).** "Bitna obilježja prekršaja." *Policija i sigurnost* 35(2): 198–204. https://hrcak.srce.hr/file/501460 [fetched]
   - *Relevance:* a digest of recent Visoki prekršajni sud practice: where a decisive element of the offence is missing, "djelo nije prekršaj" and the court must acquit (§3.2).

**Absence of official consolidated texts.** I found **no dedicated Croatian study.** The issue is treated inside Đerđa & Antić (2017) and the two Constitutional Court reports (§3.3). Searches showed only that ministries and faculties publish "neslužbeni pročišćeni tekst" versions.

### 2.3 International studies

1. **Colombo, A., Bernasconi, A. & Ceri, S. (2024).** "Modelling Legislative Systems into Property Graphs to Enable Advanced Pattern Detection." arXiv:2406.14935. https://arxiv.org/html/2406.14935v1 [helper; quote re-checked by me]
   - What it found: a property graph of the Italian corpus (Normattiva). One query finds articles used as a legal basis after their abrogation: "we detected 144 citation errors".
   - Relevance: the only academic corpus-wide count of references to repealed provisions that I found.
2. **Yahya, A. (Lexifina), 10 November 2026.** "Formalizing the US tax code" (blog post). https://lexifina.com/blog/formalizing-the-us-tax-code [helper; re-checked by me]
   - What it did: every cross-reference in Title 26 was checked in Lean for existence and in-force status. There were 257 findings, which AI triage sorted into 138 real faults:
     - 67 references to repealed, moved or rewritten provisions;
     - 24 typos or wrong subdivisions;
     - 8 wrong-level words;
     - 9 duplicate numbers;
     - 30 unclosed parentheses.
   - Not reviewed by a lawyer.
   - Relevance: the nearest comparator in method and categories. These are the "AI and formal methods on tax law" reports of 2026.
3. **Coupette, C., Beckedorf, J., Hartung, D., Bommarito, M. & Katz, D. M. (2021).** "Measuring Law Over Time: A Network Analytical Framework with an Application to Statutes and Regulations in the United States and Germany." *Frontiers in Physics* 9:658463. https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2021.658463/full [helper]
   - Relevance: the standard reference-network study of German and US law. It counts references, not broken ones.
4. **Adedjouma, M., Sabetzadeh, M. & Briand, L. (2014).** "Automated detection and resolution of legal cross references." IEEE RE'14. Journal version: Sannier et al. (2017), *Requirements Engineering* 22(2): 215–237. Pages opened: https://pure.ul.ie/en/publications/an-automated-framework-for-detection-and-resolution-of-cross-refe/ and the authors' slides [helper]
   - Relevance: Luxembourg income-tax law. 8 of 9 resolution failures were caused by "anomalies in the text"; faults appear only as a by-product.
5. **Biel, Ł. & Pytel, D. (2021).** "Corrigenda of EU Legislative Acts as an Indicator of Quality Assurance Failures." In Prieto Ramos (ed.), *Institutional Translation and Interpreting*, Routledge, pp. 150–173. https://eurolect.ils.uw.edu.pl/wp-content/uploads/sites/180/2020/12/08_Biel-and-Pytel_rev_pre-final-lb.pdf [helper]
   - Relevance: EU evidence that wrong internal references reach the Official Journal and are fixed by corrigendum. Drafting errors made up 39 % of corrigenda in 2015–2017.
6. **Huynh (2023).** "Formalizing and automating regulatory document versioning." Master's thesis, TU München. https://www.cs.cit.tum.de/fileadmin/w00cfj/sebis/thesis/230415_Huynh_Thesis.pdf [helper]
   - Relevance: automatic consolidation of amending instructions. It records regulator errors, including a forgotten renumbering.
7. **Schmolke, H.-G.** "Sammlung der Fehler und Ungereimtheiten in der Gesetzgebung des Bundes" (SaDaBa, ©1998–2013). https://sadaba.de/Anm/GSBA_F.html [helper; partly re-checked]
   - Relevance: a German catalogue of references to repealed sections, renumbering oversights and amendments that went nowhere. The closest German analogue to our list; not peer-reviewed.
   - Re-check: entries 1–109 were read verbatim and confirm two examples: entry 47, § 75 HGB still pointing to the replaced §§ 70–72, and entry 23, § 5 SGB V, where a stavak was not renumbered after a deletion. The list runs further, but the total number of entries (the helper said up to 443) and the "ins Leere" example could not be confirmed.
8. **Darji, Heckelmann, Kratsch & de Melo (2026).** "Bundesrecht: An Open Resource for German Statutory Reference Processing." arXiv:2605.31338. https://arxiv.org/html/2605.31338 [helper]
   - Relevance: the newest German citation resolver. Its manual check found 94.5 % of 433 resolved targets correct, but references to repealed or renumbered targets were left out of the check. It sets aside exactly the class we measure.
9. **Fawcett, J. / Open Data Institute (November 2016).** "legislation.gov.uk: improving the UK digital statute book through collaborative maintenance." https://theodi.org/news-and-events/blog/legislation-gov-uk-improving-the-uk-digital-statute-book-through-collaborative-maintenance/ [helper; re-checked]
   - What it reports: the backlog of amendments not yet applied to the UK's official consolidated texts "at its worst totalled a little over 160,000". At that point "less than half, maybe even less than a third" of revised legislation was up to date. The backlog was later cut to 70,000, with 80 % up to date.
   - Relevance: even an official consolidation can lag far behind the gazette. That is consolidation lag, not drafting faults.
10. **US Office of the Law Revision Counsel.** "Editorial Reclassification: Bills to Update Statutory References." https://uscode.house.gov/editorialreclassification/BillsToUpdateStatutoryReferences/ [helper; re-checked]
    - What it shows: when the Office moves provisions within the US Code, it drafts technical bills that update the statutory references affected. It submitted five bills to the House Judiciary Committee for the 116th Congress, and updated versions of four for each later Congress. H.R. 5210 (119th) passed the House on 31 August 2026. No count of references is given.
    - Relevance: an institution whose job is to fix references broken by moving provisions. The Croatian rules give no one that task.
11. **Background on AI and tax loopholes (2025–26):**
    - Blair-Stanek, Holzenberger & Van Durme, "Can LLMs Identify Tax Abuse?", arXiv:2508.20097 (https://arxiv.org/html/2508.20097v2);
    - Ringe & Folkerts (28 October 2026), "Legal exploits may emerge at scale" (https://www.felixringe.com/legal-exploits/), on German regulations that fail the Zitiergebot;
    - Goutagny et al., "CUTECat", arXiv:2410.18212, on Catala's French housing benefits. It found one conflict: "No other errors have been found".
    - Sadler & Sherburn (2025), "Legal Zero-Days: A Novel Risk Vector for Advanced AI Systems", arXiv:2508.10050 (https://arxiv.org/html/2508.10050). Six frontier models scored 1.85–10 % on puzzles that require spotting such legal flaws, so unaided models are unreliable at this.

    All [helper]. These are about loopholes and formalisation rather than drafting faults.

**Not opened:** de Maat, Winkels & van Engers (JURIX 2006); Spinosa et al. (ICAIL 2009, Italian automatic consolidation); Bobek (2009, E.L.Rev.); Hamann (2014, AöR, "Redaktionsversehen"; abstract only). No study was found on error rates in EUR-Lex or Normattiva consolidations, on wrong gazette citation lists, or on ELI metadata errors.

### 2.4 Comparative drafting manuals [helper]

| Manual | Renumbering | Updating references |
|---|---|---|
| **EU Joint Practical Guide (2015)**, https://eur-lex.europa.eu/content/techleg/EN-legislative-drafting-guide.pdf | 18.2: "Articles, paragraphs or points must not be renumbered, because of the potential problems of references in other acts." | 18.8: static references need a consequential amendment. |
| **Netherlands, Aanwijzingen voor de regelgeving** (kcbr.nl) | Ar 6.17: articles are "niet vernummerd"; leden and onderdelen "worden wel vernummerd". Ar 6.16: inserted units get letters. | No explicit rule found on the pages opened. |
| **Germany, BMJ Handbuch der Rechtsförmlichkeit, 4th ed. 2024** (hdr4.bmj.de) | Rn. 508: renumbering is the default; Rn. 493: a letter suffix is the exception. | Rn. 528–529: references to "gestrichene, eingefügte, ersetzte oder umnummerierte Gliederungseinheiten" must be checked and adjusted. Rn. 533: "passgenaue Änderungsbefehle". |

Croatia matches the Dutch and German practice for stavci and točke: they are renumbered. Unlike Germany, it has **no rule requiring references to be followed up.**

---

## 3. Case law on the consequences

### 3.1 A court has already applied one of our faulty penal provisions

These are from the project's court check [project court check]. The texts are in `courts/decisions/`; the table is `courts/results/hits_checked.json`.

- **Općinski prekršajni sud u Splitu, Pp-10445/2024-13, 8 October 2026 (not final). Acquittal.**
  - Source: https://odluke.sudovi.hr/Document/View?id=11d0032b-c928-440b-b9d9-4d822d76f16a. I did not fetch it: robots.txt disallows /Document/*. I read the local copy `courts/decisions/11d0032b-c928-440b-b9d9-4d822d76f16a.txt`.
  - The charge was under Zakon o gospodarenju otpadom čl. 166 st. 1–2, which cites "članka 184. stavak 1. i 2."; čl. 184 has no stavci.
  - Holding (t. 10): "kažnjiva odredba članka 166. stavak 1. i 2. … postaje neprimjenjiva, pa djelo … nije prekršaj".
  - This is our finding S-C5f7f5cd3.
- **The same provision, applied the other way.**
  - Općinski sud u Sisku, Pp-2402/2024-11, 5 May 2026, final 9 June 2026: conviction.
  - Općinski sud u Đakovu, Pp-706/2025-11, 30 January 2026, not final: conviction.
  - Both bypassed čl. 184 and linked čl. 166 directly to a Pravilnik.
  - Under U-I-722/2009 (below), such divergent case law is itself a "sigurna naznaka" (sure sign) of a precision defect.

### 3.2 Misdemeanour courts: the general rule

- **Visoki prekršajni sud, Ppž-6073/2022-2 (16 November 2022) and Ppž-4242/2025 (17 June 2025).** Both as quoted in Juras & Gulan (2026), https://hrcak.srce.hr/file/501460 [fetched; secondary source]. Rule:
  - if any constitutive element is missing, "opisano djelo nije prekršaj";
  - under Prekršajni zakon čl. 161 st. 6 the court must acquit at once, without asking the prosecutor to amend the charge.
  - The acquittal in §3.1 rests on this rule.
- **Not found:** a published Visoki prekršajni sud or Vrhovni sud decision dealing directly with a penal provision that cites a **deleted** article. zakon.hr decision pages redirect automated requests to its home page. odluke.sudovi.hr (/Document/*) and sudskapraksa.csp.vsrh.hr (everything except the home page) disallow crawling, so I did not search them.

### 3.3 Constitutional Court (Ustavni sud)

**On renumbering, wrong references and who may correct them**

- **Izvješće U-X-80/2005, 1 June 2006, NN 64/06.**
  - Read as reproduced in *Hrvatska javna uprava* 6(4), 2006, pp. 279–296, https://hrcak.srce.hr/file/200471 [fetched], and as quoted in U-X-1435/2011.
  - The rule of law (Ustav čl. 3) requires "nepromjenjivost brojčanih oznaka članaka".
  - A pročišćeni tekst "ne smije zadirati u sistematiku … niti u brojčane oznake članaka".
  - When amending acts build on renumbered consolidated texts, it is "vrlo često nemoguće utvrditi" which provision is being amended. This undermines legal certainty.
- **Izvješće U-X-1435/2011, 23 March 2011, NN 37/11-876.** https://narodne-novine.nn.hr/clanci/sluzbeni/2011_03_37_876.html [fetched]. Press release: https://www.usud.hr/sites/default/files/dokumenti/priopcenje01-11.pdf [fetched].
  - **t. 5:** numbers may be changed only where the amending act says expressly that a unit "postaje »članak XY«".
  - **t. 6:** in a pročišćeni tekst, a deleted unit's number "ne smije dobiti nijedan drugi članak". "Isto pravilo vrijedi i za stavke, podstavke, alineje i točke."
  - **t. 8.2:** after renumbering, the Constitution itself refers to the same provision as both "članak 100." and "članak 101.". The Court adds that "nitko nije ovlašten bez izričite ovlasti … samovoljno ispravljati" (nobody may correct such slips on their own initiative without express authority).
  - **t. 2:** the rules of U-X-80/2005 were ignored for years. This increased "unutarnje pravne nedosljednosti" and "ozbiljno je narušeno načelo vladavine prava".
  - Relevance: this is the strongest official statement that dangling and inconsistent references are a constitutional legal-certainty problem, and that only the legislator can cure them.
- **U-I-1397/2015 i dr., 24 September 2015, NN 104/15** [NN cache, 2015/104/2036].
  - The Court found a "nomotehnički propust": "Iza stavka 3. dodaje se stavak 4." was followed by *two* stavci.
  - It cited them as "stavak 4.(1)" and "stavak 4.(2)".
  - This is a direct analogue of our duplicate-label findings. The Court worked around the fault rather than treating it as unconstitutional.

**On penal provisions: lex certa and precision**

- **U-I-4598/2017, 9 July 2024, NN 92/24** [NN cache, 2024/92/1722]. Annulled Zakon o ljekarništvu čl. 55 ("tko protivno odredbama ovoga Zakona …").
  - The Court held it is not for addressees or for the Court "da nagađaju o namjeri zakonodavca … kao i o stvarnom sadržaju zakona".
  - On EU law it held that "kazne moraju imati ispravnu pravnu osnovu".
  - Breach found of Ustav čl. 3, 5 and 31 st. 1.
  - Relevance: the closest Constitutional Court holding for a penal provision that does not identify the obligation it punishes. That is what our dangling penal references do.
- **U-I-722/2009, 6 April 2011, NN 44/11** [NN cache, 2011/44/1043]. Sets out the precision test.
  - In criminal law the principle of legality includes lex certa.
  - The precision requirement is not met if citizens "nagađaju o njezinu smislu" (have to guess at its meaning).
  - "Prijeporna tumačenja … neujednačenom praksom … sigurnu naznaku pogrešaka" (disputed readings and uneven case law are a sure sign of defects).
  - Where conduct is governed by two or more norms, their interplay must also be clear and foreseeable.
  - Basis cited: U-I-659/1994 i dr., 15 March 2000, NN 31/00 (cited, not opened).
- **U-I-2826/2023, 11 July 2023, NN 83/23** [NN cache, 2023/83/1333].
  - An amendment wrote "pravosudnu" (instead of "sudačku") dužnost; the Court found "vjerojatnost … nomotehničkoj pogrešci" (a probable drafting error).
  - It **annulled** the words rather than reading in the intended meaning.

**Drafting slips that do not breach the Constitution, and a dissent on who may correct them**

- **U-I-1085/2000 i dr., 30 April 2008, NN 59/08** [NN cache, 2008/59/2032]. The majority upheld KZ čl. 337 and 339.
  - The dissent by judges Krapac and Babić notes that the courts treated a drafting error in čl. 337 as a "redakcijsku grešku". It replies: "Sud ne smije ispravljati redakcijske greške nego samo tiskarske." Correction is for the legislator.
  - Relevant to our near-miss amending instructions, which courts and commercial consolidations apply "as intended".
- **Drafting omissions the Court tolerated:**
  - U-I-902/1999 (26 January 2000, NN 14/00): drafting omissions "nisu takve prirode" as to breach the rule of law; the Court "nije ovlašten uređivati zakonsku građu umjesto zakonodavca".
  - U-I-2788/2003 (22 December 2004, NN 6/05).
  - U-I-4433/2007 (19 June 2009, NN 77/09): a "nomotehnički propust" in Prekršajni zakon čl. 207 was cured by systematic interpretation.

  All read from the NN cache. Takeaway: a slip is tolerated when interpretation removes the doubt. In penal law the bar is higher (U-I-4598/2017).

### 3.4 Doctrine background

Novoselec, P. & Garačić, A. (2012), "Primjena blažeg zakona nakon stupanja na snagu novog Kaznenog zakona", https://www.vsrh.hr/CustomPages/Static/HRV/Files/AGaracic-PrimjenaBlazegZakonaNakon-Opatija2012ljetopis.pdf [fetched].
- The test of "pravni kontinuitet" (legal continuity) between old and new norms: "Ako pak pravnog kontinuiteta nema", neither law applies and the court acquits.
- Relevant when an amendment removes the obligation behind a penal provision.

---

## 4. Prior notice of our specific faults

**Exact-phrase web searches.** The searches below returned only the law texts themselves (NN, zakon.hr, faolex) and Government or Sabor bill files. They found no commentary, article or complaint about the fault:
- "članka 210. stavka 8." + Zakon o vodama;
- "točaka 4. i 6." + Zakon o reviziji;
- "članka 184. stavak 1. i 2." + gospodarenju otpadom;
- "pravilnika iz stavka 11. ovoga članka" + lovstvu;
- "članka 355." + Zakon o tržištu kapitala;
- "članak 57. stavak 4." + elektroničkim komunikacijama;
- Zakon o zaštiti pučanstva od zaraznih bolesti čl. 76 / čl. 62;
- ZPU čl. 19 stavak 6.

**Hits and near-hits:**

1. **ZGO čl. 166 → čl. 184 (S-C5f7f5cd3): noticed by a court.** The Split misdemeanour court acquittal of 8 October 2026 (§3.1) states the fault in terms: the provision refers to "nepostojeće stavke 1. i 2. članka 184." (t. 9) This is the one clear prior notice.
2. **ZEK čl. 167 → deleted čl. 57 (S-Cc33fa70e, S-C0ed04556, both since withdrawn): the issue class was raised in the Sabor and fixed where it mattered.**
   - In the final bill (Konačni prijedlog, PZE 227, Government letter of 26 March 2026), the SDP club asked why the penal points tied to the deleted čl. 56–57 were removed. https://sabor.hr/sites/default/files/uploads/sabor/2026-03-31/101401/PZE_227.pdf [fetched]
   - The Government replied: "Prekršajne odredbe iz članka 171. stavka 1. točke 23. i točaka 25. do 29. brisane su".
   - NN 76/22 carries the same points (e.g. "27. … (članak 57. stavak 4.)") in **both čl. 167 and čl. 171**. The bill and NN 45/26 amend only čl. 171 (checked in the NN cache: no instruction for čl. 167).
   - Correction (main session, after a re-reading): čl. 167 is the kuna-era twin of čl. 171, and čl. 186 ended it on euro day ("Na dan uvođenja eura … prestaju važiti članci 165. do 168."). It was no longer law when NN 45/26 deleted čl. 57, so leaving it untouched was right. The fault was caught in the Sabor before it arose, and our two findings were withdrawn. The search above stands as a record of what was searched.
3. **Zakon o reviziji čl. 19 st. 2 (S-C1eb8afef): not noticed.**
   - The Government draft of 20 November 2025 (§1.4) prints the stale st. 2 in its annex, and the same bill fixes stale references in five other articles.
   - The bill page on e-Savjetovanja could not be retrieved: the GetDocx/31552 request returned an empty file. I did not read any consultation report.
4. **Zakon o tržištu kapitala čl. 356, 364, 371 → čl. 355: no notice found.** I did not read the later amendment bills in full for this point.
5. **ZPU čl. 19 st. 6: see §1.5.** The finding itself is an artefact (REPORT §2.5 agrees).

**Not searched or not accessible:** IUS-INFO and Informator full texts (behind a paywall); RRiF articles beyond their abstracts; Sabor stenographic records ("fonogrami") other than the bill documents above. I posted nothing, commented on nothing (including e-Savjetovanja), registered nowhere and contacted no one.
