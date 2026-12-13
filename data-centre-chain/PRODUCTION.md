# Data-centre deployment evidence register

Review version dated 24 November 2026. The audit covers the article, its
rendered trade and source panels, the chain JSON and the Value Chains card.
The original page returned an empty main heading, findings, trade rows,
methods and sources with scripting disabled. With scripting enabled, the
shared renderer populated those sections successfully from the checked-in
evidence and trade files.

Grades apply to each use of evidence. **A** = directly documented observation
or auditable descriptive calculation. **B** = source-reported estimate,
projection or disclosure with a defined scope. **C** = indirect evidence for
the claim at issue. **D** = unverified hypothesis or illustrative assumption.
Each row records the reviewed publication treatment.

| Original claim or display | Measure, period and source | Grade | Finding and correction |
|---|---|---|---|
| “The chip is ready — the power isn't”, and variants in the hero, finding, stats, chart note, method table, card and map record. | Unspecified projects, dates and denominator. [IEA 2026 summary](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary), “Across the AI value chain”. | D | Replace the assertion of a universal binding constraint. The IEA reports tight advanced chip manufacturing and high-bandwidth memory supply alongside electrical constraints. The published record gives no distribution of binding project constraints. |
| Securing accelerators means power is the next binding input. | Implicit sequence, without installation dates or measures of ready IT capacity. | D | Replace with a question about which tasks determine the commissioning date. Procurement, grid and construction work can overlap. |
| Global data-centre electricity doubles from 485 to 950 TWh, or about 3% of global electricity. | Annual global electricity use for all data centres. Estimated 2025 base and central 2030 projection. [IEA 2026 summary](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary), electricity demand section. | B | Retain and identify both data vintages and the 2030 denominator. The figures describe electricity use across all data centres. |
| The US history rose from about 60 to 176 TWh and was labelled “measured”. | Annual US electricity estimates for 2014 and 2023. [Berkeley Lab 2024 report](https://eta-publications.lbl.gov/publications/2024-lbnl-data-center-energy-usage-report), executive summary and Figure ES-1. [DOE release](https://www.energy.gov/articles/doe-releases-new-report-evaluating-increase-electricity-demand-data-centers), key findings. | B | Retain the two dated estimates and roughly threefold change. Berkeley Lab models historical demand using shipment and equipment data. Use a table for the two endpoints instead of drawing an intermediate year. |
| US consumption at 325–580 TWh in 2028, up to about 12% of national electricity. | Berkeley Lab 2024 scenario range, equivalent to 6.7–12% of US electricity. [Berkeley Lab](https://eta-publications.lbl.gov/publications/2024-lbnl-data-center-energy-usage-report), executive summary and Figure ES-1. | B | Retain the range as a scenario. The national endpoint trend alone cannot identify the share caused by AI or the site-level binding constraint. |
| Three global demand values for 2035, with weaker efficiency offered as the Lift-Off driver. | Annual global TWh, [IEA 2025](https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai), “Exploring the sensitivity of future data centre electricity consumption”. | B | Keep Headwinds around 700 and Base around 1,200, present Lift-Off as above 1,700, and add High Efficiency around 970. Lift-Off assumes higher adoption, more flexible deployment and a more resilient supply chain. The scenarios give conditional outcomes rather than statistical bounds. |
| Chips, servers, facility equipment, and grid and site describe four stages. | Functional dependencies, no measured supplier-to-site flows. [IEA 2025](https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai), demand and location sections, and [silicon study](../silicon-chip/silicon-chain.html). | B | Retain the systems and explain concurrency, compatibility and commissioning. A separate numerical measure is needed for useful compute. |
| Advanced logic, HBM and packaging can affect hardware delivery. | Industry conditions and forward outlook as reported in April 2026. [IEA 2026 summary](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary), industry bottlenecks. | B | Retain as a source-reported risk. Avoid turning a market constraint into a delay attributed to a particular site. |
| Transformers have multi-year delivery times, and grid connection queues delay capacity. | US large power transformers rated at 100 MVA or more, lead times commonly quoted in the July 2024 report, and global planned capacity at risk through 2030. [US DOE 2024, p. 2](https://www.energy.gov/sites/default/files/2024-10/EXEC-2022-001242%20-%20Large%20Power%20Transformer%20Resilience%20Report%207-10-24.pdf) and [IEA 2025, Figure 2.27](https://www.iea.org/reports/energy-and-ai/ai-and-energy-security). | B | Attribute the commonly quoted 36 months to large power transformers in the DOE report. Separate equipment lead time from site installation and connection. The IEA estimates around one-fifth of planned capacity was at risk, a model result for capacity rather than observed delays or a count of projects. |
| Transformers are the emerging bottleneck for AI. | Customs unit values and tonnes in 2023–24 versus 2012–20. [Atlas grid-trade note](../grid-trade.html), §4.2 and §5. | C | Replace with the comparative evidence. The heavy-machinery gaps were +19% for unit value and +17% for tonnes. The electrical-equipment gaps were +10% and +9%, with 95% intervals that include zero. The filed pre-trend rule failed. The observations are compatible with broader electrification and cannot identify an AI-specific or transformer-specific causal effect. |
| Equipment trade shows which inputs are limiting or where qualified capacity sits. | [Atlas AI build-out](../ai-buildout.html), “World trade, 2019 and 2024”. Liquid-dielectric transformers’ market-value shares and selected chip lines, classed by HS. | C | Retain the sourcing context. The transformer lines have lower export HHI than the three chip lines in that snapshot. Export values measure shipments and re-exports, while qualification, technical specifications and spare manufacturing slots require other sources. |
| “Automatic data-processing units (servers)” for HS 847150 and processors for HS 854231. | Nominal world exports and leading exporter’s share. [CEPII BACI V202601](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html), 2002–2024 archive, HS02 through 2016 and HS17 from 2017. | A for reported trades, C for chip or server capability | Relabel both broad lines. HS 847150 includes other processing units. HS 854231 covers processors and controllers and cannot isolate AI accelerators at six digits. **Corrected, 12 December 2026:** the US tariff schedule has a statistical line for graphics processing units, so the statement does not hold for US imports (see the note at the end). Value is unavailable for the latter under the selected pre-2017 nomenclature. The pre-2017 bins are not true zeros. |
| The physical facility uses copper, steel, aluminium, batteries and water. No bulk material is uniquely limiting. | Possible facility inputs, without a site design, cooling system, quantities or sourcing. [IEA 2025](https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai), components and cooling. | C for design, D for universal material claim | Keep examples and explain cooling and backup choices vary. Remove the universal claim and any implied material bill of quantities. |
| Grid readiness stands for operating electricity and for usable computing. | Facility and IT capacity measured in MW, energy in TWh per year, and work delivered in workload-specific units. [IEA 2025](https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai), demand definitions. | D as an equivalence | Define each unit and retain separate electrical acceptance, firm service, cooling, hardware delivery and integrated commissioning. |
| China's position in transformer steel expanded. | Share of world export value of the combined wide and narrow grain-oriented electrical steel lines. [Atlas grid-trade note](../grid-trade.html), §4.4, 2019–2024. | A for the calculation, C for qualified supply | Add the move from 12% to 32% as a sourcing observation. Production capacity, approved grades and steel embedded in transformers require different data. |
| A local power approval can be a separate gate. | [TVA board minutes, pp. 8–9](https://tva-azr-eastus-cdn-ep-tvawcm-prd.azureedge.net/cdn-tvawcma/docs/default-source/about-tva/board-of-directors/february-11--2026/february-11-2026-board-meeting-minutes.pdf?sfvrsn=1658d52d_1#page=8), 11 February 2026, adopted resolution for conditional additional firm service of 150 MW for CTC Property, LLC, served through Memphis Light, Gas and Water. The minutes do not state the use of the load. | A for the adopted resolution | Use as a documented condition on firm service. The minutes give no energization date or measured project delay. |
| A project with a secured grid connection can still be waiting for permission. | [Woodlands Park appeal](https://acp.planninginspectorate.gov.uk/ViewDocument.aspx?fileid=63029892), §§1–5 of decision letter and inspector ¶5.3. Council refusal followed by planning permission on appeal, 9 July 2025. | A for the decision, B for the reported grid agreement | Add as a distinct local prerequisite. The permission and reported connection agreement do not establish the commissioning date. |

## Where the new work adds to the sources

| Question | Existing evidence | Contribution and limit |
|---|---|---|
| How much electricity might data centres use? | IEA and Berkeley Lab estimates and scenarios. | Retain their vintages and scopes. The estimates establish scale, with no claim of new demand measurement. |
| Was the transformer shock unique? | The Atlas already ran the comparative customs test. | Reuse the estimates and intervals. Shared electrification is a plausible explanation. Evidence that would test it includes order books, factory slots and lead times by rated equipment class and end user, plus comparable electrical goods. |
| Which dependency moves the commissioning date? | Public project records document selected milestones and contractual gates. | Compare what two records establish, and use an explicit dependency network to show which intervention matters under stated assumptions. This is a calculation exercise, with no empirical estimate of a typical project's lead time. |

## Publication outline and remaining evidence

The revised article opens with the commissioning question, then presents the
energy evidence, hardware and electrical systems, trade comparisons,
project records and a worked scheduling example. Static tables show the
evidence and core comparisons. The trade year control adds detail after the
page loads. A scheduling timeline with parallel tasks and a scenario
comparison by usable IT MW would be useful when matched project data exist.

A project comparison needs dated site permits, delivery and acceptance
milestones, utility service dates, equipment specifications and evidence of
other concurrent causes. The evidence above does not show how often each
constraint binds or whether shared electrical manufacturing explains the
bulk of observed delays. Those claims require matched projects or audited
industry order and capacity data.

**Corrections on review, 24 November 2026.** Checked against the sources: Berkeley Lab gives "about 60 TWh" for 2014 (58 had been read off a chart); the IEA summary page carries no publication month; the DOE report says 36-month lead times are "commonly quoted" (report dated July 2024), not that they were common in 2024; the TVA minutes name CTC Property, LLC and do not say the load is a data centre; in the Iver appeal the firm with the grid connection is the data-centre provider agreeing to buy the site.

**Correction, 12 December 2026.** The customs table said of HS 854231 that "the line cannot isolate AI accelerators". Checked against the schedules: the HS text of 8542.31 is "Processors and controllers, whether or not combined with memories, converters, logic circuits, amplifiers, clock and timing circuits, or other circuits" (WCO, HS 2022, Chapter 85), with no split by type. The Combined Nomenclature for 2025 (Regulation (EU) 2024/2522) divides it into 8542 31 11 "Multi-component integrated circuits (MCOs)", 8542 31 19 "Other" and 8542 31 90 "Other", by form of circuit. The US tariff schedule (2026 Revision 24) lists under 8542.31.00, "Processors (including microprocessors)", the statistical line 8542.31.00.40 "Graphics processing units (GPUs)", counted in number. The Change Record of the 2024 Revision 4 reads "8542.31.0040 Established July 1, 2024 484(f)"; the chapter of 2024 Revision 3 carries only 8542.31.00.01. So accelerators cannot be isolated at six digits or in EU lines; US imports of GPUs entered as integrated circuits can, from 1 July 2024; accelerators built into servers cannot. The coverage note, one paragraph and a dated note on the page say so. The line counts all GPUs, not AI accelerators as such. No US figures were retrieved or added. The coverage notes now sit in `record_data_centre.py`, which stops if a note uses the withdrawn wording or if the code and date of the US line change.

## Rebuild of 13 December 2026

The page of 24 November 2026 rested, beyond borrowed figures, on an assumed schedule and two project anecdotes. It was rebuilt on records: decisions and statements of regulators, municipalities and grid operators in Ireland, the Netherlands, Germany, Sweden, Denmark and Finland; official statistics of data-centre electricity use (CSO Ireland table MEC02, Eurostat isoc_env_ict_nrg, CBS); the energy performance that data centres reported to the EU scheme (COM(2026) 500); lead times published by ENTSO-E, the IEA, the US Department of Energy and a US national laboratory, a consultancy and two manufacturers; and EU customs (Comext DS-045409, 32 CN lines) and PRODCOM statistics for data-centre equipment. The title, address, hero, footer, chokepoint keys and mechanism, the trade appendix and the correction of 12 December 2026 are kept.

### Disposition of every claim of the page of 24 November 2026

| Claim or display | Evidence checked | Disposition |
|---|---|---|
| Hero and deck: an operating data centre needs servers, electrical equipment, firm power and a facility; which dependency sets the date varies by project | Records of rationed grid access in four member states; no project-level sample found | **Qualified**. Kept as hero. The page now says that no record gives the binding gate for a sample of projects. |
| Research question | | **Supported**, kept. |
| World 485 TWh (2025) and 950 TWh (2030) | IEA 2026 | **Supported**, moved to "World and US electricity estimates". |
| About 3% of world electricity in 2030 | IEA 2026 | **Not carried forward**: answers no question about European deployment. |
| US 60 and 176 TWh, 325 to 580 TWh in 2028 | Berkeley Lab 2024 | **Supported**, kept in the same table. |
| IEA 2035 scenarios (details table) | IEA 2025 | **Not carried forward**: global scenarios; EU and member-state figures replace them. |
| One-fifth of planned capacity at risk from grid constraints | IEA 2025, Figure 2.27 | **Supported**, kept with its label as a model result. |
| High-bandwidth memory shortages to at least end-2027 | IEA 2026 | **Supported**, kept as the IEA's expectation. |
| Four stages (hardware, utility, electrical, facility) | | **Supported**, kept. |
| Paragraph "Manufacturing concentration describes where capability sits ..." | | **Not carried forward**: replaced by EU imports by origin and member state and by PRODCOM output. |
| DOE: 36-month lead times commonly quoted for transformers of 100 MVA or more, up to 60 | DOE July 2024, p. 2, re-read | **Supported**; now beside ENTSO-E (at least 36 months for 245 to 420 kV, 30 October 2026) and others in a lead-time table. |
| Transformer trade comparison (+19%, +17%, +10%, +9%; pre-trend rule failed) | `out/buildout_study.json` | **Supported**, kept. |
| China's share of world GOES export value 12% (2019) to 32% (2024) | same | **Supported**, kept. |
| World export table for HS 847150 and 854231 with leading exporters | BACI V202601 | **Qualified**: moved to an appendix; the EU import table by origin and member state answers the sourcing question. |
| Coverage notes and the US GPU line (correction of 12 December 2026) | | **Supported**, kept word for word with the dated note. |
| Firm power in Memphis (TVA, 11 February 2026) | | **Replaced** as evidence by the Irish, Dutch, German and Nordic records; kept in a closed "earlier cases" panel with a dated note. Not shown to be a data centre. |
| Woodlands Park, Iver (9 July 2025) | | **Replaced**, same treatment. No operational date found. |
| Illustrative schedule: 100 MW phase, 2027-01 start, durations of `deployment_assumptions.json`, baseline 2029-10, 27 combinations from month 29 to 42 | No source for any duration | **Withdrawn** as a finding. Inputs and results kept in `deployment_assumptions.json` and under `superseded_schedule` in the evidence JSON, with a dated note on the page. Replaced by an illustration of published waits (Modelled only in converting statement dates to months). |
| Design PUE 1.25 | COM(2026) 500: EU energy-weighted 1.36 reported; member states with three or more reporters 1.15 to 1.66; five below 1.25 | **Corrected**: the field value is shown; 1.25 is marked as the earlier assumption. |
| Transformer procurement 16 months (10 to 26) | ENTSO-E, IEA, DOE, Wood Mackenzie | **Corrected**: below every published power-transformer figure (shortest about 29 months); inside the DOE's 12 to 24 months for distribution transformers in 2024. |
| Usable IT power equals 100 MW on commissioning day | UBA: about 35% of connected load used; EirGrid: 30% and 34% of contracted capacity drawn; IEA Europe capacity factor 48% | **Corrected** by the utilisation records. |
| "A representative estimate of delays would need matched project records" | No EU operator reached publishes a project-level queue | **Supported**, now stated under "What is not known" after trying CSO, CRU, EirGrid, TenneT, Liander, Netbeheer Nederland, NRM, the Bundesnetzagentur, Svenska kraftnät, Energinet, Fingrid, NESO, Ofgem and Elia (refused). |

### What was added, and from which evidence

- Ireland: CSO MEC02 series 2015 to 2025 (chart); CRU/21/124 (23 November 2021) and CRU2025236 (12 December 2025) quoted; connection status of November 2021 (CRU/21/124 p. 17); contracted MVA for 2021, 2022 and 2025 (EirGrid); EirGrid's overview of May 2026 ("fully constrained"; new western connections from the mid-2030s); the Government statement of July 2022.
- Netherlands: the Haarlemmermeer and Amsterdam decisions of 11 July 2019; caps of 750 MVA and 670 MVA to 2030; the 2025 revision ("no room left for growth"); the national hyperscale rule in force from 1 January 2024; TenneT (19 December 2024) and Liander (15 January 2026) on waits; CBS 2025 (provisional); TenneT's queue at 30 June 2026.
- Germany: NRM's pro-rata allocation in Frankfurt and its "mid-2030s" statement; the Federal Environment Agency's reading of the federal register (319 data centres, about 35% load).
- Queues: Svenska kraftnät (8,200 MW of data-centre demand, 1 December 2026; pause to 30 June 2027), Energinet (30 November 2026), Fingrid (3 March 2026), Ofgem for Great Britain.
- Member states: Eurostat electricity 2024, impact-assessment capacity 2025 (estimate), reported PUE (chart labels of COM(2026) 500, checked against the rendered chart).
- EU totals by scope, with the IEA's definition of "Europe" printed beside the Commission's use of 68 TWh as an EU figure (contrary evidence on the page).
- Lead times by equipment, with date, body and class; PUE in practice.
- EU imports under 32 CN lines (servers, boards, processors, memory, storage, network, transformers by size, switchgear, static converters, batteries, generating sets, cooling), by origin and importing member state, 2022 and 2025; monthly processing-unit imports from January 2024 to September 2026; transformers by size beside PRODCOM output.

### Findings of the review

1. The gate the public record documents in Europe is grid access: published decisions ration new data-centre connections in Ireland (since 2021), the Netherlands (since 2019), Denmark (30 November 2026) and Sweden (pause to 30 June 2027).
2. Where operators name a connection year, the wait from the statement (97 to 120 months) is longer than any published equipment lead time on the page (at most 60 months).
3. The reported field PUE in the EU (1.36) is above the 1.25 the page had assumed; data centres use well under their connected capacity.
4. EU imports of processing units more than doubled in value between 2022 and 2025 with fewer items. EU plants sold more transformers above 10 MVA by value than the EU imported, while those imports rose about eightfold, more than half of Chinese declared origin by value. The item counts declared under that line (50,124 items in 2025 at about EUR 18,700 each, against EUR 1.38 million per EU-made unit) do not fit its rating, so the Chinese share may include goods of lower rating declared under it; the page says so.

### Not found or not opened (to open by hand)

- The Commission's dashboard of the reporting scheme (https://link.europa.eu/q7x39t): an interactive application whose data connection refused automated requests. Look for the 2025 reporting set: sites, energy, installed IT power and PUE by member state. A third-party copy exists and was not used.
- The two technical reports for DG ENER on the reporting scheme (op.europa.eu, July and October 2025): refused by a firewall challenge. Look for reporting data centres by member state and the PUE distribution.
- EUR-Lex (AI Continent Action Plan COM(2025) 165; Delegated Regulation 2024/1364, Annex IV): automated requests refused.
- Elia's grid hosting capacity page (Belgium): refused. Look for a data-centre demand row in MW.
- Bundestag documents on data centres (bot check), Süwag and Syna report pages (refused), the federal register's statistics export (refused).
- ERCOT (refused on 12 December 2026, not retried).
- Sold reports on transformer and data-centre equipment lead times (Wood Mackenzie): only their free summaries were used.

### Not done

- No project-level distribution of connection waits: no EU operator reached publishes one.
- No estimate of the data-centre share of any customs line: no published factor.
- PRODCOM output for generating sets, switchgear, batteries and cooling was not fetched; only processing units, processors and transformers (from the shared layer).
- US imports under 8542.31.00.40 remain unshown (the Census API requires a key).
- Three quotations were checked by eye rather than by script because the saved text breaks them across columns or tables (CRU2025236 renewables requirement; EirGrid resource adequacy assessment p. 13; the Commission's dashboard description on its web page).
