# Baryte: claim and source audit

Evidence review dated 29 November 2026. The previous public page was an undated overview rendered by a script from
`out/baryte_chain.json`. Its text, evidence file and builder are in version history (the last commit before this review).
The dated source library (`library.md`, `library.html`) stays at its own address, unchanged.

Every source below was opened and read on 29 November 2026 and saved outside the repository. The transcribed
tables and quotations are in `evidence_inputs.json` (33 quotations, each found verbatim in the saved source; the yearbook
text was read from a text layer that keeps capitals, checked against the page image). The builder refuses to publish if
the USGS country rows do not add to the rounded world total, if the atlas's stored share differs from the one printed, if a
sentence on the page no longer matches the numbers, if the page has an unfilled field or an excluded word or dash, or if a
sentence with a country, a percentage and a mining word gives anything other than India's 32% of 2024.

Units. USGS summary: thousand tonnes of barite, estimates unless marked reported; the world total excludes the United
States. USGS yearbook, World Mining Data, BGS and Indian Bureau of Mines: tonnes. Trade: US dollars by value, tonnes of
customs net weight by weight, HS 251110 (natural barium sulphate) unless another code is named. Crude and ground baryte are
separated only in US ten-digit lines (2511.10.5000 crude, 2511.10.1000 ground).

