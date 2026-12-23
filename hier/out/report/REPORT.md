# Hierarchy of norms in Croatian legislation: a corpus-wide check

Research report, not legal advice. The findings are a reading of the texts published in Narodne novine by language models, checked as described under Method and Limits; they can be wrong. Nothing here has been sent to any authority. To report an error, open an issue with the form 'Prijava greške u nalazu' (English is welcome).

## What was checked

The order Ustav > international treaties and EU law > zakoni > podzakonski propisi, over the whole Narodne novine corpus in our cache (98,460 acts indexed). Five questions:

1. Do bylaws stay within their laws, the Ustav and EU law? (semantic review by reviewers who read both texts)
2. Are the bylaws a law requires actually adopted, on time? Do bylaws outlive the law they rest on? (mechanical checks H1–H6, verified by sample)
3. Do laws cite EU acts correctly, and are their own texts internally sound? (detectors, verified by sample)
4. Did the legislator and issuers comply with Constitutional Court decisions? Are laws retroactive? (all decisions in NN, verified)
5. When a law is replaced, what happens to the acts that depended on it? (H2/H6)

Bylaw catalogue: 21,853 bylaw acts parsed (13,718 base acts: 6,690 apparently in force, 5,717 repealed, 1,102 probably superseded, 209 spent annual acts). Laws in force after catalogue corrections: 934.

## Main results

- **Pilot review, 40 bylaws chosen for risk**, two independent reviewers each, disputed and high-severity items adjudicated: 192 defects stand (20 high, 101 medium, 71 low).
- **Scaled review, 180 more bylaws** (one reviewer each; every finding rated certain or arguable, and every high one, adjudicated): 306 confirmed (50 high, 144 medium, 112 low). Questions the reviewer only raised (rated 'pitanje', low or medium) were not adjudicated and are not counted: 273 of them.
  - Blind re-check: 30 confirmed findings drawn at random (stratified by severity) went to a fresh adjudicator who did not see the first verdict; 26 were confirmed again (87%, 95% CI 70%–95%), 19 with the same severity. All 5 high-severity findings in the sample were confirmed again. Counts of confirmed findings should be read with that margin; the re-check rejected only close calls (e.g. whether a rule falls under the 'način' the law delegates).
  - random stratum (bylaws published from 2015): 19/29 fully adjudicated bylaws have at least one confirmed defect (95% CI 47%–80%); 14/29 a medium or high one (31%–66%); 3/29 a high one (4%–26%).
    Of the 30 bylaws drawn, 1 turned out repealed or lapsed although the catalogue held them in force (share in force 97%, 95% CI 83%–99%). Projected to the 1,829 catalogued bylaws of this kind, of which about 1,768 are in force: about 1,158 with a defect (836–1,416), 854 with a medium or high one (555–1,160), 183 with a high one (64–467).
  - older random stratum (bylaws published before 2015): 17/24 fully adjudicated bylaws have at least one confirmed defect (95% CI 51%–85%); 8/24 a medium or high one (18%–53%); 4/24 a high one (7%–36%).
    Of the 30 bylaws drawn, 6 turned out repealed or lapsed although the catalogue held them in force (share in force 80%, 95% CI 63%–90%). Projected to the 794 catalogued bylaws of this kind, of which about 635 are in force: about 450 with a defect (323–540), 212 with a medium or high one (114–338), 106 with a high one (43–228).
  - risk stratum: 92/116 fully adjudicated bylaws have at least one confirmed defect (95% CI 71%–86%); 77/116 a medium or high one (57%–74%); 31/116 a high one (20%–35%).
- **Law-grouped review, 2548 bylaws in 509 groups** (bylaws grouped by parent law, read in risk order; one reviewer on a lighter model, an adjudicator for every medium or high finding and every claim that a bylaw is no longer in force). 30 had been reviewed before and served to calibrate; 2518 were new. Of the new ones, 147 turned out repealed or lapsed; of the 2364 in force, 1271 have a confirmed defect (751 a high one): 1048 high and 942 medium findings. On the calibration bylaws it confirmed 13 defects the earlier rounds had missed (8 high).
  - Against the earlier confirmed findings on the calibration bylaws it found again 9 of 10 high and 13 of 25 medium ones (its reviewer had spotted 9 and 17; the first filter left the medium ones it was unsure of unadjudicated, since changed). Both pipelines miss defects: neither count is a ceiling. Cost: about 3.9M tokens per bylaw against 5.9M for the scaled review.
  - Correction: 2 findings of the earlier rounds were dropped because the law-grouped review found their bylaw no longer in force (e.g. the Judicial Academy rules, 2023/81/1285, lapsed on 1.9.2026 when 2026/77/904 deleted their legal basis).
  - Correction: 1 confirmed finding dropped because the Constitutional Court had already annulled the provision relied on (G207-01, čl. 6 st. 1 of 2008/134/3789, U-II-5696/2012 of 2018-10-09). The decisions had been missing from the NN cache; after they were fetched, every finding's bylaw was matched against all cached Court decisions and the matches were read.
