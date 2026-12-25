# Contributing / 参与贡献

Contributions are welcome, especially newly published polar literature,
South China Sea cold-seep research from the rolling ten-year window,
corrections to evidence profiles, improved Chinese scientific terminology, and
links to open data. Please open an issue before making a large structural
change.

欢迎提交最新极地研究文献、证据档案勘误、中文科学术语修订以及开放数据链接。若计划进行较大的结构调整，请先创建 Issue 讨论。

南海冷泉专题优先收录最近十年的微生物研究。请明确水深、距海底高度、沉积物深度与宿主组织，并分别记录采样介质、主题和站位。目录中的自动标签仅用于发现文献，不能替代原文核查。

The international comparison collection uses the same ten-year window and
prioritizes source-specific comparisons relevant to SCS microbial ecology.
Record the discussion purpose and distinguish direct habitat comparisons from
mechanistic or contextual systems. Reuse an existing source ID when the DOI is
already curated; a second collection must not create a duplicate paper or claim.

国际比较专题同样优先最近十年的微生物研究，应记录具体讨论用途，并区分直接生境
比较、机制先例及背景体系。已建档 DOI 须复用已有来源 ID，避免第二专题重复计数。

## Evidence requirements / 证据要求

1. Provide a DOI or another persistent identifier.
2. Describe the sampled location, period, material, and analytical methods.
3. Separate directly reported observations from genomic, statistical, or model
   inference.
4. Record a retrievable evidence locator such as a section, figure, table, or
   page.
5. State important limitations and claims for which the source should not be
   over-cited.
6. Paraphrase findings. Do not commit copyrighted article text or abstracts
   unless their license clearly permits redistribution.
7. Keep review depth and open-access status separate. `curation.access_level`
   records what was inspected. `open_access.status` records gold, hybrid, green,
   diamond, bronze, closed, or unknown. Do not treat `access_level` as an
   open-access flag. If open-access status cannot be confirmed, mark it
   `unknown`.
8. Open-access papers belong in the full-text tier when the full text is
   reviewed, with word-level claim extraction and locators. Subscription or
   otherwise non-open-access papers may be included from the abstract and the
   findings stated there; tag those records `abstract_only`. Bronze papers are
   free to read: if the full text was reviewed, keep the full-text tier. An
   abstract-only record must not present abstract findings as located full-text
   claims. DOI citation remains available.

提交时请提供 DOI 或其他永久标识符，并注明采样地点、时间、样品类型、分析方法、证据位置及主要局限。请区分实测结果与基因组、统计或模型推断，并以准确转述为主；除非许可证明确允许，不应提交受版权保护的论文原文或摘要。核查深度与开放获取状态须分开记录：`access_level` 表示实际核查范围，不是开放获取标记。开放获取状态无法确认时记为 unknown。开放获取论文在核查全文后进入全文证据层；订阅或非开放获取论文可仅依据摘要及其所述主要发现收录，并标注为仅摘要。Bronze 论文可免费阅读，若已核查全文则保留全文层。仅摘要记录不得把摘要发现写成已定位的全文论断，但仍可按 DOI 引用。

## Validation / 本地核验

```bash
make translations
make all
make public-snapshot
make public-check
```

English source records remain canonical for citation. Chinese translations are
a terminology-normalized reading layer and should be reviewed by someone
familiar with the scientific domain.

For website-only changes, edit `web/template.html`, `web/atlas.css`, `web/app.js`,
or `web/geography.js`. Put new interface strings in both UI dictionaries in
`scripts/update_zh_translations.py`; run `make translations build translation-check`.
Do not edit the generated explorer or duplicate it for another entry URL.
`make build` writes the published page, the two discovery files it loads on
demand (`dist/discovery-fields.js`, `dist/discovery-seeps.js`) and the
single-file offline copy, all from the same template.
`make serve` previews it on port 8000. The optional browser regression check
`python3 scripts/verify_explorer.py --url http://127.0.0.1:8000/` needs Playwright
and a Chrome executable (pass `--chrome` if the default macOS path is not applicable).
`python3 scripts/test_reading_desk.py http://127.0.0.1:8000/dist/earth-ocean-evidence-atlas.html`
covers the workbench, results docking, on-demand discovery loading and the
offline copy (pass `--executable` for a local Chrome).
The `#intro`, `#updates`, `#explorer`, `#fieldLibraryPanel` and source/query links are stable
public entry points. Keep the globe's reference regions separate from the
verified sampling coordinates in `data/locations.geojson`.

