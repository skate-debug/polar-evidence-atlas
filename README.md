# Earth & Ocean Evidence Atlas

[Atlas overview / 图谱概览](https://skate-debug.github.io/polar-evidence-atlas/#intro) · [Review releases / 核查更新](https://skate-debug.github.io/polar-evidence-atlas/#updates) · [Evidence explorer / 证据浏览器](https://skate-debug.github.io/polar-evidence-atlas/#explorer) · [Field literature / 领域文献](https://skate-debug.github.io/polar-evidence-atlas/#fieldLibraryPanel)

[South China Sea cold seeps / 南海冷泉](https://skate-debug.github.io/polar-evidence-atlas/?collection=scs-cold-seeps) · [Cold seeps across regions / 全球冷泉比较](https://skate-debug.github.io/polar-evidence-atlas/?collection=global-cold-seeps) · [Discussion comparison guide / 讨论比较指南](article/cold-seep-discussion-comparisons.md)

[Sanya–Arctic voyage reading guide / 三亚至北极航次阅读指南](article/sanya-arctic-voyage-literature-guide.md) · [95-reference APA 7 reading set / 95 篇专题参考文献](references/arctic-voyage-apa7.md)

[Field literature: recent works and classics / 领域文献：近期与经典](dist/field-literature-summary.md) · [Highly cited classics, APA 7 / 高被引经典文献](references/field-classics-apa7.md)

Formerly **Polar Evidence Atlas**. Search the bilingual atlas by topic, place, author or DOI, or open a study from the illustrated habitat guide. The evidence explorer is separate from the discovery inventories. The legacy explorer URL forwards to the same site, preserving query and anchor links.

An updateable, citation-first knowledge graph for:

- Antarctic viruses
- Arctic viruses
- Antarctic prokaryotes
- Arctic prokaryotes
- Arctic and Antarctic eukaryotes
- Polar geography, geology, geochemistry, nutrients, and hydrological/ocean circulation
- South China Sea cold-seep microorganisms in water, sediments, interfaces, and host-associated communities
- Cold-seep comparisons from other ocean regions for manuscript discussion, with explicitly labeled mechanistic and habitat context

The repository deliberately separates **curated evidence** from **automatically discovered candidates**. Search results never become factual graph edges until a person reviews them.

## What is included

- `data/sources.json` — manually curated source profiles with study design, spatial and temporal scope, methods, focal organisms/processes, key results, limitations, data accessions, citation guidance, evidence tier, and confirmed open-access status.
- `data/open_access_lookup.json` — DOI-level OpenAlex open-access ledger used to label curated sources. Unconfirmed status is stored as `unknown`.
- `data/claims.json` — atomic, paraphrased claims with source, evidence locator, scope, confidence, and graph-ready subject–predicate–object fields.
- `data/concepts.json` — controlled entities for poles, regions, habitats, taxa, processes, drivers, methods, nutrients, and water masses/currents.
- `data/locations.geojson` — named study areas and representative coordinates. Polygon-scale regions are intentionally not reduced to invented point coordinates.
- `data/public/candidates.json` — abstract-free public snapshot of machine-discovered literature awaiting curation. The local working cache is `data/candidates.json` and is intentionally ignored by Git.
- `data/candidate_reviews.json` — persistent title-and-abstract decisions for every discovered candidate.
- `data/candidate_verifications.json` — study-design, result, limitation, access-stage, and promotion packets for retained candidates.
- `data/public/candidate_archive.json` — abstract-free public archive of retired candidates, preserved for provenance and stable review-ledger joins.
- `data/i18n.zh-CN.json` — coverage-tracked Simplified-Chinese reading translations for the interface, concepts, evidence profiles, and atomic claims. English source records remain canonical for citation.
- `article/polar-earth-systems-introduction.md` — a citation-keyed article opening on polar geography, geology, geochemistry, nutrients, and circulation.
- `dist/earth-ocean-evidence-atlas.html` — the published bilingual field guide, with an illustrated habitat index, regional globe, evidence profiles and discovery inventories. To halve its download, it loads the discovery inventories (`dist/discovery-fields.js`, `dist/discovery-seeps.js`) only when that section is opened. `dist/earth-ocean-evidence-atlas-offline.html` is the same atlas as one self-contained file; download it to use the explorer offline. `dist/polar-knowledge-graph.html` is a small compatibility redirect.
- `dist/nodes.csv`, `dist/edges.csv`, `dist/graph.graphml`, and `dist/kg.jsonld` — interoperable exports for Gephi, Cytoscape, Neo4j import workflows, and linked-data tools.
- `references/polar-kg.bib` — BibTeX generated from DOI metadata and curated fallbacks.
- `config/collections.json` — bilingual collection, compartment, topic, and site taxonomy.
- `data/public/cold_seep_candidates.json` — abstract-free ten-year SCS literature inventory; automatic tags remain provisional until source review.
- `dist/cold-seep-literature.csv` — sortable literature inventory with DOI, site, compartment, topic, publication stage, and review status.
- `data/cold_seep_reviews.json` — persistent SCS screening and source-review decisions, with access level, rationale, evidence link, and next action.
- `dist/cold-seep-review-summary.md` and `dist/cold-seep-review.csv` — the source-review audit and remaining work queue.
- `dist/cold-seep-evidence-profiles.md` — all curated SCS profiles in bilingual Markdown, with study-specific citation limits.
- `references/cold-seep-curated-apa7.md` — APA 7 references for curated SCS studies; `references/cold-seep-literature-apa7.md` also includes the screened inventory, notices, and preprints.
- `article/south-china-sea-cold-seep-guide.md` — bilingual scope, classification, evidence guide, and update instructions.
- `config/global_cold_seep_reviewed.json` — explicit bilingual comparison packets; shared DOI sources retain their original IDs.
- `data/global_cold_seep_reviews.json` — persistent international screening, version and evidence decisions.
- `dist/global-cold-seep-evidence-profiles.md` and `references/global-cold-seep-curated-apa7.md` — comparison profiles and their APA 7 references.
- `dist/global-cold-seep-literature.csv` and `dist/global-cold-seep-review-summary.md` — international discovery inventory and remaining review work.
- `article/cold-seep-discussion-comparisons.md` — thematic SCS/international comparison guide with sampling and citation limits.
- `config/arctic_voyage_reviewed.json`, dated `config/arctic_voyage_reviewed_*.json` batches and `data/arctic_voyage_reviews.json` — 75 explicitly inspected bilingual voyage/seep and comparative profiles, with sampling and publication dates, evidence access, citation limits and cruise provenance kept separate.
- `data/arctic_voyage_candidates.json` — abstract-free five-year discovery queue; records overlap existing sources and never become claims automatically.
- `dist/arctic-voyage-evidence-profiles.md`, `dist/arctic-voyage-review-summary.md` and `references/arctic-voyage-apa7.md` — detailed profiles, pending review/version work and a 95-reference reading set.
- `article/sanya-arctic-voyage-literature-guide.md` — separates the documented 2025 Sanya voyage, the 2026 mission announcement and published results from other expeditions.
- `config/field_literature.json` — field definitions for the two-tier field library: Europe PMC and Crossref queries, scope patterns, rolling recent windows and classic citation rules.
- `data/field_library.json` — abstract-free field library for every field: recent works inside its rolling window plus highly cited classics and field foundations published before it, with Crossref citation counts, how many of the field's recent papers cite each work, provisional themes and joins to curated sources and review ledgers. Records are candidates, never claims.
- [Field full-text review](dist/field-full-text-review.md) and [its APA 7 references](references/field-full-text-apa7.md) — bilingual profiles and located claims from the dated editorial packets in `config/field_reviewed_*.json`, plus access/version holds and a DOI-level status tally.
- [`config/review_releases.json`](config/review_releases.json) — DOI-unique release history for the website's review log. It distinguishes newly curated profiles from the first upgrade of an existing profile to inspected full-text evidence.
- `dist/field-literature.csv`, `dist/field-literature-summary.md` and `references/field-classics-apa7.md` — the sortable field × tier inventory, ranked classics with query logs, and APA 7 classics by field.

The polar collection prioritizes recent literature and retains older baselines. The Arctic-voyage reading set assesses recency over 18 November 2021–18 November 2026; its last broad discovery run was on 16 November 2026. The SCS cumulative discovery window remains 12 October 2016–5 November 2026; the international active window is 19 December 2016–19 December 2026, with older records preserved in its archive. Discovery uses first publication date; citations use the version-of-record bibliographic year. Global comparison studies enter the SCS collection only when SCS sampling is documented.

Every field also has a two-tier [field library](#field-literature-recent-works-and-classics) with windows ending 26 November 2026: the recent tier keeps all screened works from the field's rolling window (five years for polar fields, ten for seep fields), and the classic and foundation tiers add highly cited older works the field relies on. Field-library records are discovery candidates; they extend reading coverage, not the curated evidence counts below.

## Current snapshot

Release **2.29.0, 24 December 2026** adds **98 DOI-unique full-text profiles and 196 located claims**, all from open-access journal text for DOIs already in the discovery index. All are polar: 94 cover the polar Earth system and five cover polar eukaryotes (one counts toward both). By region, 53 are Arctic, 43 are Antarctic and two span both poles. Six carry publisher corrections; each notice was read. One changes a figure recorded here, and the corrected value is used; the other five change nothing recorded here. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.29.0#explorer).

New profiles include [an ancient river landscape under East Antarctica](https://doi.org/10.1038/s41467-023-42152-2), [the 1960s speed-up of Totten Ice Shelf](https://doi.org/10.1038/s41467-023-39588-x), [lakes draining beneath Thwaites Glacier](https://doi.org/10.1038/s41467-025-57417-1), [the ocean change before Antarctic sea ice dropped](https://doi.org/10.1038/s41558-026-02601-4), [direct measurements of Southern Ocean CO2 uptake](https://doi.org/10.1126/sciadv.adn5781), [natural methane and oil leakage in the Barents Sea](https://doi.org/10.1038/s41467-023-37514-9), [West Greenland lakes that became a CO2 source](https://doi.org/10.1073/pnas.2413855122), [travel on Arctic trails as the climate warms](https://doi.org/10.1038/s43247-023-00685-w), [bowhead whale migration through the Bering Strait](https://doi.org/10.1186/s40462-023-00374-5) and [the crash and rebound of Antarctic fur seals](https://doi.org/10.3390/genes13030541).

Release **2.28.0, 24 December 2026** adds **66 DOI-unique full-text profiles and 132 located claims**, all from open-access journal text for DOIs already in the discovery index. All are polar: 50 cover the polar Earth system and 18 cover polar eukaryotes (three count toward both), and one covers Arctic prokaryotes. By region, 38 are Arctic, 25 are Antarctic, two span both poles and one is global. Three carry publisher corrections; each notice was read, and none changes a result recorded here. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.28.0#explorer).

New profiles include [30 years of grounding-line retreat around Antarctica](https://doi.org/10.1073/pnas.2524380123), [how much Antarctic snow atmospheric rivers bring](https://doi.org/10.1029/2022gl100585), [the first ice-free day in the Arctic Ocean](https://doi.org/10.1038/s41467-024-54508-3), [the 2018 collapse of ice export through Fram Strait](https://doi.org/10.1038/s41467-022-29470-7), [high-end sea-level estimates for planners](https://doi.org/10.1029/2022ef002751), [methane from boreal and Arctic wetlands](https://doi.org/10.1038/s41558-024-01933-3), [a changed ecosystem off southeast Greenland](https://doi.org/10.1111/gcb.16494), [fin whales back in the Scotia Sea](https://doi.org/10.1038/s41598-024-57378-3), [25 years of an Arctic kelp forest](https://doi.org/10.1002/ece3.11606) and [version 5.0 of the IBCAO seafloor map](https://doi.org/10.1038/s41597-024-04278-w).

Release **2.27.0, 24 December 2026** adds **44 DOI-unique full-text profiles and 93 located claims**, all from open-access journal text for DOIs already in the discovery index: 40 polar papers, three international seep and hydrothermal comparisons and one South China Sea gas-hydrate study. Of the polar papers, 33 cover the polar Earth system and 12 cover polar eukaryotes; five count toward both. One of them carries a publisher correction that changes only an author affiliation. One more paper was read and held as a version check, because its linked correction could not be opened. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.27.0#explorer).

New profiles include [the uneven retreat of Thwaites Glacier](https://doi.org/10.1126/sciadv.aau3433), [warm water entering the Totten Ice Shelf cavity](https://doi.org/10.1126/sciadv.1601610), [five million years of Antarctic Circumpolar Current strength](https://doi.org/10.1038/s41586-024-07143-3), [Atlantification reaching the Amerasian Basin](https://doi.org/10.1126/sciadv.adq7580), [river discharge to the Arctic Ocean since 1984](https://doi.org/10.1038/s41467-021-27228-1), [humpback whales recovering from whaling](https://doi.org/10.1098/rsos.190368), [salp blooms and carbon export](https://doi.org/10.1038/s41467-022-35204-6) and [the Bedmap3](https://doi.org/10.1038/s41597-025-04672-y) and [IBCAO 4.0](https://doi.org/10.1038/s41597-020-0520-9) base maps.

Release **2.26.0, 19 December 2026 (UTC)** adds **18 new papers** (17 polar and one South China Sea seep study), **36 located findings** and **four upgrades** of existing cold-seep profiles from abstract to full-text evidence. [Browse the 22 reviews](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.26.0#explorer) or [download their APA references from Recent reviews](https://skate-debug.github.io/polar-evidence-atlas/#updates). The profiles account for the [MOSAiC snow figure correction](https://doi.org/10.1038/s41597-023-02413-7) and [Barents Sea study correction](https://doi.org/10.1038/s41598-024-57482-4). The homepage now links search, the two review scopes, and sample habitats directly to papers in English and Chinese.

Release **2.25.0, 19 December 2026** adds **32 DOI-unique full-text profiles and 64 located claims**, all from open-access journal text for DOIs already in the discovery index or added as inspected inventory supplements: 24 polar papers, 2 South China Sea papers and 6 international cold-seep papers. Antarctic viruses grow from 55 to 61 profiles, Arctic viruses from 42 to 43, Antarctic prokaryotes from 100 to 103, Arctic prokaryotes from 156 to 162, polar eukaryotes from 182 to 186 and the polar Earth system from 248 to 253; some papers count toward two fields. Seven more papers were read and held: one as a version check because a publisher correction is linked and has not been read, and six as outside scope. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.25.0#explorer).

New profiles include [Banks Island thermokarst landslides](https://doi.org/10.1038/s41467-019-09314-7), [Arctic permafrost infrastructure risk by 2050](https://doi.org/10.1038/s41467-018-07557-4), [H11N2 influenza in Antarctic Adélie penguins](https://doi.org/10.1128/mbio.01098-14), [H5N1 in Antarctic skua carcasses](https://doi.org/10.1099/mgen.0.001724), [urea uptake during a Pacific Arctic Alexandrium bloom](https://doi.org/10.1016/j.hal.2026.103230), [a new Natsushima from the Haima cold seep](https://doi.org/10.6620/zs.2024.63-41), [ANME communities at Sonora Margin cold seeps](https://doi.org/10.1038/ismej.2013.18) and [ANME lipid patterns in Black Sea carbonate reefs](https://doi.org/10.1073/pnas.0401188101).

Release **2.24.0, 19 December 2026** adds **32 DOI-unique full-text profiles and 64 located claims**, all from open-access journal text for DOIs already in the discovery index or added as inspected inventory supplements: 24 polar papers, 2 South China Sea papers and 6 international cold-seep papers. Antarctic viruses grow from 48 to 55 profiles, Arctic viruses from 39 to 42, Antarctic prokaryotes from 90 to 96, Arctic prokaryotes from 135 to 140, polar eukaryotes from 156 to 157 and the polar Earth system from 175 to 181; some papers count toward two fields. One more paper was read and held as outside the cold-seep scope because it sampled a geothermal mud volcano in the hypersaline Urania Basin. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.24.0#explorer).

New profiles include [consistent Antarctic soil-microbe responses to three years of warming](https://doi.org/10.1038/ismej.2011.124), [winter Bathycoccus in Amundsen Gulf](https://doi.org/10.1038/ismej.2017.7), [legacy industrial contamination on thawing permafrost](https://doi.org/10.1038/s41467-023-37276-4), [avian cholera at Danger Islands penguin colonies](https://doi.org/10.1098/rspb.2026.1271), [H5N5 in a Svalbard walrus](https://doi.org/10.1080/22221751.2025.2456146), [Site F Gigantidas gill symbiosis](https://doi.org/10.1016/j.isci.2020.101894), [a warm high-flux seep on the central Cascadia margin](https://doi.org/10.1126/sciadv.add6688) and [ANME-2b polyphosphate granules at Hydrate Ridge](https://doi.org/10.1128/aem.00399-18). One new controlled concept, Guaymas Basin, carries a reviewed Chinese label.

Release **2.23.0, 19 December 2026** adds **32 DOI-unique full-text profiles and 64 located claims**, all from open-access journal text for DOIs already in the discovery index or added as inspected inventory supplements: 22 polar papers, 3 South China Sea papers and 7 international cold-seep papers. Antarctic viruses grow from 44 to 48 profiles, Arctic viruses from 37 to 39, Antarctic prokaryotes from 86 to 90, Arctic prokaryotes from 131 to 135, polar eukaryotes from 150 to 156 and the polar Earth system from 165 to 175; some papers count toward two fields. Five more papers were read and held: four as version checks because publisher corrections are linked and have not been read, and one as outside the cold-seep scope because it sampled deep-water lucinid clams rather than a seep. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.23.0#explorer).

New profiles include [seawater intrusions beneath grounded Thwaites ice](https://doi.org/10.1073/pnas.2404766121), [suppressed basal melt in the eastern Thwaites grounding zone](https://doi.org/10.1038/s41586-022-05586-0), [the GlaMBIE glacier-mass assessment for 2000–2023](https://doi.org/10.1038/s41586-024-08545-z), [H5N1 mortality of Antarctic skuas](https://doi.org/10.1038/s41598-025-34736-3), [pole-to-pole marine DNA viromes](https://doi.org/10.1016/j.cell.2019.03.040), [metal-driven anaerobic methane oxidation at Shenhu](https://doi.org/10.3390/ijerph16193559), [Site F Shinkaia episymbiont interactions](https://doi.org/10.1128/msystems.00320-22) and [ANME-3 communities at the Haakon Mosby Mud Volcano](https://doi.org/10.1128/aem.00016-07).

Release **2.22.0, 17 December 2026** adds **29 DOI-unique full-text profiles and 84 located claims**, all from open-access journal text for DOIs already in the discovery index: 9 international cold-seep papers and 20 polar papers. The international cold-seep ledger grows from 194 to 203 profiles; Antarctic prokaryotes grow from 82 to 86, Arctic prokaryotes from 127 to 131, polar eukaryotes from 144 to 150 and the polar Earth system from 155 to 165, and some papers count toward two fields. Two more papers were read and held: one as outside the cold-seep scope because it sampled mangrove sediment, and one as a version check because a publisher correction is linked to it and has not been read. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.22.0#explorer).

New profiles include [image-based megafauna counts at a weak Barents Sea seep](https://doi.org/10.7717/peerj.7398), [the genome of the Haima seep tubeworm](https://doi.org/10.1093/molbev/msab203), [sulfur bacteria dissolving seep carbonates](https://doi.org/10.1038/s41396-021-00903-3), [the secondary-metabolite repertoire of cold-seep genomes](https://doi.org/10.1126/sciadv.adl2281), [glacier algae darkening the Greenland Ice Sheet](https://doi.org/10.1073/pnas.1918412117), [Greenland's sea-level contribution over the next millennium](https://doi.org/10.1126/sciadv.aav9396), [a 40-year Antarctic sea-ice record](https://doi.org/10.1073/pnas.1906556116) and [faster Atlantic currents carrying a coccolithophore into the Barents Sea](https://doi.org/10.1038/s41467-020-15485-5). Seven new controlled concepts (seafloor image survey, bathymodiolin mussels, vestimentiferan tubeworms, Bransfield Strait, glacier ice algae, regional climate modeling and ice-sheet modeling) carry reviewed Chinese labels.

Release **2.21.0, 17 December 2026** adds **31 DOI-unique full-text profiles and 58 located claims**, all from open-access journal text for DOIs already in the discovery index and all polar. The polar Earth system grows from 138 to 155 profiles, polar eukaryotes from 131 to 144, Arctic prokaryotes from 120 to 127 and Antarctic prokaryotes from 81 to 82; some papers count toward two fields. One more paper was read and held as a version check, because a publisher correction is linked to it and has not been read. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.21.0#explorer).

New profiles include [the regime shift in Arctic sea-ice thickness at Fram Strait](https://doi.org/10.1038/s41586-022-05686-x), [four decades of Antarctic ice-sheet mass balance](https://doi.org/10.1073/pnas.1812883116), [global permafrost warming from boreholes](https://doi.org/10.1038/s41467-018-08240-4), [krill fragmenting ingested microplastics](https://doi.org/10.1038/s41467-018-03465-9), [an under-ice phytoplankton bloom north of Svalbard](https://doi.org/10.1038/srep40850) and [microbes exported by three Greenland outlet glaciers](https://doi.org/10.3389/fmicb.2022.1035197). One new controlled concept, Antarctic krill, carries a reviewed Chinese label.

Release **2.20.0, 16 December 2026** adds **28 DOI-unique full-text profiles and 54 located claims**, all from open-access journal text for DOIs already in the discovery index: 15 polar studies, two South China Sea studies and 11 international cold-seep comparisons. Antarctic prokaryotes grow from 74 to 81 profiles, Arctic prokaryotes from 112 to 120 and polar eukaryotes from 127 to 131. One more paper was read and held as a version check, because a publisher correction is linked to it and has not been read. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.20.0#explorer).

New profiles include [the microbial community beneath the Ross Ice Shelf](https://doi.org/10.1038/s41467-021-27769-5), [a reservoir of historical resistance genes in Antarctic soils](https://doi.org/10.1186/s40168-018-0424-5), [red snow algae and albedo on Arctic glaciers](https://doi.org/10.1038/ncomms11968), [Arctic Ocean microbes around the 2007 sea-ice minimum](https://doi.org/10.1371/journal.pone.0027492), [Guaymas Basin sediment genomes](https://doi.org/10.1038/s41467-018-07418-0) and [the symbiont genome of a South China Sea seep tubeworm](https://doi.org/10.1038/s41396-019-0520-y).

Release **2.19.0, 16 December 2026** adds **29 DOI-unique full-text profiles and 55 located claims**, all from open-access journal text and all for DOIs already in the discovery index. The polar virus fields grew most: Antarctic viruses from 27 to 44 profiles and Arctic viruses from 25 to 37. Five of the papers also count toward the prokaryote fields and three toward polar eukaryotes. Two further papers were read and held as outside the polar scope (a fur-seal fecal virome from the Brazilian coast and an avian-influenza outbreak in Newfoundland), so they receive no profile. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.19.0#explorer).

New profiles include [the first H5N1 detections in the Antarctic region at South Georgia](https://doi.org/10.1038/s41467-024-51490-8), [the fall in elephant-seal females ashore at South Georgia](https://doi.org/10.1038/s42003-025-09014-7), [the seasonal switch from lysogeny to lysis in coastal Antarctic water](https://doi.org/10.1038/ismej.2015.125), [a ten-year metagenomic record from an Antarctic lake](https://doi.org/10.1186/s40168-020-00889-8), [Greenland mosquito viromes](https://doi.org/10.1038/s41598-025-01086-z) and [Arctic Micromonas viruses](https://doi.org/10.3390/v9060134). Six new controlled concepts (seabird colonies, wild vertebrate hosts, avian influenza A viruses, penguins, pinnipeds and pathogen spillover) carry reviewed Chinese labels.

Release **2.18.0, 9 December 2026** adds **8 DOI-unique full-text profiles and 15 located claims**, all from open-access journal text: five polar virus and microbiome studies and three cold-seep studies. Six are classics that the field's own recent papers cite, so this batch deepens the thinnest fields rather than following the newest work. The virus fields grew most: Antarctic viruses from 24 to 27 profiles and Arctic viruses from 21 to 25. [Browse the batch](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.18.0#explorer).

New profiles include [bipolar freshwater DNA viromes](https://doi.org/10.1126/sciadv.1400127), [virus genomes from glacier surfaces](https://doi.org/10.3389/fmicb.2015.00656), [environmental drivers of Antarctic soil viromes](https://doi.org/10.1186/s40168-017-0301-7), [year-round moored sampling of the Fram Strait microbiome](https://doi.org/10.1038/s43705-021-00074-4), [methanotroph-bearing seep worms transplanted in situ](https://doi.org/10.1126/sciadv.aay8562) and [dated Arctic seep carbonates spanning two glacial cycles](https://doi.org/10.1126/sciadv.aaw1450).

Release **2.17.0, 9 December 2026** adds **12 DOI-unique full-text profiles and 13 located claims**: ten polar studies, one South China Sea study and one international comparison. All 12 new profiles have a 2026 citation year. A further **eight existing records** (four South China Sea and four international) moved from abstract-only evidence to inspected full-text passages with their existing IDs and citation keys preserved. [Browse all 20 reviews](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.17.0#explorer).

New profiles include the [MOSAiC Arctic water-column microbiome](https://doi.org/10.1525/elementa.2025.00132), [microbial associations in Southern Ocean brash ice](https://doi.org/10.1525/elementa.2026.00037), [old organic carbon at Haima and Site F](https://doi.org/10.1038/s41467-026-74250-2), and [paired bubble and dissolved methane observations off Chile](https://doi.org/10.1029/2026gl124079). Upgrades include [methane-associated communities in Storfjordrenna sediments](https://doi.org/10.3389/fmicb.2020.01932) and [dissolved organic matter at Arctic seep and comparison stations](https://doi.org/10.3389/feart.2020.552731). Unresolved versions and unavailable source text remain on the [hold list](dist/field-full-text-review.md#deferred-or-excluded--暂缓或排除).

The [cumulative field-review batches](dist/field-full-text-review.md) cover **708 papers and 1,229 located claims**. Across all workflows, **913 profiles** have one of the two inspected full-text-passage labels and appear under the [full-text filter](https://skate-debug.github.io/polar-evidence-atlas/?review=full-text#explorer). This label indicates that claim-supporting passages were inspected, not that every supplement was reviewed. The field library contains **16,608 unique DOI records**, including individually verified publisher additions after the 26 November discovery cutoff.

Curated papers now carry two separate labels. `curation.access_level` remains the recorded review depth and is not an open-access flag. `curation.evidence_tier` is the reader-facing tier derived from that depth: **913 full-text**, **182 abstract-only**, and **98 limited** records (28 bibliographic-only, 1 opening-only, and 69 older profiles whose `access_level` was never recorded). Abstract-only profiles keep abstract findings and are marked so those findings are not shown as located full-text claims. `open_access.status` was confirmed from OpenAlex on 25 December 2026 for all 1,193 DOIs: 1,065 open access (787 gold, 193 hybrid, 64 green, 21 diamond), 18 bronze, and 110 closed. No DOI was left unknown in this pass; a later unconfirmed lookup would be stored as `unknown`. Bronze papers are free to read: 10 bronze profiles whose full text was reviewed stay in the full-text tier. Three closed papers that already had inspected publisher full-text extracts also remain full-text. Open-access papers whose existing profiles are still abstract-scoped stay abstract-only until a full-text review is recorded. Browse [abstract-only evidence](https://skate-debug.github.io/polar-evidence-atlas/?review=abstract-only#explorer) separately from full-text evidence.

Targeted source addition: **18 November 2026**. [Cao et al. (2020)](https://doi.org/10.1186/s40168-020-00826-9) is indexed under both Arctic and Antarctic prokaryotes. The 60 samples were seawater, not sea ice. The [author-order and funding correction](https://doi.org/10.1186/s40168-020-00871-4) is linked to the same profile and is not a second study.

- **1,193 unique curated source records = 707 polar + 261 SCS + 225 international sources** by primary collection. Papers shown in multiple fields or views count once in the atlas
- **1,736 evidence claims = 507 outside the field workflow + 1,229 from full-text field review**
- 408 controlled concepts, including 44 documented expedition/program nodes; 1,616 graph nodes and 11,129 edges in this build
- The Arctic voyage reading set retains 75 dedicated reviews, 60 from full-text passages and 15 abstract-scoped, plus 20 reused references. Voyage comparators are not presented as Sanya-voyage results
- 364 SCS inventory DOI records with retrieved metadata, including eight labeled preprints and three correction notices; one preprint is linked to its published version in provenance, not counted twice
- SCS active decisions: 261 curated, 40 awaiting supporting source text, 42 screened as context, 11 excluded, three linked notices and seven awaiting version checks
- SCS access: 106 abstract-scoped, 141 inspected full-text-passage profiles and 14 legacy bibliographic-only records. Bibliographic-only records must not be used as verified scientific-result evidence
- The international view contains 232 curated records: 225 primary international sources plus seven shared SCS/global sources. The comparison workflow reports 66 abstract-scoped, 151 inspected full-text-passage profiles, one opening-only and 14 bibliographic-only records
- International inventory: 533 active DOI records and 27 archived records. Active decisions: 207 curated, 261 awaiting source review, 55 awaiting version checks and ten excluded from the international view (one withdrawn preprint and nine studies without an external cold-seep comparator)
- SCS/international active overlap: 36 discovery DOIs, so **364 + 533 − 36 = 861 unique active cold-seep inventory records**. Discovery records, curated sources and graph nodes are different objects
- Focused Arctic discovery: 101 active DOI records, comprising 82 already represented in the atlas, six awaiting source review, 12 awaiting version checks and one linked preprint; one older record is archived. These overlap the other inventories and cannot be added to their paper totals. The bounded searches returned 876 unique DOI records before scope screening; two separately inspected supplements are tracked explicitly
- 210 SCS inventory records have a microbial-priority tag; thematic tags overlap and are not additive paper counts
- Nine compartment labels, including explicit categories for unreported sampling medium, wood/organic substrates and terrestrial seep water/ice, and fifteen microbial/environmental themes, including mercury and methylmercury
- The original polar queue remains separate: 161 screened current candidates, with 12 retained for verification, 10 background/methods references, 12 deferred, and 127 excluded
- Across the polar current-and-archived review ledger, 27 retained candidates have verification packets: 14 full-text checked and promoted, 1 publisher page checked, and 12 DOI/abstract checked

Domain labels intentionally overlap: a paper about viruses beneath an ice shelf can contribute simultaneously to the Antarctic-virus, Antarctic-prokaryote, and polar-Earth-system views.

The SCS inventory combines five Europe PMC queries, thirteen Crossref searches, and an explicit supplementary DOI list for studies whose SCS sampling is documented in the paper. It is a cumulative discovery inventory, not a completed systematic review. Uncurated discovery tags remain provisional; curated classifications follow inspected source material. Month/year-only publication dates retain their original precision and are accepted only when their entire possible date interval falls inside the window.

## Field literature: recent works and classics

Each field has its own discovery library in [`data/field_library.json`](data/field_library.json). The bulk search ends on 26 November 2026; Crossref citation counts were retrieved between 26 and 30 November 2026 (UTC). Individually verified post-cutoff additions are labelled separately in the record provenance and included in the recent totals.

| Field | Recent window | Recent works | Classics | Foundations | Already curated | Citation floor | Top per query | Cited by recent field papers |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [Antarctic viruses](https://skate-debug.github.io/polar-evidence-atlas/?field=antarctic-viruses) | 26 Nov 2021 – 26 Nov 2026 | 124 | 62 | 30 | 61 | ≥30 | 40 | ≥4 |
| [Arctic viruses](https://skate-debug.github.io/polar-evidence-atlas/?field=arctic-viruses) | 26 Nov 2021 – 26 Nov 2026 | 88 | 44 | 21 | 43 | ≥30 | 40 | ≥4 |
| [Antarctic prokaryotes](https://skate-debug.github.io/polar-evidence-atlas/?field=antarctic-prokaryotes) | 26 Nov 2021 – 26 Nov 2026 | 786 | 229 | 54 | 107 | ≥75 | 40 | ≥8 |
| [Arctic prokaryotes](https://skate-debug.github.io/polar-evidence-atlas/?field=arctic-prokaryotes) | 26 Nov 2021 – 26 Nov 2026 | 612 | 184 | 51 | 168 | ≥75 | 40 | ≥8 |
| [Arctic and Antarctic eukaryotes](https://skate-debug.github.io/polar-evidence-atlas/?field=polar-eukaryotes) | 26 Nov 2021 – 26 Nov 2026 | 2,211 | 445 | 56 | 199 | ≥100 | 30 | ≥12 |
| [Polar geography, geology, geochemistry, nutrients and circulation](https://skate-debug.github.io/polar-evidence-atlas/?field=polar-earth-system) | 26 Nov 2021 – 26 Nov 2026 | 8,099 | 911 | 128 | 263 | ≥150 | 25 | ≥25 |
| [South China Sea cold seeps](https://skate-debug.github.io/polar-evidence-atlas/?field=scs-cold-seeps) | 26 Nov 2016 – 26 Nov 2026 | 778 | 79 | 134 | 270 | ≥30 | 40 | ≥12 |
| [Cold seeps across regions](https://skate-debug.github.io/polar-evidence-atlas/?field=global-cold-seeps) | 26 Nov 2016 – 26 Nov 2026 | 2,752 | 586 | 75 | 273 | ≥75 | 40 | ≥12 |

"Already curated" counts records with a curated profile anywhere in the atlas. Fourteen older curated field memberships below the applicable citation floor are listed as baselines.

The full-text queue accounts for the whole DOI inventory without implying universal review: 985 linked profiles (including 500 field full-text profiles), 13,862 journal records waiting for source review, 1,401 preprints waiting for version review, 332 other publication types, four records whose full text was not obtained, twelve out-of-scope holds and twelve unresolved versions. The hold list also records papers absent from the bounded search. Journal status and PMCID availability are not substitutes for passage inspection. New verified assignments supersede provisional field tags for the reviewed DOI only.

- **Recent works** are every record first published inside the field's window that passes its scope screen: the region and topic both in the title, or one in the title and repeated mentions of the other in the abstract. Abstracts are read during screening and never stored. Works that several recent field papers cite are added when they pass the same screen (494 field memberships).
- **Classics** were first published before the window, pass the field's scope screen and meet its Crossref citation floor. 1,695 qualified by ranking among the most cited results of a field query. Another 852 are cited by enough of the field's recent journal records, read from Crossref's open reference lists, which cover 90–99% of those records. That route finds classics the searches ranked too low, such as the Vostok ice-core record (1999) and Martin's iron hypothesis (1990). The remaining 4 are older curated sources.
- **Foundations** are older works that enough recent field papers cite, but whose titles name only the field's topic, not its region: for example Suttle's "Viruses in the sea" (2005) for Antarctic viruses, Boetius et al.'s anaerobic-methane-oxidizing consortium (2000) for South China Sea seeps, or the 30,000-year-old *Pithovirus* (2014) for Arctic viruses. They are ranked by how many recent field papers cite them. Software, database and method papers are skipped.
- **Excluded or merged:** meeting abstracts, magazine news, proceedings series and supplementary-material records are excluded (2,873 field matches). Preprints merge into their version of record when Crossref links one, and duplicate titles are merged (2,142 merges); 1,401 preprints without a listed journal version remain, labelled as preprints. Three citation counts inflated by mis-matched references are documented in [`config/field_literature.json`](config/field_literature.json) and do not count towards any floor.
- **Limits:** 156 bounded queries cannot find everything, and lexical screens admit some off-topic records. Crossref counts run lower than Scopus or Google Scholar, and are used only for ranking within a field.

Browse the libraries through **Discovery** in the site navigation, the [summary with ranked classics, foundations and query logs](dist/field-literature-summary.md), the [full CSV](dist/field-literature.csv) or the [APA 7 list of classics and foundations](references/field-classics-apa7.md). The field links above open the corresponding library directly, with its classics in rank order. Field-library records are candidates for source review. They never become claims or graph edges automatically.

## Preview or rebuild the website

```bash
make build
open dist/earth-ocean-evidence-atlas.html          # loads the discovery files beside it
open dist/earth-ocean-evidence-atlas-offline.html  # everything in one file
```

Or serve the exports locally:

```bash
make serve
# http://localhost:8000/#intro
```

Only Python's standard library is required for the build. `make build` packages existing evidence and discovery snapshots; it does not retrieve, review, or add papers. Run `make all public-check translation-check` for the complete offline build and checks.

To go straight to the papers, enter a term or DOI on the homepage, or select **Curated papers**, **Full-text reviewed**, or **Abstract-only evidence**. The workbench also has an evidence-tier filter so full-text, abstract-only, and limited records can be told apart. To browse by environment, start with a habitat or a region. The illustrated cross-section links **sea ice**, **water column**, and **seafloor** to a full-text-reviewed paper each. These examples come from different expeditions and sites; the drawing is not a single sampling transect. The globe orients readers by region, not cruise track or station coordinate. The accompanying regional index gives exact curated and full-text counts and the proportion reviewed in full text. Regions may overlap.

Use **Updates / 核查更新** to compare review releases, browse new profiles or upgraded papers, and download APA 7 citations for the selected group as Markdown. A shared link opens the same version and group in the workbench (for example, [2.17.0 upgrades](https://skate-debug.github.io/polar-evidence-atlas/?batch=2.17.0&change=upgraded#explorer)); ordinary paper filters still apply. The review release is independent of the papers' publication dates.

At the bilingual workbench, choose **Papers / 论文** to inspect methods, evidence locators and citation limits, **Connections / 关联图** to explore the graph, **Compare / 对比** to put up to three papers side by side, **Timeline / 时间线** to read a horizontal publication-year axis and open that year's papers and claims, or **Related claims / 相关论断** to read overlapping findings that share a recorded concept. A claim can open the inspected full text when a passage locator and an accessible full-text link are both recorded; abstract-only records and claims without that pair say so instead of inventing a sentence link. **Export BibTeX** and **Export reference list** download the current filtered papers, using the same BibTeX and APA records already generated for the atlas. Matching papers fill the main column with their first located finding; opening one moves the list into the side rail next to its profile, and Ctrl- or ⌘-click opens a profile in a new tab. **Coverage / 覆盖情况** charts the curated corpus by research area and kind of evidence, and by publication year: selecting a cell or a year filters the corpus, and selecting it again clears that filter, so empty cells show where the atlas has nothing yet. **Copy link to this view / 复制当前视图链接** shares the current filters, view and language as one URL. Search ignores case, accents and hyphens ("sea-ice" finds "sea ice"), treats the abbreviations and spellings in [`config/search_synonyms.json`](config/search_synonyms.json) as equivalent (AOM finds "anaerobic oxidation of methane"), suggests a correction only when a word matches nothing, and ranks results by **Best match**, highlighting where each paper matched. Profiles and comparisons have print views for paper or PDF. Comparison selections stay in this browser unless you copy a share link. English APA references remain available in either language. The separate **Discovery / 检索** section switches between the all-fields and cold-seep inventories; a discovery DOI is not evidence of full-text review.

### Where to make changes

- `web/`: HTML template, reading desk, geographic scene, original habitat plate (`habitat-plate.svg`) and its screen/print styling (`field-guide.css`). `scripts/build.py` inlines these with the public data into one portable page. Habitat destinations are stable source IDs in `web/app.js`; the site only offers an example when its full-text review is recorded.
- `data/`, `config/` and `schema/`: canonical study records, classification and validation rules. The generated interface strings in `data/i18n.zh-CN.json` come from `scripts/update_zh_translations.py`.
- `article/`, `references/` and `dist/`: reading guides, citation exports and generated site/graph artifacts. Edit source files, not the generated HTML.

The atlas credits the original catalog interaction patterns to [ThreeUI Community](https://github.com/MengTo/threeui) and the globe basemap to [Natural Earth](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/). No framework, web fonts, or remote map service is needed.

## Update workflow

```bash
# Discover recent candidates. This does not alter curated claims.
make update

# Discover SCS seep papers in a rolling ten-year window.
make update-cold-seeps

# Discover international cold-seep comparisons in a rolling ten-year window.
make update-global-cold-seeps

# After inspecting source material and editing explicit international packets:
python3 scripts/curate_global_cold_seep_reviews.py
make global-cold-seep-report

# Discover Arctic marine expedition/seep candidates (no claim promotion).
python3 scripts/update_arctic_voyage_candidates.py --until 2026-11-16 --refresh

# Regenerate the existing Arctic evidence reading set without network access.
make arctic-voyage-report

# Collect recent works and highly cited classics for every field (network; one to two hours
# from an empty cache because Crossref's public pool allows one request per second, and
# reference lists are read for every recent journal record). No claims are created.
make update-field-library

# Regenerate the field-library CSV, summary and APA 7 classics without network access.
make field-library-report

# Independently refresh DOI metadata and regenerate the APA 7 inventory.
python3 scripts/export_cold_seep_references.py --verify

# Export the SCS review queue and bilingual evidence profiles.
make cold-seep-review-report

# Preview the discovery and archive changes without writing candidate files.
make update-dry-run

# Export the persistent screening decisions as CSV and Markdown.
make review-report

# Verify DOI metadata for candidates recommended by the screen.
make candidate-metadata

# Refresh DOI metadata, validate, and rebuild all exports.
make refresh

# Translate only new or changed records, then check translation coverage.
make translations
make translation-check
```

The discovery date can be overridden:

```bash
python3 scripts/update_candidates.py --since 2025-01-01
python3 scripts/update_cold_seep_candidates.py --since 2016-10-12 --until 2026-10-12
```

Review decisions are stored separately in `data/candidate_reviews.json`, so rerunning discovery does not overwrite them. Detailed verification packets are stored in `data/candidate_verifications.json`; they explicitly distinguish full-text checks from publisher-page or abstract-only checks. `data/candidate_archive.json` preserves records that disappear from a later bounded search or are promoted into the curated collection. Candidate identifiers are reused across refreshes by DOI or normalized title, and the discovery script records first-seen, last-seen, and discovery-run provenance. `dist/candidate-review.csv` is the sortable review sheet and `dist/candidate-review-summary.md` is the human-readable audit. Newly discovered records appear as unreviewed until a corresponding ledger entry is added.

For SCS reviews, edit explicit bilingual evidence packets in `config/cold_seep_reviewed.json` and non-curated decisions in `config/cold_seep_review_decisions.json` after inspecting the relevant source. `python3 scripts/inspect_cold_seep_sources.py --pending --skip-cached` retrieves available material into the ignored local research cache; retrieval itself is not a review. `python3 scripts/curate_cold_seep_reviews.py` materializes new packets and persistent decisions. Use `--refresh` only when intentionally updating the existing packet-derived profiles. Then run `python3 scripts/update_cold_seep_candidates.py --reclassify`, `make translations`, and `make all`. Cumulative discovery retains previously found records within the window, even if a later bounded search ranks them below its retrieval limit. Correction notices and unresolved preprints retain separate audit statuses.

International comparisons use `config/global_cold_seep_reviewed.json` and `scripts/curate_global_cold_seep_reviews.py`. Each packet records the exact sampled scope, design, supported finding, citation limit and discussion use in English and Chinese. `existing_source_id` reuses a previously verified source without duplicating its DOI or graph claim. The builder exposes shared collection membership and collection-specific tags. Abstract-based source profiles remain abstract-based after metadata refresh. Preprint and withdrawal states are derived from explicit bibliographic status and remain separate from evidence review. Successful same-day query responses are cached locally so interrupted discovery can resume; the complete successful query set is required before replacing the inventory.

International records that age out of the moving window are retained in `data/public/global_cold_seep_archive.json`. Their reviewed profiles and decisions remain available for historical or mechanistic citation, while the active discovery inventory continues to satisfy the ten-year window. Expanding the window can restore archived records without changing IDs.

Use `--review-date YYYY-MM-DD` when materializing newly inspected international packets. Existing source verification dates persist; explicitly change a packet's `reviewed_at` only after another evidence check.

For the Arctic workflow, see the [voyage guide](article/sanya-arctic-voyage-literature-guide.md). `--prepare-global` copies only explicit inspected seep packets into the existing international workflow; it does not review search hits. Use the international materializer's repeated `--doi DOI` option for incremental promotion. `scripts/curate_arctic_voyage_reviews.py --materialize` creates the remaining polar records and links documented expedition nodes. `--refresh-owned` deliberately regenerates only this module's non-seep source/claim IDs; it must never be used as an automatic metadata refresh. Existing review dates persist unless an inspected packet explicitly supplies a new `reviewed_at`.

Store new Arctic reviews in `config/arctic_voyage_reviewed_YYYY-MM-DD.json`; the loader joins dated batches and rejects duplicate DOIs. Explicit first-publication-date corrections require a `date_evidence_url`. This protects the distinction between a recent publication and older expedition samples, and preserves the history of earlier releases.

Before committing an updated release, regenerate and check the rights-conscious public snapshots:

```bash
make public-snapshot
make public-check
git add .
git commit -m "Update evidence atlas"
git push
```

The public files retain bibliographic and discovery provenance but omit publisher-supplied abstracts and full text. A public clone automatically falls back to `data/public/` when the private working caches are absent.

When adding a paper:

1. Use the candidate metadata to create a new record in `data/sources.json`, then complete every curation field from the paper itself.
2. Add only claims that can be defended from the paper. Use `reported` for direct measurements, `inferred` for genome/network/proxy-derived interpretation, `modeled` for numerical or statistical model results, and `synthesized` for review-level conclusions.
3. Add missing controlled concepts to `data/concepts.json`; do not create near-duplicate labels.
4. Record a section, figure, table, or abstract locator and state the study's spatial/temporal scope.
5. Add a concise `cite_for` and `do_not_overcite` note.
6. Run `make translations` to add Chinese reading translations for new or changed records. Review scientific terminology and any translated title before publication.
7. Run `make refresh`.

The translation ledger fingerprints every source, claim, and concept. When an English record changes, validation marks its Chinese counterpart stale until `make translations` is run. Published titles, DOI links, generated BibTeX, and citation text always retain the original bibliographic language; Chinese is a terminology-normalized reading layer and can be updated independently.

## Evidence model

Review depth and open-access status are independent. Open-access papers can enter the full-text tier after passage-level claim extraction. Subscription or otherwise non-open-access papers, including classics, can be included from the abstract and the findings stated there, tagged abstract-only. The website shows the tier in English and Simplified Chinese and lets readers filter full-text evidence from abstract-only evidence.

The graph distinguishes four layers:

1. **Source metadata** — title, DOI, authors, publication date, journal, study type, open-data links.
2. **Study profile** — sampling design, environment, methods, variables, taxa, processes, and limitations.
3. **Atomic claim** — one defensible statement with provenance, scope, evidence basis, and confidence.
4. **Semantic edge** — a subject–predicate–object relationship backed by one or more atomic claims.

This prevents a common knowledge-graph failure: attaching a DOI to a broad edge that the cited paper did not actually test.

Confidence is about support within the cited study, not universal truth:

- `high` — direct measurement or replicated synthesis closely matching the claim.
- `moderate` — robust genomic, network, proxy, or model inference with explicit assumptions.
- `low` — exploratory or hypothesis-generating result retained for discovery, not strong citation.

## Scope and caveats

This is a high-detail seed graph, not a completed systematic review. Polar literature is too large and changes too quickly for a static claim of completeness. Candidate discovery is intentionally broad; curated evidence remains conservative. Coordinates are representative study locations when available, not substitutes for cruise tracks, polygons, or complete sampling metadata. Taxonomy follows the terminology used by each source unless a current normalized label is explicitly recorded.

For seeps, water depth, height above seabed, sediment depth, porewater, and host tissue are distinct sampling dimensions. RNA, gene annotations, metabolic models, isotope-incubation rates, and direct in situ measurements retain separate evidence limits. See the [cold-seep guide](article/south-china-sea-cold-seep-guide.md).

## Licensing and citation

Original software is available under the [MIT License](LICENSE). Original editorial content and curated data are available under [CC BY 4.0](LICENSE-CONTENT.md), excluding third-party bibliographic material. See [third-party notices](THIRD_PARTY_NOTICES.md) and [`CITATION.cff`](CITATION.cff). Always cite the primary paper behind a scientific claim as well as the atlas when appropriate.

## Repository map

```text
article/      Citation-keyed narrative synthesis
config/       Search queries and update settings
data/         Curated records plus abstract-free public discovery snapshots
dist/         Generated interactive and machine-readable exports
references/   Generated BibTeX
schema/       Ontology and JSON Schemas
scripts/      Discovery, metadata enrichment, validation, and build tools
web/          Explorer template
```