- **H1: bylaws a law requires, never adopted after the deadline.** Of 60 verified candidates, 26 are still missing and 13 were adopted late (precision for 'still missing' 43%, 95% CI 32%–56%). The detector flags 438 law provisions with a passed deadline; about 190 bylaws would still be missing (138–245), an upper estimate because the sample took the strongest candidates first. With all older (pre-2015) bylaws catalogued, the detector now flags 392: some required bylaws turned up among the older acts, so the projection above leans higher still.
- **H2: bylaws resting on a repealed law (orphans, or kept by a transitional clause past its deadline).** 114 of 253 verified candidates real (precision 45%, 95% CI 39%–51%); the detector flags 534 in all. If the sample is representative, about 241 are real (208–273); the sample took the strongest candidates first, so this is an upper estimate. Since all older (pre-2015) bylaws were catalogued, the detector flags 3,239 (not verified; the projection covers only the 534 the sample was drawn from).
- **H6: bylaws citing a repealed law as their basis.** 15 of 60 verified candidates real (precision 25%, 95% CI 16%–37%); the detector flags 123 in all. If the sample is representative, about 31 are real (19–46); the sample took the strongest candidates first, so this is an upper estimate.
- **H3_H4: bylaws with no authorising article, or retroactive.** 17 of 50 verified candidates real (precision 34%, 95% CI 22%–48%); the detector flags 83 in all. If the sample is representative, about 28 are real (19–40); the sample took the strongest candidates first, so this is an upper estimate. Since all older (pre-2015) bylaws were catalogued, the detector flags 232 (not verified; the projection covers only the 83 the sample was drawn from).
  - Among the older (pre-2015) bylaws catalogued later, the detector flags 149 more H3/H4 candidates, 56 of them on bylaws held in force. Of a random 30 of those 56, 1 was real (low); most of the rest were not in force at all: spent annual or quarterly acts, or acts repealed by a law's final provisions that our catalogue missed (Appendix E6).
  - Seafarers' contribution base (annual Naredba under Pomorski zakonik čl. 129 st. 9): the order in force (NN 2025/156/2357, for 2026) was published 24.12.2025 and applies from 1.1.2026, so it is not retroactive. The series shows a pattern, though: 10 of the 12 orders for 2015–2026 were published 16 to 54 days after 1 January yet applied from 1 January, and every one raised the base the seafarer pays on himself (+14% in 2024, +15% in 2025). Those orders are spent, but they still govern the 2024 and 2025 assessments.
- **Laws in force, text and EU citations**: 87 confirmed defects and 7 fixed later, out of 297 verified candidates (Appendix B).
- **Constitutional Court**: 5,553 decisions and rulings parsed, 123 with annulments, 26 with orders or warnings to the legislator (Appendix C).
  - deferred annulments and retroactive laws: 20 of 24 candidates confirmed (17 still open or unremedied, 3 fixed later).
  - orders and warnings: 3 of 26 candidates confirmed (2 still open or unremedied, 1 fixed later).
  - annulled bylaw rules re-enacted: 3 of 43 candidates confirmed.
  - annulled law rules re-enacted: 9 of 47 candidates confirmed (6 still open or unremedied, 3 fixed later).
  - The four checks overlap (the same case seen as a missed deadline and as a re-enactment); counted once, 28 distinct cases.

## Constitutional Court: the main cases