SCS records use `collection=scs-cold-seeps`, an empty `poles` array, and explicit
region concept IDs. Choose `compartments`, `topics`, and `sites` from
`config/collections.json`. Keep first-online discovery dates separate from
version-of-record citation years, and identify preprints or corrected versions.

For the SCS queue, use `config/cold_seep_reviewed.json` for explicitly inspected
bilingual evidence packets and `config/cold_seep_review_decisions.json` for
unpromoted decisions. Run `scripts/curate_cold_seep_reviews.py` to materialize
them, then `scripts/update_cold_seep_candidates.py --reclassify`. Use the former
script's `--refresh --doi <DOI>` to intentionally revise specific existing
packet-derived profiles. Update the packet's `reviewed_at` when passages are
rechecked. Retrieval scripts require a local source cache; public builds use the
abstract-free snapshots and do not perform editorial review.

Record abstract-only access honestly. For full-text excerpts, name the sections
actually read; do not imply the entire paper or supplements were checked.
Retain notice links and unresolved preprint versions in the review ledger.
The generated review CSV and Markdown queue include the next action for each
unpromoted record.

For international packets, edit `config/global_cold_seep_reviewed.json` and run
`scripts/curate_global_cold_seep_reviews.py`, then the standard checks above.
Set `existing_source_id` for shared sources. Use `--refresh` to deliberately
update generated international profiles while retaining unrelated evidence.
Export the profiles and APA references with `make global-cold-seep-report`.
Supply `--review-date YYYY-MM-DD` for newly inspected packets; existing dates
are preserved unless the packet explicitly updates `reviewed_at` after a new
evidence check.

If inspected Methods move an international profile to the SCS collection,
retain its source ID, claim ID and citation key in the SCS packet's
`previous_identity`. Join verified DOI metadata to the SCS inventory first,
refresh only the affected SCS DOIs, then refresh the international ledger with
the matching `transferred_to_scs` records. The international inventory retains
the discovery history but excludes these reports from external comparisons.
If Methods confirm a real comparison to a non-SCS seep, update the
international review first. Then set `retain_international_comparison` on the
SCS reclassification and `existing_source_id` on the international packet,
so the two ledgers point to the same unchanged source and claim IDs.

南海冷泉证据包须同时填写准确的中英文提取内容，注明实际核查材料与证据位置。
仅阅读摘要时应明确标注；核查相关全文段落不代表已检查全部图表或补充材料。
未建档记录须保留处理原因和下一步工作，勘误及待核查的预印本版本也应可追溯。

## Field library: recent works and classics / 领域文献库：近期与经典

Every field keeps two discovery tiers in `data/field_library.json`: recent works
first published inside the field's rolling window, and highly cited classics
published before it. Edit `config/field_literature.json` to change a field's
queries, scope patterns, `recent_years`, `classic_min_citations` or
`classic_top_per_query`, then run `make update-field-library` (network) or
`make field-library-report` (offline exports only). Provider responses are
cached under `.research-cache/field-library/<as_of>/`; change `as_of` to start
a fresh dated run.

Classics qualify by query rank or by local citations: `classic_min_local_citations`
is the number of the field's recent journal records whose Crossref reference
lists must cite an older work. Cited works that pass the field screen become
classics; those naming only the field topic, not its region, become the
`foundation` tier, which skips software, database and method titles
(`methods_title`). `foundation_topic` can widen the topic for that tier.
`recent_min_local_citations` adds in-window works the searches missed when they
pass the field screen. Lowering either threshold below its value in the last
networked run needs another networked run, because the extra candidates must be
looked up.

