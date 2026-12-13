# Niobium has one main source; for steel's other alloying metals, exposure depends on the buyer

The [research note](steel-alloys-chain.html) sets out what the EU imports of steel's alloying metals, by customs line,
declared origin and member state; what the customs lines hold; Europe's own production and plants; four dated
episodes (energy prices from 2021, the Russian import ban, the South African and Zimbabwean output fall, the 2025
safeguard); what the lines miss; and EU recycling rates. The world sections of 25 and 26 November 2026 follow: where
six alloying metals are mined, where the alloys are made and where six importing markets buy them. The
[claim register](PRODUCTION.md) records each change.

Run `python steel-alloys-chain/record_steel.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, company and association figures, as transcribed and checked on 25 November 2026, and the `europe` block (parameters, sources and quotations added 13 December 2026);
- `article.html.in`: the page text;
- `out/steel_exposure.json`: trade by weight and each market's suppliers, written by `extract_exposure.py` from the local BACI extract;
- `out/steel_trade.json`: trade by value, written by `extract_baci.py`;
- `content_inputs.json`: metal content of each alloy by origin, from US import records and USGS tables;
- `data/`: EU imports, production, plants, dated statements and legal texts, recycling rates, Japan's and the US's finer lines (see [data/README.md](data/README.md)).

It writes the page and `out/steel_chain.json` (inputs, results and the chokepoint-map entry).
`pull_europe_steel.py` refreshes the Eurostat tables in `data/` from downloads kept outside the repository; the site build does not run it.
Tests: `python -m pytest steel-alloys-chain -q`.

## Calculations

- Mine shares divide each country's 2024 figure by the published USGS world total, in the unit of each chapter.
- Trade shares are by customs net weight from BACI, for 2024, with 2019 for comparison. Ferrochromium is HS 720241 plus 720249. Ferromanganese is 720211, 720219 and 720230 (ferrosilicomanganese). Ferronickel is 720260, which includes nickel pig iron.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- China's 2023 ferrochromium share divides the USGS country figure by the USGS world total. The 2025 figure sums the regional figures of the industry association, which prints no total.
- Grams of niobium per tonne of steel = per cent by weight times 10,000.
- Contained metal = tonnage by origin and six-digit code times that origin's content. Where an origin has no figure, the low and high cases use the lowest and highest measured contents for the code. A leading exporter's share of contained metal is given as a range: its low case against the others' high case, and the reverse.
- EU shares: an origin's (or member state's) net mass divided by the EU-27 extra-EU total for the product and year; products sum the CN8 lines listed in `EU_PRODUCTS`.
- Chromium in EU high-carbon ferrochromium (Modelled) = sum over origins of tonnes times the US-measured chromium content (origins without one take the middle of the US measurements); low and high put each origin at the association's band edge for charge chrome (45% to 56%) or high-carbon ferrochromium (60% to 70%).
- Chromium in EU chromium ore (Modelled) = gross tonnes times Cr2O3 grade (45%; range 34% to 48%) times 0.6842.
- Implied nickel in Indonesian goods under the ferronickel line (Modelled) = (Indonesian euros per kg / Brazilian euros per kg, 2024) times 25.5%.
- Chromium in imported stainless steel (Modelled) = tonnes under headings 7218 to 7223 times 10.5%, 16% and 18%.
- Safeguard comparison: December 2025 to September 2026 against December 2024 to September 2025, by origin.

The builder stops if country rows do not add to the world totals, if EU origins do not add to the published extra-EU
totals, or if any sentence that states a result in words no longer matches the data.