- **Deadlines never met.** The Court gave Parliament until February 2019 to replace the 1978 abortion law and until January 2020 to replace the 1977 law on public-order offences; neither has been replaced (U4_09, U4_13). It abolished the Red Cross levy on tickets from 1 May 2021 so that other funding could be arranged; none was (U1_07).
- **A month without electoral districts.** The 1999 districts law lapsed on 1 October 2023 under the Court's decision. The new law was published on 4 October with an entry-into-force date before publication, and after a correction took effect on 3 November 2023. From 1 October to 2 November there was no valid law on electoral districts; no election was called in that time (U1_08, U2L_41).
- **A village in no municipality.** Since 1 January 2009 the settlement Prekrižje Plešivičko is, by law, in no town or municipality: the Court annulled its transfer to Jastrebarsko and it was never reassigned (U1_01, U2L_02).
- **Annulled rules enacted again by law.** Professional and university master's degrees put on one qualification level again in 2018 and annulled a second time (U2L_25); the state's exemption from local utility fees for military sites re-enacted in the 2018 Utilities Act and annulled again (U2L_30); the 50% land-conversion fee for newly rezoned farmland against 2.5% for land already zoned, back in the 2018 Agricultural Land Act (U2L_08); a flat health levy on car-insurance premiums (5% since 2023) of the kind annulled at 7% in 2012 (U2L_13); hunting clubs made liable for all game, migratory included, after the Court asked for a fair rule (U2L_28).
- **Annulled rules enacted again by bylaw.** A direct school-enrolment privilege re-created twice by the minister and removed only in 2017 (U4_07, U2B_05); the 2015 artists' rulebook again denies an appeal, which only a law may do, and is still in force (U2B_20); an election-TV rule re-adopted in 2014 after two annulments (U2B_16).
- **Retroactive laws.** Severance pay removed in 2004 from senior officials who had left office in the first ten weeks of that year (R_18); pay supplements of court presidents frozen in 2011 by a law published a month after the freeze took effect (R_19).

## The most serious confirmed defects (one per bylaw)

- **Pravilnik o obračunskim zavodima, naknadi za posredovanje i obrascu mjenice** (NN 1999/77/1387, čl. 4. st. 4a. alineja 3.): The Finance Ministry's rulebook makes anyone who wants to sell blank bill-of-exchange forms pay a 70-kuna administrative fee that no law sets, while the official fee schedule says no such fee is charged for applications to ministries.
- **Naputak o ostvarivanju prava na povrat 50% uplaćenih doprinosa za mirovinsko i zdravstveno osiguranje (Vukovar, Ilok, Tovarnik, Lovas)** (NN 2002/49/969, čl. 3. st. 1.): A 2002 ministerial instruction pays Vukovar employers back half their pension and health contributions only for workers who live in the area, although the law grants the refund for all their insured workers.
- **Pravilnik o obliku, sadržaju i načinu vođenja očevidnika obveznika plaćanja posebne naknade za okoliš na vozila na motorni pogon** (NN 2004/44/1052, čl. 6. st. 1.-2.): A ministry rulebook makes the Fund's register of vehicle-fee payers, with owners' names, personal ID numbers and home addresses, open to anyone who asks, although no law allows that disclosure.
- **Pravilnik o osposobljavanju osoba koje obavljaju poslove redara na športskim natjecanjima** (NN 2004/54/1221, čl. 12 st. 1 i 3, čl. 13 st. 1, čl. 14): A rulebook that was only meant to regulate training for stadium stewards also created a police licence and lets the police ban people from working as stewards, which the law never allowed.
- **Uredba o kriterijima za određivanje izuma povjerljivim i načinu priznavanja patenta za takve izume** (NN 2005/10/156, čl. 12): A government decree flatly forbids patent applications for inventions made by arms producers under armed-forces contracts, although the law lets such inventions be patented in secret and pays the inventor.
- **Uredba o osnivanju Javne ustanove Hrvatski olimpijski centar** (NN 2006/142/3208, čl. 6 st. 1): The Olympic Centre's founding decree gives the Government all five seats on its governing board, although the Labour Act reserves one seat for a representative chosen by the workers.
- **Pravilnik o obradi duhana, proizvodnji i markama duhanskih proizvoda** (NN 2006/69/1659, čl. 53. st. 1. i 2.): The tobacco rulebook still requires cigarettes to contain mostly Croatian tobacco to be classified in groups A or B, although the law dropped that home-tobacco preference when Croatia joined the WTO.
- **Pravilnik o naknadama za upise u Upisnik** (NN 2006/77/1856, čl. 11. st. 1. i 3.): The law says the Ministry of Justice decides who must repay procedure costs, but the rulebook lets FINA decide and makes its decision directly enforceable.
- **Pravilnik o utvrđivanju mreže i kriterija o dovoljnom broju stanica za tehnički pregled vozila** (NN 2009/129/3175, čl. 5 st. 1-2): The ministry rule that bars a company, or anyone linked to it, from opening a second vehicle-inspection station in the same town goes beyond the law, which only lets it plan stations by distance and capacity.
- **Pravilnik o načinu zaprimanja izjave o adresi radi dostave u sudskim postupcima** (NN 2009/55/1269, čl. 4 st. 2): A police rulebook lets people get a defendant's address only once a lawsuit is already running, although the Civil Procedure Act gives this route precisely to people who are about to sue.
- **Pravilnik o minimalnim tehničkim i drugim uvjetima koji se odnose na prodajne objekte, opremu i sredstva u prodajnim objektima i uvjetima za prodaju robe izvan prodavaonica** (NN 2009/66/1534, čl. 41): The rulebook makes shop operators bring court- and trade-register decisions that, by law, the office must look up itself.
- **Pravilnik o dobivanju odobrenja (licencije) za rad u casinu** (NN 2010/78/2246, čl. 12. st. 3.-5.): A ministry rulebook lets the state take away a casino worker's licence for workplace misconduct and bars the worker from re-qualifying for three years, although the law only allows rules on how the licence is obtained.