Meeting abstracts, magazine news, proceedings series and supplementary-material
records are excluded by `exclude_doi` and `notice_title`. When a citation count is
inflated by mis-matched references, for example an article numbered 1 that
collects ambiguous "volume, 1" citations, add it to `citation_anomalies` with the
evidence you checked (such as a sample of unrelated citing papers). The paper
stays citable, but the inflated count no longer makes it a classic.

A landmark that the bounded search misses, typically because its title lacks
the field's geography or topic terms, may be added to that field's
`supplement_dois` after checking that the DOI resolves to the intended work.
Supplements are labelled `explicit supplement`, keep the citation floor, and
never bypass curation. Field-library membership is discovery only: promote a
paper through the collection's own review packets before citing its findings.

每个领域在 `data/field_library.json` 中分两层：滚动窗口内首次发表的近期文献，
以及窗口之前发表的高被引经典文献。如需调整检索式、范围模式、窗口年限或经典
引用规则，请修改 `config/field_literature.json`，再运行
`make update-field-library`（联网）或 `make field-library-report`（仅离线导出）。
经典文献可经检索排名或领域内引用入选：`classic_min_local_citations` 为须在
Crossref 参考文献中引用该文献的近期领域期刊记录篇数；通过领域范围筛选者列为经典，
标题只含领域主题词、不含地理词者列为基础文献（foundation），软件、数据库与方法类
标题不计入。会议摘要、科普新闻、会议论文集与
补充材料记录不予收录；若引用次数因参考文献误匹配而虚高，请连同核查依据记入
`citation_anomalies`，该文献不再因虚高引用被列为经典。
因标题缺少领域地理或主题词而被漏检的里程碑文献，可在核实 DOI 后加入该领域的
`supplement_dois`；补充文献会被标注，仍须满足引用下限，且不能替代原文核查与建档。

### Full-text field batches / 领域全文批次

Resume from the existing DOI inventory rather than rerunning discovery:

```bash
python3 scripts/curate_field_reviews.py --queue antarctic-viruses --limit 15
# Retrieve source material separately; inspect Methods, Results, and relevant tables or figures.
# Add the verified paper or a documented hold to config/field_reviewed_YYYY-MM-DD.json.
python3 scripts/curate_field_reviews.py --materialize
make all public-snapshot public-check translation-check
```

Use the [first packet batch](config/field_reviewed_2026-12-01.json) as a schema
example. Assign fields by sampled system and analysis, separating direct
measures from inferred or modeled findings. Record one DOI and one source ID
even when it belongs in several fields. A non-SCS comparison and a local SCS
sample are distinct; add verified regional supplements to the relevant
inventory before materializing a new regional record. A regional supplement
missed by the broad field search must name its precise first-publication date
and primary date evidence; the same date must appear in the regional inventory.
For a fully inspected polar paper missed by the search, set
`publisher_supplement: true` and provide its day-precise first-publication date
and publisher link. The independent DOI record must confirm that date; use
`scripts/inspect_cold_seep_sources.py --metadata <DOI>` to cache the citation
before materializing. Compare the publisher's date with a day-precise publication
field in the DOI deposit. Prefer the online date when precise; a journal may
provide the same release date under its issue/print date instead. Never use a
registration or update timestamp. The review, not the DOI deposit, supports the findings.
An individually verified polar journal paper first published after the bulk
search may also set `after_discovery_cutoff: true` if the confirmed publication
date is no later than the review date. It is marked as an editorial supplement;
it does not advance the underlying discovery cutoff.
The packet stores only
bilingual paraphrases, claim locators, and limits, never full text. Held and
preprint records stay out of evidence counts. For the reviewed DOI, the atlas
uses the approved fields and keeps rejected discovery tags in audit
provenance. Legacy profiles are not silently upgraded to full text.

从现有 DOI 队列续查，逐篇核对方法、结果、证据位置及引用边界。跨领域文献只计一个来源；
不能把标题、摘要、可获取全文或期刊状态当作全文核查。无法取得正文或版本待核查时记录
暂缓原因，不生成图谱论断。

