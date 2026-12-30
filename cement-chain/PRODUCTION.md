# Cement chain: claim register and production notes

Page: `cement-chain.html` (address `cement-chain/cement-chain`), built by `record_cement.py` from `article.html.in`,
`evidence_inputs.json` and the tables in `data/`. Rebuild of 28 December 2026.

## Claims of the earlier page and what became of them

The earlier page (a typed record drawn in the browser, last changed in September 2026) made the claims below.

| Earlier claim | Checked against | Disposition |
|---|---|---|
| Title: "The most-used material on Earth has no chokepoint — only a carbon problem" | IPCC AR6 WGIII ch. 11; GCCA; Eurostat; EU ETS register | **Qualified.** Title changed on 30 December 2026 to "The EU makes its own cement but now imports its clinker"; the page now shows where the EU depends on outside supply (clinker, slag) and that the carbon rules shape that trade. A new title is proposed in the report. |
| Deck: concrete "the second-most-consumed substance after water" | GCCA site; IPCC AR6 WGIII ch. 11 | **Qualified.** Only an industry association states "most widely used material on earth after water"; the IPCC writes "the most consumed manufactured substance globally". No mass statistic across materials was found. |
| "cement alone is about 8% of global CO₂" (deck, stat, section 2) | Andrew (ESSD 2019); Global Carbon Budget 2025; IEA/WBCSD 2018; IPCC AR6 | **Corrected.** 8% is an upper bound ("could ... contribute as much as 8 %") that includes fuel and electricity; process emissions were 4% of global fossil CO2 in 2024 (Global Carbon Budget 2025). Both are printed with their scope. |
| "~60% chemistry": most cement CO2 is calcination | IPCC AR6 WGIII 11.4.1.2; Cement Europe roadmap 2024 | **Supported**, with its denominator: 60% of the direct emissions of cement making (energy and process), 2019 (IPCC). |
| "no chokepoint": limestone and kilns are everywhere; cement is made locally; supply is diffuse | Eurostat Comext; PRODCOM; EU ETS register; CRM 2023 study | **Qualified.** Limestone: import reliance 0% (CRM 2023), and the EU is a net exporter (Comext). Cement: made in the EU (159.6 Mt sold, 2024). Clinker: the EU moved from net exports of 2.2 Mt (2019) to net imports of 6.5 Mt (2025), 85% of imports from Türkiye, Algeria and Egypt. Slag imports rose 5.4 times, China first in 2025. |
| "China makes half — but not as a lever"; "China produces roughly half the world's cement" | USGS MCS 2026 | **Corrected.** China 45% of world cement production in 2025 (1,700 of 3,800 Mt, USGS estimate), 47% of clinker capacity; under 1% of the mass of EU clinker and cement imports in 2025, but 29% of EU slag imports. |
| "the United States, India, Europe and every other region make their own" | USGS MCS 2026 (US net import reliance 21% in 2025); Comext | **Corrected.** The United States' net import reliance was 21% of apparent consumption in 2025 (USGS estimate); the EU's imports of clinker and cement from outside the EU in 2025 (14.2 Mt) equal 9% of the mass of its cement sold in 2024 (159.6 Mt). |
| "There is no export chokepoint to weaponise" | style rule; Comext; CBAM texts | **Withdrawn** (wording). Replaced by the three-layer table and the control verdicts. |
| "cement is so cheap per tonne and so heavy that shipping it far makes no economic sense" | Comext unit values and origins | **Qualified.** Clinker and cement cross the Mediterranean and the Black Sea by sea: 14.2 Mt from outside the EU in 2025 at EUR 56 (clinker) to EUR 84 (grey cement) per tonne. Road haul is local; sea haul is not. |
| "Every condition that concentrates other chains — a scarce deposit, a hard-won capability, a by-product coupling — is simply absent" | EUROSLAG; Cement Europe; Comext 2618 | **Corrected.** Slag, the main clinker substitute, is a by-product of blast furnaces; EU production fell from 19.6 Mt (2024) to 17.8 Mt (2025) and imports reached 6.0 Mt. |
| "~1450 °C" kiln; limestone calcines to lime (hop 2) | general chemistry; not a figure of the new page | **Not carried forward.** |
| "Concrete — cement + aggregate + water — poured locally" (hop 4) | Comext 6810, 6811, 3824 50; EPDs | **Supported** and measured: cement inside imported concrete goods Modelled at 216 kt in 2025 (120 to 275), 3% of cement imported as cement. |
| "decarbonize, don't secure"; decision layer is clinker substitution, SCMs, CCS, novel binders | Innovation Fund fact sheets; Comext; EUROSLAG | **Qualified.** The two are linked: substitution rests partly on imported slag, and capture projects are running grants (17) or terminated (2), not plants. |
| "Cement is the purest 'diffuse' chain in the Chokepoint Map" | the three layers | **Qualified.** The chokepoint block keeps "diffuse" as its mechanism for the kiln stage; its physics, holder and share now carry the figures of clinker and slag imports. |
| Trade intro: BACI 252310 and 252329, "only a small share of cement is traded"; "the shares below" | BACI extract; Comext | **Replaced.** The page uses Eurostat at eight digits; the frozen BACI extract by value is kept as an appendix. |
| Method table: limestone "USGS reserves/production" | USGS MCS 2026 cement | **Corrected.** The USGS cement chapter does not table limestone; the page uses the CRM 2023 study and PRODCOM. |
| Sources: USGS cement, IEA cement 2023, GCCA Concrete Future, BACI | all reopened | **Replaced** by the documents in `data/documents.json`. |