## Laws that carry over EU directives, checked against EU law

193 laws in force that say they transpose EU directives, with 140 bylaws adopted under them that cite EU law, were read against 484 EU acts (Croatian texts of the Publications Office, consolidated where available) in 189 batches. One reviewer on a lighter model reported 1,879 possible conflicts; an adjudicator on the strongest model, told to refute them, decided the 1,036 rated medium or high and certain or arguable: 565 confirmed, 429 rejected, 42 left open because a text or a fact was missing. The same defect found twice is counted once: **554 findings in 193 acts** (118 high, 413 medium, 23 low).

180 findings (every one rated high, and some medium ones) then went to an adjudicator acting as counsel for the state: 134 stood as written, 46 stood in a narrower form (that wording is the one printed) and 0 fell. The rest had one adjudicator only.

| Kind | Findings |
|---|---|
| Croatian rule contradicts the EU rule | 353 |
| EU rule not found in Croatian law | 88 |
| Penalty missing or too low | 38 |
| Seat, residence or nationality condition | 31 |
| Extra condition the EU act does not allow | 30 |
| Rule or reference overtaken by newer EU law | 14 |

The main ones that passed that test:

- **Zakon o radu** (NN 2014/93/1872, E03-05): A worker who is still ill on 30 June loses the previous year's unused annual leave under the Labour Act, although the EU Court has ruled that the guaranteed four weeks may not lapse after such a short period if illness gave the worker no chance to take them; those who return in time can still use the leave until 30 June.
- **Zakon o osiguranju radničkih tražbina** (NN 2017/70/1658, E183-00): A worker who is, or at any time was, a management board member, administrative board member, executive director or cooperative manager gets nothing from the Croatian wage guarantee agency when the employer goes bankrupt, even if he owned no share and had long been an ordinary employee, although the EU directive allows refusal only for abuse, collusion or a significant ownership stake with influence; he can still claim his wages from the bankruptcy estate.
- **Zakon o radu** (NN 2014/93/1872, E32-00): Since 2014 the Labour Act has said that the collective redundancy rules do not apply when a temporary-work agency dismisses the workers it hires out, so even for those on open-ended contracts a mass layoff needs no redundancy consultation, no notice to the employment service and no 30-day wait, all of which EU law requires; each worker still keeps ordinary dismissal protection (a valid reason, severance after two years, access to court).
- **Zakon o zabrani nepoštenih trgovačkih praksi u lancu opskrbe hranom** (NN 2017/117/2703, E163-00): A food supplier with turnover up to EUR 350 million is not protected by Croatia's ban on unfair trading practices, or by the competition agency's fines, when the public body buying from it (for example a school, kindergarten or small municipality) has annual revenue below EUR 2 million or below the supplier's own, although EU law has required protection against all public buyers since 1 November 2021; the supplier keeps general contract law and the separate payment-deadline rules (30, at most 60 days).
- **Zakon o obveznim osiguranjima u prometu** (NN 2005/151/2921, E148-00): Since July 2013, a passenger hurt in an insured car gets nothing from its insurer if the insurer proves the passenger knew the car was unregistered and had no plates; EU law requires cover for the injuries of every passenger except the driver, unless they knew the car was stolen, so the passenger is left with a claim against those responsible.
- **Zakon o elektroničkim komunikacijama** (NN 2022/76/1116, E69-12): Croatian law makes every telecoms operator keep for twelve months data on who contacted whom, when, from where and with what equipment, for all users and for criminal offences in general; EU court rulings forbid such blanket retention of traffic and location data, though the content is not kept and targeted retention, quick freezing and general retention of IP source addresses and subscriber identity remain allowed.
- **Zakon o prijenosu i obradi podataka o putnicima u zračnom prometu u svrhu sprječavanja, otkrivanja, istraživanja i vođenja kaznenog postupka za kaznena djela terorizma i druga teška kaznena djela** (NN 2018/46/859, E184-02): After six months passengers' booking data are masked, and Croatian law lets the head of the Interior Ministry's own passenger-data unit approve revealing them in full to police and other bodies; the EU Court ruled in June 2022 that such a unit may not do this and that a court or an independent authority must decide first.
- **Zakon o policijskim poslovima i ovlastima** (NN 2009/76/1835, E178-02): Police must keep permanently, with no deadline for deletion or periodic review, data on operational intelligence and its sources, on persons under special police protection and on every event reported to them, including any personal data in it, although the EU police data directive requires such time limits; a person can still ask for erasure and complain to the supervisory authority under the 2018 act.
- **Zakon o kaznenom postupku** (NN 2008/152/4149, E94-01): DNA profiles from crime scenes and other samples that are not linked to a known person are kept permanently, and we found no Croatian rule that sets a date for deleting them or for checking whether they are still needed, although EU law has required one or the other since May 2018; the permanent rule covers a profile only while it is unattributed.
- **Zakon o registru birača** (NN 2012/144/3073, E178-00): An EU citizen living in Croatia who registered to vote in a European Parliament election is struck off the voter register after that election and must apply again at least 30 days before the next one, although the Directive says they stay registered until they ask to leave or lose the right to vote; registration for local elections is not affected.
- **Zakon o strancima** (NN 2020/133/2520, E05-09): Foreigners with long-term resident status are shut out of Croatian state scholarships, although EU law gives them equal treatment in study grants.
- **Zakon o rodiljnim i roditeljskim potporama** (NN 2022/152/2372, E103-02): A worker or self-employed person from another EU country who has a child in Croatia before completing 12 months of residence is refused the one-off newborn grant by the wording of the 2022 act, although the EU Court rejected the same condition for a Luxembourg birth allowance; the EU regulation applies directly, so a worker can rely on it against a refusal.
- **Zakon o sustavu osiguranja depozita** (NN 2020/146/2825, E170-00): If a Croatian bank fails, its recent board members, shareholders who with close family hold at least 5%, its non-financial group companies and its audit firm get no deposit insurance at all, although the EU directive's list of excluded depositors does not include them; they keep only their claim against the failed bank.
- **Zakon o autorskom pravu i srodnim pravima** (NN 2021/111/1941, E21-01): Blind and print-disabled people, and libraries for the blind, cannot use the Copyright Act's remedy to have a copy-protection lock opened so that an accessible copy can be made of licensed on-demand content, although the EU directive forbids this gap; since June 2025 larger e-book providers must at least not let such locks block accessibility features.
- **Uredba o razinama onečišćujućih tvari u zraku** (NN 2020/77/1465, E28-00): Since 11 December 2026 EU law requires the public to be warned at 350 µg/m3 of sulphur dioxide, 200 µg/m3 of nitrogen dioxide and at daily dust levels of 90 (PM10) or 50 (PM2.5), but the Croatian regulation still triggers warnings only at 500 and 400 and has no dust alert; daily readings are still published.
- **Pravilnik o osiguranju kvalitete krvi i krvnih pripravaka u zdravstvenim ustanovama** (NN 2019/91/1814, E76-00): Since October 2019 a ministry regulation has allowed only Croatian citizens to give blood, which shuts out citizens of other EU countries who live in Croatia, although EU law and Croatia's own act on EEA citizens give them equal treatment that they can still invoke against the regulation.
- **Zakon o održivoj uporabi pesticida** (NN 2022/46/573, E171-01): Since April 2022 only firms with a seat and address in Croatia can be registered to spray pesticides for payment, so a contractor established in another EU country, for example just across the border, cannot lawfully offer even occasional spraying in Croatia unless it first sets up there, which the EU Services Directive forbids.
- **Zakon o uzgoju domaćih životinja** (NN 2018/115/2241, E144-00): Since 2019 Croatian law has let breeders use purebred bulls, rams, billy goats and boars for natural mating only if the animal has known test or genomic results, with fines for breaches, while EU law requires breeding societies to accept any purebred animal of the breed for natural mating; the rule for endangered breeds is separate and not affected.
- **Zakon o posebnom porezu na motorna vozila** (NN 2013/15/241, E179-00): A person living in another EU country who temporarily brings a car to Croatia for private use may not let anyone else drive it, not even a spouse or friend who also lives abroad. For private use the EU directive bars only selling the car, hiring it out and lending it to people who live in Croatia; for business use, study and daily commuting it is stricter, and there the Croatian ban is allowed. The person who brought the car may still drive it tax-free for up to six months in any twelve.

