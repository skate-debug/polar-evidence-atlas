# Earth & Ocean Evidence Atlas

[Open the bilingual atlas / 打开双语图谱](https://skate-debug.github.io/polar-evidence-atlas/) · [South China Sea cold seeps / 南海冷泉](https://skate-debug.github.io/polar-evidence-atlas/?collection=scs-cold-seeps)

[Cold seeps across regions / 全球冷泉比较](https://skate-debug.github.io/polar-evidence-atlas/?collection=global-cold-seeps) · [Discussion comparison guide / 讨论比较指南](article/cold-seep-discussion-comparisons.md)

[Sanya–Arctic voyage reading guide / 三亚至北极航次阅读指南](article/sanya-arctic-voyage-literature-guide.md) · [90-reference APA 7 reading set / 90 篇专题参考文献](references/arctic-voyage-apa7.md)

Formerly **Polar Evidence Atlas**. The broader name covers the new South China Sea cold-seep collection alongside the original polar research. The existing repository URL and legacy explorer file remain available.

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

- `data/sources.json` — manually curated source profiles with study design, spatial and temporal scope, methods, focal organisms/processes, key results, limitations, data accessions, and citation guidance.
- `data/claims.json` — atomic, paraphrased claims with source, evidence locator, scope, confidence, and graph-ready subject–predicate–object fields.
- `data/concepts.json` — controlled entities for poles, regions, habitats, taxa, processes, drivers, methods, nutrients, and water masses/currents.
- `data/locations.geojson` — named study areas and representative coordinates. Polygon-scale regions are intentionally not reduced to invented point coordinates.
- `data/public/candidates.json` — abstract-free public snapshot of machine-discovered literature awaiting curation. The local working cache is `data/candidates.json` and is intentionally ignored by Git.
- `data/candidate_reviews.json` — persistent title-and-abstract decisions for every discovered candidate.
- `data/candidate_verifications.json` — study-design, result, limitation, access-stage, and promotion packets for retained candidates.
- `data/public/candidate_archive.json` — abstract-free public archive of retired candidates, preserved for provenance and stable review-ledger joins.
- `data/i18n.zh-CN.json` — coverage-tracked Simplified-Chinese reading translations for the interface, concepts, evidence profiles, and atomic claims. English source records remain canonical for citation.
- `article/polar-earth-systems-introduction.md` — a citation-keyed article opening on polar geography, geology, geochemistry, nutrients, and circulation.
- `dist/polar-knowledge-graph.html` — a self-contained bilingual English/Chinese literature and graph explorer with a ThreeUI-inspired catalog shell, responsive evidence inspector, command search, active-filter chips, and light/dark/system themes.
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
- `config/arctic_voyage_reviewed.json`, dated `config/arctic_voyage_reviewed_*.json` batches and `data/arctic_voyage_reviews.json` — 74 explicitly inspected bilingual voyage/seep packets, with sampling and publication dates, evidence access, citation limits and cruise provenance kept separate.
- `data/arctic_voyage_candidates.json` — abstract-free five-year discovery queue; records overlap existing sources and never become claims automatically.
- `dist/arctic-voyage-evidence-profiles.md`, `dist/arctic-voyage-review-summary.md` and `references/arctic-voyage-apa7.md` — detailed profiles, pending review/version work and a 90-reference reading set.
- `article/sanya-arctic-voyage-literature-guide.md` — separates the documented 2025 Sanya voyage, the 2026 mission announcement and published results from other expeditions.

The polar collection prioritizes recent literature and retains older mechanistic baselines. The Arctic-voyage reading set prioritizes the five years from 16 November 2021 through 16 November 2026. The SCS cumulative discovery window remains 12 October 2016–5 November 2026; the international active window is now 16 November 2016–16 November 2026, with older baselines preserved in its archive. Discovery uses first publication date; citations use the version-of-record bibliographic year. Global comparison studies enter the SCS collection only when SCS sampling is documented.

## Current snapshot

Arctic-voyage source-review update: **16 November 2026**. This release adds 26 sources to the previous 454-source release. The original Arctic expansion started at 406 sources; release-specific and cumulative counts are reported separately. Older review dates are preserved.

- **480 unique curated source records = 136 polar + 198 SCS + 146 international sources**. This release adds 26; the Arctic module has added 74 cumulatively since the 406-source baseline. Its 16 reused references are not counted again
- **499 evidence claims = 473 pre-existing + 26 new**; all 454 pre-existing source records and 473 claims were preserved unchanged
- 376 controlled concepts, including 43 documented expedition/program nodes; 869 graph nodes and 4,634 edges in this build
- This release: 22 inspected full-text-passage profiles and four abstract-scoped profiles, all first published inside the recent five-year window. Cumulative Arctic access: 59 full-text-passage and 15 abstract-scoped profiles. Of the 74 cumulative additions, 72 remain within the moving window; the Scott Inlet and November 2021 Barents papers are retained as older baselines
- 329 SCS inventory DOI records with retrieved metadata, including 9 labeled preprints and 3 correction notices; DOI records are not independent studies
- SCS decisions: 198 curated, 41 awaiting supporting source text, 68 screened as context, 12 excluded, 3 linked notices and 7 awaiting version checks
- SCS access: 143 abstract-scoped, 41 inspected full-text-passage profiles and 14 legacy bibliographic-only records. Bibliographic-only records must not be used as verified scientific-result evidence
- The international view contains 151 curated records: 146 primary international sources plus five shared SCS/global sources, counted once in the atlas. Access: 103 abstract-scoped, 34 inspected full-text-passage profiles and 14 legacy bibliographic-only records
- International inventory: 514 active DOI records and 21 archived baselines. Active decisions: 131 curated, 327 awaiting source review, 55 awaiting version checks and one withdrawn preprint excluded from evidence
- SCS/international active overlap: 18 DOIs, so **329 + 514 − 18 = 825 unique active cold-seep inventory records**. Discovery records, curated sources and graph nodes are different objects
- Focused Arctic discovery: 101 active DOI records, comprising 78 already represented in the atlas, 10 awaiting source review, 12 awaiting version checks and one linked preprint; one older record is archived. These overlap the other inventories and cannot be added to their paper totals. The bounded searches returned 876 unique DOI records before scope screening; two separately inspected supplements are tracked explicitly
- 176 SCS inventory records have a provisional microbial-priority tag; thematic tags overlap and are not additive paper counts
- Nine compartment labels, including explicit categories for unreported sampling medium, wood/organic substrates and terrestrial seep water/ice, and fifteen microbial/environmental themes, including mercury and methylmercury
- The original polar queue remains separate: 161 screened current candidates, with 12 retained for verification, 10 background/methods references, 12 deferred, and 127 excluded
- Across the polar current-and-archived review ledger, 27 retained candidates have verification packets: 14 full-text checked and promoted, 1 publisher page checked, and 12 DOI/abstract checked

Domain labels intentionally overlap: a paper about viruses beneath an ice shelf can contribute simultaneously to the Antarctic-virus, Antarctic-prokaryote, and polar-Earth-system views.

The SCS inventory combines five Europe PMC queries, thirteen Crossref searches, and an explicit supplementary DOI list for studies whose SCS sampling is documented in the paper. It is a cumulative discovery inventory, not a completed systematic review. Uncurated discovery tags remain provisional; curated classifications follow inspected source material. Month/year-only publication dates retain their original precision and are accepted only when their entire possible date interval falls inside the window.

## Quick start

```bash
make all
open index.html
```

Or serve the exports locally:

```bash
make serve
# http://localhost:8000/dist/polar-knowledge-graph.html
```

Only Python's standard library is required.

The explorer borrows interface ideas from the MIT-licensed [ThreeUI Community](https://github.com/MengTo/threeui)—especially its compact catalog rail, contextual command search, active controls, restrained surfaces, and theme selector—while retaining this repository's dependency-free HTML, CSS, and JavaScript implementation. No ThreeUI runtime code or bundled media assets are included.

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