| Previous claim, statistic or label | Source and verification | Disposition |
| --- | --- | --- |
| Page title "You can't drill a well without this invisible mineral". | Rhetorical; "invisible" is not a measured property. | **Replaced** by the new heading. |
| Meta description: baryte is "the dense weighting agent in drilling mud that stops wells blowing out; abundant and diversified (India/China/Morocco) - no chokepoint, but no substitute." | USGS 2026: "no large-scale alternatives to barite in oil- and gas-drilling fluids", with calcium carbonate, hematite, ilmenite and manganese tetroxide used in specific circumstances. Leading producers differ by record (USGS India; World Mining Data and BGS China, with Laos third). | **Qualified.** Description is the new deck. |
| Eyebrow "Product-chain pilot · the mineral in the mud". | Framing. | **Not carried forward.** Eyebrow names the subject. |
| Headline "You can't drill an oil or gas well without this invisible mineral". | USGS supports the use; no source supports "can't" for every well (USGS names alternatives used in specific circumstances). | **Replaced** by a measured heading: India's 32% (USGS, estimate) and what each market buys. |
| Deck: baryte is "one of the most-used minerals almost no one has heard of". | Not measured. | **Not carried forward.** |
| Deck: its density weights drilling mud, holding back well pressure. | USGS yearbook 2022 (formation pressure, weighting agent); Indian Bureau of Mines (prevent blow-out). | **Supported.** |
| Deck: "Most baryte on Earth goes into that mud." | USGS yearbook 2022: about 70% of global consumption; Indian Bureau of Mines: about 80% of world output; European Commission 2023 application shares (EU assessment): drilling 20%, fillers 70%. US only: more than 90% (USGS 2026). | **Qualified.** All four figures printed with their basis; none states how the world share was measured. |
| Deck: "cheap, heavy, mined in many countries — and utterly essential". | USGS 2026 lists ten countries plus others; average US unit value of ground barite US$210 a tonne in 2024 (US, ex-works, not open-market prices). | **Qualified**; "utterly essential" **Not carried forward**. |
| Byline "baryte ore (India/China/Morocco) ≠ ground drilling-grade powder ≠ weighted drilling mud ≠ the well". | Stages are real; the page keeps crude and ground apart where sources do. | **Replaced** by the standard evidence-review byline. |
| Callout: "It has no severe chokepoint". | Atlas label, not a measurement. Output and export shares are spread (USGS 2024: India 32%, China 26%, Morocco 12%; BACI 2024 value: India 18%, China 18%, Morocco 15%, Laos 11%), but some importers buy from one supplier (Japan 97%, South Korea 95% from China, by weight). | **Qualified.** Verdict word not used; `mechanism: diffuse` kept. |
| Callout: "abundant and mined across India, China, Morocco, Kazakhstan and the US". | USGS 2026: all five produce; US output withheld, three companies at four Nevada operations. Laos is third in World Mining Data and BGS. | **Supported**; Laos added. |
| Callout and stat: density "about 4.5 times water". | No source read gives the mineral's density. USGS and API: drilling grade 4.2 specific gravity, 4.1 under the 2010 alternate; Indian standard 4.15 for drilling, 4.2 offshore. | **Corrected** to the grade specifications. |
| Callout: "there is no cheap substitute". | USGS 2026 substitutes paragraph; USGS yearbook 2022: alternatives "often more expensive" (not quoted, spans a page break). | **Supported** in USGS words. |
| Callout: "Demand rises and falls with drilling activity". | USGS 2026: rig counts used as an indicator, but use per rig rising; 2025 sales estimated up while rig counts fell. | **Qualified**; contrary evidence printed. |
| Callout: "the risk is not concentration but that an essential input is invisible until it is short". | Opinion. | **Not carried forward.** |
| Stat "drilling mud": most baryte weights drilling fluid (measured). | As above. | **Qualified** (US over 90%; world 70% or 80%; EU 20%). |
| Stat "no substitute" (measured). | USGS 2026. | **Supported** as "no large-scale alternatives". |
| Stat "diversified": India, China, Morocco, Kazakhstan and the US, "no single chokepoint" (measured). | As above. | **Qualified.** |
| Stat "invisible": "essential to every well, yet almost never discussed" (measured). | Not measured. | **Withdrawn.** |
| History title "A diversified mine, 2019 → 2024". | The series ran from 2000, not 2019. | **Corrected**; replaced by the three-record table and the USGS yearbook series 2019 to 2023. |
| History note: "BGS/USGS mine production, from the atlas's own data (the reliable public series is short)". | The plotted shares are BGS (2024: China 24%, India 17%, Morocco 9%), not USGS; the atlas's stored share is USGS (India 32%). The plotted series ran from 2000. | **Corrected.** Both printed, with World Mining Data. |
| History note: "India, China and Morocco lead ... no single country dominates". | USGS 2024: India, China, Morocco. World Mining Data and BGS 2024: China, India, Laos; Morocco fourth. | **Corrected.** |
| History note: "its supply story is about drilling demand and logistics, not a chokepoint". | Opinion. | **Not carried forward.** |
| History series India, China, Morocco (atlas `mined_years.json`, BGS shares, 2000 to 2024). | BGS 2024 rows checked (China 2,100,000 t, India 1,500,000 t estimates, Morocco 758,060 t). | **Replaced** by the 2024 table of three records and the chart. |
| Hop 1 "Mine": ore from India, China, Morocco, Kazakhstan, US. | As above. | **Supported**; Laos added. |
| Hop 2 "Grind": milled to API drilling-grade powder. | USGS yearbook 2022 (ground to API specifications). | **Supported.** |
| Hop 3 "Drilling mud": weighting agent controlling downhole pressure. | USGS yearbook 2022. | **Supported.** |
| Hop 4 "The well": oil and gas, plus barium chemicals, filler and "barium meals". | USGS 2026 (filler, contrast medium, radiation-shielding concrete); Indian Bureau of Mines (chemicals). | **Supported.** |
| Section "1 · Why every well needs it" / panel "The weighting agent". | As above. | **Supported**, heading not kept. |
| Panel: "Roughly the vast majority of world baryte is consumed this way, which ties its demand directly to drilling activity." | As above; USGS: use per rig rising. | **Qualified.** |
| Panel note "USGS Barite 2026; API." | USGS opened; API standard not opened (quoted through USGS). | **Qualified.** |
| Panel "No substitute at the price": alternatives (ilmenite, haematite) for special cases. | USGS 2026. | **Supported.** |
| Panel: "functionally irreplaceable in the mud — a quiet, essential dependency of the entire oil-and-gas industry (and of the sulfur and ammonia chains that ride on it)". | The cross-chain link is not supported by any source read. | **Not carried forward.** |
| Flag "cheap, inert, irreplaceable". | USGS yearbook 2022 lists inertness and low cost; "irreplaceable" overstated. | **Qualified.** |
| Section "2 · Diffuse by nature" / panel "Abundant and spread out". | As above. | **Qualified.** |
| Panel: "drilling-grade powder is produced regionally near where wells are drilled, because the mineral is cheap and heavy to ship". | USGS 2026: Nevada crude is ground in Nevada for Central and Western US drilling; other regions primarily use imported barite because ocean freight is cheaper than rail and truck. BACI 2024: 38% of India's exports by weight went to the United States, 33% to Saudi Arabia. Grinding is near wells; crude crosses oceans. | **Corrected.** |
| Panel: "There is no single-country chokepoint and no export lever". | No register of export measures was read. USGS yearbook 2022 reports China's mine closures since 2018 affecting drilling-grade exports (a domestic policy, as USGS states it). | **Withdrawn** ("no export lever" not tested); the USGS account is printed. |
| Panel: "it is the diffuse case, like cement". | Cross-chain comparison not tested. | **Not carried forward.** |
| Panel: "The supply concern is quality and local availability, not geopolitics." | Opinion. | **Not carried forward.** |
| Panel note "BGS/USGS." | Both opened. | **Supported.** |
| Section "3 · The other lives of barium": chemicals (pigments, glass, electronics), filler in paints and plastics, barium meal. | USGS 2026; Indian Bureau of Mines (glass, electronics through barium titanate, pigments). | **Supported.** |
| Panel: "the mineral's strategic weight, literally and figuratively, is in the drilling mud". | Wordplay. | **Not carried forward.** |
| Trade intro: BACI carries baryte (251110) and witherite (251120), "traded regionally near drilling demand". | BACI 2024: witherite US$2.7 million against US$939 million for baryte; large flows are intercontinental (India and Laos to the United States and Saudi Arabia). | **Corrected.** |
| Trade intro: "the diversified mine map is visible here, which is precisely the point: there is no chokepoint to find". | BACI 2024: exports spread by value (largest 18%); importers' supplies are not (Japan 97%, South Korea 95% from China; China 80% from Laos, by weight). | **Qualified**; each market printed. |
| Trade row boundary, 251110: "The drilling-grade mineral; cheap and heavy, so traded regionally near drilling demand." (text inside `out/baryte_trade.json`, left unchanged). | Code holds crude and ground, drilling and filler grades. | **Corrected** on the page (boundary text from `evidence_inputs.json`). The frozen JSON still carries the old sentence. |
| Trade row boundary, 251120: "A minor barium mineral; the diversified mine map is the point - no chokepoint to find." (frozen JSON). | Minor: yes. | **Corrected** on the page. |
| Method row "Mine · USGS/BGS mine share + history · diversified (India/China/Morocco) — no chokepoint". | As above. | **Replaced** by the output section with three records. |
| Method row "Use · drilling-mud demand · the vast majority of baryte; irreplaceable weighting agent". | As above. | **Qualified.** |
| Method row "Character · diffuse vs concentrated · essential but spread — a 'diffuse' chain". | Atlas label. | **Not carried forward** in the text; map entry keeps `mechanism: diffuse`. |
| Method row "Trade · BACI 251110/251120 baryte · raw mineral, traded regionally — flagged context". | As above. | **Corrected**; trade by weight and value and by market added. |
| Confidence tags "measured" on all stats and the history. | The figures behind them are estimates (USGS marks every India and China figure as estimated). | **Corrected**; map entry `conf: estimate`. |
| Source "USGS Mineral Commodity Summaries 2026 — Barite". | Opened. | **Supported.** |
| Source "BGS, World Mineral Statistics — barytes". | Opened (atlas store copy). | **Supported.** |
| Source "American Petroleum Institute — drilling-fluid (mud) specifications", linked to the API home page. | Home page holds no figures; the API standard is sold, not opened. The specification is quoted through USGS. | **Replaced** by the USGS citation. |
| Source "CEPII BACI V202601". | Opened through `baci.py`. | **Supported.** |
| Map entry: product "Oil & gas drilling mud"; stage "Mine"; physics "A cheap, heavy, abundant weighting mineral mined near demand (India/China/Morocco) — no chokepoint, but you can't drill without it"; holder "India · China · Morocco"; share "—"; conf "measured". | As above. | **Replaced**: stage "Baryte production and export"; physics from the API grades, USGS substitutes and transport cost; holder India, China, Morocco and Laos; share India 32% (USGS estimate) with World Mining Data and BGS, export shares, and three markets' suppliers; conf "estimate". `mechanism: diffuse` kept. |
| Related links: sulfur, copper, ammonia chains. | Copper and ammonia have no stated link. USGS names celestite and strontium carbonate as drilling-fluid alternatives. | **Replaced**: strontium chain added, sulfur kept, copper and ammonia dropped. |
| Accent colour `#7a7a6a`. | House palette. | **Not carried forward.** |