Not covered: laws and bylaws that only implement EU regulations, and bylaws citing EU law under other laws. A "missing" EU rule means that it was not found in our cache; it may sit in an act we did not find. Case law was read only where a finding names it. All findings with quotes and the strongest defence: Appendix F.

## Laws in force: what the detectors found and how precise they were

Detectors ran over our consolidated text of every law in force (934 after catalogue
corrections). Each candidate sent to review was verified against the NN acts themselves
(the act that introduced the wording, and every later amendment).

| Check | Candidates | Verified | Confirmed | Fixed later | False positive | Precision |
|---|---|---|---|---|---|---|
| EU act citations: date / number mismatch | | 12 | 12 | 0 | 0 | 100% |
| EU act citations: wrong act type, title, unknown CELEX, near number | | 30 | 17 | 0 | 13 | 57% |
| EU act citations: cited act no longer in force | | 40 | 12 | 3 | 25 | 30% (+8% fixed) |
| One-word typos | 100 | 10 | 10 | 0 | 0 | 100% |
| Near-duplicate paragraphs | 751 | 61 | 3 | 0 | 58 | 5% |
| Dated entry into force / retroactivity | 20 | 20 | 3 | 3 | 14 | 15% |
| Cross-reference pointing to the wrong content | | 3 | 2 | 0 | 1 | 67% |
| References to laws that no longer exist ("zakon kojim se uređuje X") | 2,593 | 100 | 16 | 0 | 84 | 16% |
| Abolished bodies | | 8 | 1 | 1 | 6 | 13% |