### Review releases / 核查更新

After materializing a batch, compare `data/sources.json` with the last shipped
version. Prepend a dated version to `config/review_releases.json`: put new
full-text profiles in `new` and existing profiles reaching full-text status for
the first time in `upgraded`. Use lowercase DOIs and preserve profile IDs and
citation keys on upgrades. Do not rebuild earlier batches from `last_verified`:
multiple releases can share a date, and later corrections do not count as new
full-text reviews. The site resolves each DOI to its existing profile and the
release validator rejects duplicates and records without full-text evidence.

完成新批次后，在版本记录中分别列出新建的全文档案、首次升级到全文核查的旧档案。
使用小写 DOI；升级时保留档案 ID 和引用键。同日可发布多个版本，后续勘误不重复计数。

### Search synonyms / 检索同义词

`config/search_synonyms.json` lists groups of interchangeable search terms:
abbreviations, British and American spellings, and Chinese equivalents. A group
may link a concept ID, so a query also finds papers tagged with that concept.
Add only true equivalents. Related but distinct terms stay apart (ANME and AOM,
nitrate and nitrite), and ambiguous abbreviations are left out (FISH could mean
fish or fluorescence in situ hybridization). `make validate` rejects unknown
concepts and a spelling listed in two groups.

`config/search_synonyms.json` 收录可互换的检索词：缩写、英美拼写及中文对应词。
可关联概念 ID，使检索同时返回标注该概念的论文。只收录真正等价的词；相关但不同的
术语（如 ANME 与 AOM、硝酸盐与亚硝酸盐）须分开，有歧义的缩写（如 FISH）不收录。
`make validate` 会拒绝不存在的概念及在两个组中重复出现的词。

## Arctic voyage provenance / 北极航次来源

The Arctic-voyage workflow prioritizes the last five years and retains selected
older baselines separately. After inspecting original source material, add new
packets to `config/arctic_voyage_reviewed_YYYY-MM-DD.json`; the original
`config/arctic_voyage_reviewed.json` retains the first release. The loader rejects
duplicate DOIs across batches. Discovery in `data/arctic_voyage_candidates.json`
does not establish inclusion or generate claims. `make arctic-voyage-report`
regenerates the dated reading set without a network connection.

Set `reviewed_at` to the actual inspection date. An explicit
`first_publication_date` correction requires a primary `date_evidence_url`;
do not use a DOI registration date or an inferred January 1 date. Reviewed
supplements missed by bounded queries may be listed under `supplement_dois`
in the query manifest, with their discovery provenance kept separate.
`config/arctic_voyage_shortlist.json` is the historical first-release shortlist,
not the cumulative packet inventory.

A paper can support several independent claims. Use `additional_claims` for
findings with their own stable suffix, evidence type, bilingual statement,
design, locator and citation limit. Use `correction` to link an inspected
publisher notice (DOI, publication date, bilingual note) without adding a
second source. See the [Cao et al. packet](config/arctic_voyage_reviewed_2026-11-18.json).

An institute in Sanya, an Arctic study area, or a ship name alone does not prove
that a paper used the 2025 Sanya–Arctic samples. Record the actual cruise code,
ship, sampling year and supporting locator. Keep official mission reports,
preprints, genomic potential, transcript signals and measured rates distinct.
Multiple papers may reuse one voyage or culture collection.

北极航次专题优先最近五年，较早基线单列。只有阅读原始材料后才修改明确证据包。
新增核查按日期单独保存，跨批次 DOI 不得重复；首次发表日期修订须附原始来源，不能
用 DOI 注册日或不明来源的 1 月 1 日替代。历史候选短名单不代表累计证据包总数。
作者单位位于三亚、研究区在北极或提到某船，均不能单独证明使用了 2025 年三亚航次
样品。应记录实际航次、船舶、采样年份及证据位置，并区分官方公告、预印本、基因组
潜力、转录信号和实测速率；多篇论文也可能共享同一航次或培养库。