## Findings of the review

- USGS 2026 (2024, thousand tonnes, world total 8,000 excluding the United States): India 2,600 (32%), China 2,100 (26%),
  Morocco 930 (12%), Kazakhstan 650 (8%), Laos 250 (3%). For 2025 India 3,000 of 8,700 (34%). All estimates except Mexico,
  Pakistan and Turkey for 2024.
- World Mining Data 2026 (2024, includes the United States, 9,377,075 t): China 22% (reported), India 19% (estimated),
  Laos 16% (reported). BGS (2024, 8,670,722 t listed): China 24%, India 17%, Laos 17%. BGS and World Mining Data print the same
  Laos and Morocco figures. India's 2024 figure ranges from 1.5 to 2.6 million tonnes; Laos's from 250 to 1,490 thousand.
- Barytes became a minor mineral in India on 10 February 2015; producers report to states, and the Indian Bureau of Mines
  prints Andhra Pradesh at 2,735,439 t for 2019-20 and 1,212,038 t for 2020-21, nothing for 2021-22. USGS India reserves
  (51,000 thousand t) equal the Bureau's 2015 inventory.
- BACI 2024 (HS 251110): US$939 million; by weight (flows below US$15 a tonne left out) India 29%, Morocco 16%, Laos 14%,
  China 13%; by value India and China 18% each. China's exports fell from 1,829 to 809 thousand tonnes between 2017 and
  2024; Laos's rose from 76 to 847 thousand. Laos's exports are 3.4 times the USGS output figure.