Precision is the share of verified candidates that were real defects still in force. It
tells how much of each detector's unverified remainder is likely real: roughly 16% of the
2,493 lower-tier stale-reference candidates, for example, would be about 400 more stale
references, but those were not verified and are not counted as findings.

The 28 "zombie laws" confirmed in the bodies check are errors in **our** catalogue (laws
repealed by a successor whose title differs), not defects in the legislation. They were
removed from the set of laws in force before the bylaw review (Appendix D1).

## Method

- **Corpus.** Every NN act in the index was cached locally; laws were consolidated from the base act and every amendment; bylaws were catalogued with their legal basis (preamble), amendments and repeals (by later bylaws, and by the final provisions of laws, including repeal lists). Status is "apparently in force": no repeal found.
- **Semantic review.** Reviewers read the bylaw, the cited articles of the law (with every amending act), the Ustav and, where relevant, EU law, and reported each defect with exact NN quotes, a category, a severity and a confidence. Every quote was checked by script against the NN text. Pilot: two independent reviewers per bylaw; scale: one reviewer per bylaw. An adjudicator, told to refute each finding, then decided every finding rated certain or arguable and every high-severity one; only CONFIRMED findings are counted.
- **Samples.** The risk stratum ranks in-force bylaws by the density of rights-affecting provisions (conditions, duties, fees, sanctions, deadlines) and by mechanical flags, at most three per law. The random stratum is a uniform sample of the rest published from 2015; the older random stratum is a uniform sample of those published before 2015. Only the two random strata are used for projections. A drawn bylaw that turned out repealed or lapsed was not reviewed; it counts toward the share in force, which scales each projection.
- **Mechanical checks.** Detectors over the whole catalogue (H1 missing bylaws, H2 orphans, H3 no authorisation, H4 retroactivity, H5 rules published only on websites, H6 stale legal basis); a sample of each was verified by hand, which gives the precision quoted above.
- **Severity.** high = limits a right, imposes a duty, fee or sanction, or removes a remedy without legal basis, or is retroactive to someone's detriment; medium = a real conflict of narrower effect; low = formal (wrong references, wrong NN numbers).