## Rebuild of 28 December 2026

What was added, and from which evidence:

- **Question and three-sentence answer** at the top; each section header says which part it answers.
- **EU trade at eight digits** (Eurostat Comext DS-045409, update of 16 December 2026, annual 2019-2025, monthly to
  October 2026, by origin and member state): clinker, four cement lines, granulated slag, other slag and ash,
  gypsum, limestone, petroleum coke, concrete and fibre-cement goods, mortars. Unit values by origin as a labelled
  grade signal.
- **Three layers** (world production from USGS MCS 2026; EU import shares; documented links) for six stages.
- **The episode of 2026**: the definitive period of the carbon border adjustment mechanism, month by month, by
  origin; and the 2022 bans on Russian and Belarusian cement (Regulations (EU) 2022/576 and 2022/355).
- **Plant register from the EU emissions trading system** (Union Registry, verified emissions for 2025 released
  9 April 2026, compliance file of October 2026): 259 records under activity codes 29 and 6, emitting count and
  emissions by member state, the 15 records that stopped, matched to company statements where one was read.
- **Events, projects, capacity**: company annual reports 2025 (Heidelberg Materials, Holcim, Titan, Vicat, Buzzi,
  Cementir, CRH, Cemex, Votorantim, Cimpor, Molins/Secil), the Commission's Innovation Fund fact sheets (19 cement
  projects, 2 terminated); capacity kept apart from output; one scope-against-scope comparison (Buzzi).
- **Reconciliation** of PRODCOM cement output, ETS emissions, PRODCOM clinker and net clinker imports by year, with
  the reason PRODCOM's clinker series cannot be used (eight member states confidential; France 9.5 to 1.5 Mt).
- **Control**: owners of exporting plants from the owners' own filings (Heidelberg Materials, Holcim, Titan, Vicat,
  Cementir, OYAK Cimento, Carthage Cement, Votorantim), one verdict per origin, 11 documented links, the origin rule
  (Union Customs Code Article 60(2); no list rule for heading 2523) and CBAM's precursor rule.
- **Carbon rules**: CBAM factor schedule, default values by origin (Implementing Regulation (EU) 2025/2621 as replaced
  by 2026/1740), CBAM and ETS benchmarks, certificate prices; a Modelled charge per tonne by origin.
- **Specifications**: harmonised standards (EN 197-1, EN 450-1, EN 15167-1), the draft prEN 197-1 limits, the CN 2026
  legal texts and what each line mixes.
- **Inside goods** (Modelled, one-at-a-time factors from environmental product declarations) and clinker inside
  imported cement on three stated clinker shares.
- **EU reference sources**: CRM 2023 study (limestone, gypsum), SCRREEN factsheets; RMIS unavailable.

### Findings of the review
1. Clinker changed side: net exports of 2.2 Mt (2019), net imports of 6.5 Mt (2025).
2. Slag imports 1.12 Mt (2019) to 6.01 Mt (2025); China 29% of the mass in 2025, 4 tonnes in 2019.
3. Clinker imports January-October 2026 3.55 Mt against 5.58 Mt in 2025 (-36%), after 942 kt in December 2025.
4. ETS verified emissions -21% (2019-2024) against cement output -7%; free allocation 2025 above verified emissions 2025.
5. Türkiye has no own CBAM default value; Modelled charge EUR 74 per tonne of clinker against a customs value of EUR 56.

### Not found or not opened
JRC RMIS and the CLM BREF (services down until 3 January 2027); EN 197-1 Table 1 (paid standard); TARIC
descriptions and the TRON trade-defence database (script-driven pages); the Cementir 2025 ESEF report (403); OYAK's
own site; Secil's environmental statements; the GNR portal (account); ECOBA statistics after 2016; any company
statement of clinker tonnage shipped to the EU; any slag seller-buyer pair.

### Not done
Deposit tables of the exporting countries' limestone (the producing countries' geological reports were not read);
plant-level clinker capacity by status (not published); Japanese and Chinese national tariff splits.