- Markets by weight, 2024: United States 34% from India (23% by value), 17% Morocco, 16% China; EU 46% Morocco, 40% China;
  Japan 97% and South Korea 95% China; China 80% Laos. The United States and Saudi Arabia took 32% and 17% of world imports.
- US only (USGS): more than 90% of sales for drilling; net import reliance over 75%; import sources 2021-24 India 39%,
  China 21%, Morocco 19%, Mexico 14%. In 2023 crude was 87% of general imports but ground 58% of imports for consumption,
  because crude ground in free trade zones is recorded as ground.

## Contrary evidence printed on the page

- Leading producer: USGS India 32% (2024); World Mining Data and BGS China first. European Commission 2023: China 32% in its
  annex and 44% in its summary table for the same item (2016 to 2020).
- World use share: USGS yearbook about 70% drilling; Indian Bureau of Mines about 80%; European Commission application shares
  20% drilling and 70% fillers.
- Rig counts fell in 2025 while USGS estimates barite sales rose.
- BACI US imports 2,004 thousand tonnes in 2024 against USGS general imports of 1,810 thousand (11% above), and a BACI flow of
  901,782 t from the United States to Canada against 65 thousand tonnes of all US exports in USGS.
- India's exports exceed the BGS estimate of its output (120%), Morocco's exceed the USGS figure (106%).

## Not found or not opened

- American Petroleum Institute Specification 13A (sold, not opened); the 4.2 and 4.1 grades are quoted through USGS.
- Indian Minerals Yearbook 2023 (full volume) not opened; the 2022 barytes review is the latest read. State directorate and
  Andhra Pradesh Mineral Development Corporation figures not opened.
- USGS Minerals Yearbook text after 2022 (only the 2023 advance tables are published). The 2022 yearbook text gives Laos
  2022 output as "an estimated 200,000 t" while its table prints 302,709 t, reported; not resolved and not printed.
- World Mining Data Mexico (692,446 t for 2024) against USGS and BGS (244 thousand, reported); Kazakhstan above 1 million
  tonnes in World Mining Data for 2021 and 2022; not resolved.
- The European Commission study's Publications Office page was not fetched; the report was read from the copy in the atlas
  store (DOI 10.2873/725585). EUR-Lex text of the Critical Raw Materials Act not opened, so strategic-material status is not stated.
- No register of export restrictions was searched; no industry association (The Barytes Association) page was opened.
- Ten-digit trade lines outside the United States, which would separate crude from ground.

## Not done

- No reconciliation of the three output records and no world share on one agreed basis.
- No estimate of stocks, of substitution, or of how quickly another producer could replace a supplier.
- No expert review.