## Limits

- Not covered: acts outside NN (HNB and agency acts published elsewhere, municipal acts, technical rules on websites), Tehnički propisi and Programi as a class, and court practice beyond the Constitutional Court (odluke.sudovi.hr was not crawled).
- Some acts are not in our cache (mostly pre-2015 bylaws); a bylaw whose repeal is in an uncached act is wrongly counted as in force. Our consolidated law texts can miss an amendment; reviewers were told to check the amending acts themselves.
- Reviewers and adjudicators are language models working from the NN text only: no legislative history, no ministry practice, no unpublished acts. A confirmed finding is a well-founded legal argument with exact quotes, not a court ruling. In the bylaw reviews EU law was checked from the cited CELEX texts where cached, otherwise from memory and rated lower; the EU review (Appendix F) used only cached texts.
- Projections assume the verified samples are representative of their pools; samples took the strongest candidates first, so the projections lean high. The bylaw projections rest on two random samples of about 30 bylaws each, hence the wide intervals.
- The catalogue overstates how many older bylaws are in force. A bylaw counts as in force when no repeal was found, and many repeals sit in places the catalogue does not parse (a law's final provisions, a successor bylaw that does not name it) or come from the act being spent (annual and quarterly orders, one-off measures). Of 30 older bylaws drawn at random, 6 turned out repealed or lapsed; of 30 older H3/H4 candidates, 26 did. The projections are scaled by the share found in force.
- Severity was set by each adjudicator from one written scale, but calibration varied: some rated every fee or sanction without legal basis high, others kept close calls at medium. Treat the high/medium line as approximate.
- Known errors in our own data, found by reviewers: the consolidated Zakon o cestama missed the 2013 rewrite of čl. 71 st. 1; the consolidated Zakon o posebnim pravima predsjednika missed part of the 2013 amendment; the catalogue missed the repeal of bylaw 1993/78/1600 by the 1996 Zakon o obnovi (čl. 70) and some repeal lists in laws. Reviewers checked the NN amending acts themselves, so findings rest on the NN text, but the catalogue's in-force counts carry this error.

## Cost of this check (tokens)

From 2026-12-04T13:36:25Z to 2026-12-23T13:02:15+00:00: **11,263,469,353 tokens** in 65,095 model requests: 10,813,281,511 read from the prompt cache, 370,545,363 new input, 79,642,479 output (of which 45,979,692 thinking). Main session 1,136,622,624; 1373 sub-agents 10,126,846,729. Counted from the session logs, each request once.

| Work | Agents | Total tokens | Output tokens |
|---|---|---|---|
| Adjudicate law-group | 399 | 3,957,900,569 | 28,581,371 |
| Law-group review | 402 | 2,069,426,394 | 16,080,093 |
| EU review | 189 | 764,675,100 | 6,112,804 |
| Scale review | 36 | 660,745,308 | 3,988,123 |
| Adjudicate EU | 96 | 413,362,177 | 4,021,833 |
| Adjudicate scale batch | 42 | 409,574,695 | 2,984,535 |
| Maintainer's private work (not in this repository) | 60 | 394,324,836 | 4,393,382 |
| Pilot review | 16 | 305,857,824 | 2,289,674 |
| Hostile test EU | 22 | 151,329,946 | 1,149,517 |
| Adjudicate pilot batch | 6 | 69,557,054 | 495,900 |
| Verify re-enactment of annulled laws | 1 | 48,652,936 | 146,373 |
| Verify orphan bylaws pack H2-1 | 1 | 43,581,266 | 203,364 |
| other verification (90 kinds) | 103 | 837,858,624 | 5,396,643 |

## Appendices

A. Bylaws checked against laws, the Ustav and EU law (all confirmed findings, with quotes)  
B. Laws in force: verified defects  
C. Constitutional Court decisions and retroactive laws  
D. Our data: corrections and limits  
E. Mechanical checks of bylaws: verified samples  
F. Laws and bylaws checked against EU directives (all confirmed findings, with quotes)
