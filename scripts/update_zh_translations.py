#!/usr/bin/env python3
"""Maintain the Simplified-Chinese presentation layer for the explorer.

The English evidence records remain canonical.  This script translates only the
fields presented by the website, stores them separately, and fingerprints each
record so later literature updates can be detected without overwriting valid
translations silently.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = DATA / "i18n.zh-CN.json"
TRANSLATE_URLS = (
    "https://translate.googleapis.com/translate_a/single",
    "https://clients5.google.com/translate_a/single",
)
SPLITTER = "ZXQ987654QXZ"


UI_EN = {
    "site_title": "Polar Evidence Atlas",
    "meta_description": "Citation-first explorer for Arctic and Antarctic biological and Earth-system literature.",
    "catalog_aria": "Literature catalog and filters",
    "literature_filters": "Literature filters",
    "project_files": "Project files",
    "graph_totals": "Knowledge graph totals",
    "brand_home": "Polar Evidence Atlas home",
    "brand_name": "Polar Evidence Atlas",
    "brand_version": "Citation-first · live corpus",
    "search_label": "Search title, author, finding, or DOI",
    "search_placeholder": "Search evidence…",
    "open_command_search": "Open command search",
    "refine_corpus": "Refine corpus",
    "area": "Area",
    "pole": "Pole",
    "year": "Year",
    "evidence": "Evidence",
    "all_areas": "All areas",
    "all_poles": "All polar regions",
    "all_years": "All years",
    "all_evidence": "All evidence",
    "reset_filters": "Reset filters",
    "curated_sources": "Curated sources",
    "language": "Language",
    "english": "English",
    "chinese": "Chinese",
    "color_theme": "Color theme",
    "light": "Light",
    "dark": "Dark",
    "system": "System",
    "eyebrow": "Evidence graph · versioned literature",
    "hero_title": "Read the polar system as connected evidence.",
    "hero_subtitle": "Move from poles to habitats, processes, and individual papers. Every scientific relationship resolves to its sampling scope, analytical basis, confidence, and citation limits.",
    "article_opening": "Article opening",
    "download_graphml": "GraphML",
    "download_jsonld": "JSON-LD",
    "download_bibtex": "BibTeX",
    "stat_sources": "Curated papers",
    "stat_claims": "Atomic claims",
    "stat_recent": "From 2024 onward",
    "stat_candidates": "Promoted / retained",
    "active_filters": "Active filters",
    "clear_all": "Clear all",
    "remove_filter": "Remove {label} filter",
    "graph_structure": "Evidence structure",
    "graph_structure_subtitle": "Areas connect to their most frequent study facets.",
    "overview": "Overview",
    "graph_description": "A layered knowledge graph connecting poles, literature areas, sources, and study concepts. Select a node to filter or inspect sources.",
    "graph_note_overview": "Node counts and edge thickness reflect matching curated sources. Select a pole, area, or facet to narrow the corpus; select a paper for its evidence neighborhood.",
    "graph_no_matches": "No evidence paths match the filters.",
    "layer_pole": "Pole",
    "layer_area": "Literature area",
    "layer_facet": "Frequent study facet",
    "matching_sources": "{count} matching source(s)",
    "source_count": "{count} source(s)",
    "source_graph": "Source evidence neighborhood",
    "source_graph_note": "Profile links show what was sampled, measured, or analyzed. The highlighted arrow is the curated atomic claim; its evidence class and limitations appear in the profile.",
    "evidence_profile": "Evidence profile",
    "evidence_profile_subtitle": "What the paper supports—and what it does not.",
    "how_to_read": "How to read this atlas",
    "how_to_read_body": "Select a paper to inspect its full evidence profile. The overview graph aggregates only curated sources that pass the current filters.",
    "evidence_classes": "Evidence classes",
    "reported": "Reported",
    "reported_definition": "Observed or experimentally measured by the source.",
    "inferred": "Inferred",
    "inferred_definition": "Genome content, host prediction, proxy, association, or reconstruction.",
    "modeled": "Modeled",
    "modeled_definition": "Numerical or statistical model result or projection.",
    "synthesized": "Synthesized",
    "synthesized_definition": "Conclusion assembled across studies in a review.",
    "citation_safety": "Citation safety",
    "citation_safety_body": "Each record separates appropriate citation uses from claims that exceed the study design, sampling domain, or analytical basis.",
    "open_doi": "Open DOI",
    "copy_key": "Copy citation key",
    "copy_bibtex": "Copy BibTeX",
    "study_design": "Study design",
    "type": "Type",
    "space": "Space",
    "time": "Time",
    "sampling": "Sampling",
    "methods": "Methods",
    "variables": "Variables",
    "key_findings": "Key findings",
    "cite_for": "Use this source for",
    "atomic_claim": "Atomic claim",
    "atomic_claims": "Atomic claims",
    "scope": "Scope",
    "basis": "Basis",
    "confidence_reason": "Why this confidence",
    "confidence": "confidence",
    "limitations": "Limitations",
    "do_not_overcite": "Do not over-cite for",
    "data_curation": "Data and curation",
    "accessions": "Accessions",
    "none_recorded": "None recorded in this profile",
    "checked": "Checked",
    "key": "Key",
    "citation_key_copied": "Citation key copied",
    "bibtex_copied": "BibTeX copied",
    "concept_filter": "Concept filter: {label}",
    "clear_concept_filter": "Clear concept filter",
    "matching_papers": "{count} matching paper(s)",
    "no_sources": "No curated sources match these filters.",
    "built_status": "Graph built {built} · Curated records verified through {verified}",
    "candidate_footer": "Candidate results remain quarantined until review",
    "interface_credit": "Interface inspired by ThreeUI Community (MIT)",
    "command_title": "Search the evidence atlas",
    "command_dialog": "Search curated polar literature",
    "command_placeholder": "Title, author, finding, concept, or DOI…",
    "command_results": "Results",
    "command_preview": "Evidence preview",
    "command_empty": "No curated source matches this search.",
    "command_hint_move": "Move",
    "command_hint_open": "Open",
    "command_hint_close": "Close",
    "command_initial": "Start typing to search across English and Chinese evidence text.",
    "published_title": "Published title",
    "translated_title": "Chinese translation",
    "translation_note": "Chinese is a terminology-normalized reading translation; published bibliographic text remains unchanged for citation.",
}


UI_ZH = {
    "site_title": "极地证据图谱",
    "meta_description": "以引文为核心，探索北极与南极生物及地球系统文献。",
    "catalog_aria": "文献目录与筛选条件",
    "literature_filters": "文献筛选条件",
    "project_files": "项目文件",
    "graph_totals": "知识图谱统计",
    "brand_home": "返回极地证据图谱首页",
    "brand_name": "极地证据图谱",
    "brand_version": "引文优先 · 持续更新",
    "search_label": "按标题、作者、研究发现或 DOI 检索",
    "search_placeholder": "检索证据…",
    "open_command_search": "打开快捷检索",
    "refine_corpus": "筛选文献库",
    "area": "研究领域",
    "pole": "极区",
    "year": "年份",
    "evidence": "证据类型",
    "all_areas": "全部领域",
    "all_poles": "全部极区",
    "all_years": "全部年份",
    "all_evidence": "全部证据",
    "reset_filters": "重置筛选条件",
    "curated_sources": "精选文献",
    "language": "语言",
    "english": "English",
    "chinese": "中文",
    "color_theme": "配色模式",
    "light": "浅色",
    "dark": "深色",
    "system": "跟随系统",
    "eyebrow": "证据图谱 · 版本化文献库",
    "hero_title": "以证据网络解读极地系统",
    "hero_subtitle": "从两极延伸至生境、生态过程和具体论文。每一条科学关系均可追溯至采样范围、分析依据、置信度及引用边界。",
    "article_opening": "文章导论",
    "download_graphml": "GraphML",
    "download_jsonld": "JSON-LD",
    "download_bibtex": "BibTeX",
    "stat_sources": "精选论文",
    "stat_claims": "原子化论断",
    "stat_recent": "2024 年及以后",
    "stat_candidates": "已纳入 / 待核验",
    "active_filters": "当前筛选",
    "clear_all": "全部清除",
    "remove_filter": "移除“{label}”筛选条件",
    "graph_structure": "证据结构",
    "graph_structure_subtitle": "研究领域与其中最常见的研究要素相连。",
    "overview": "总览",
    "graph_description": "分层知识图谱连接极区、研究领域、文献来源与研究概念。选择节点可进一步筛选或查看文献。",
    "graph_note_overview": "节点计数与连线粗细表示符合条件的精选文献数量。选择极区、领域或研究要素可缩小文献范围；选择论文可查看其证据邻域。",
    "graph_no_matches": "没有符合当前筛选条件的证据路径。",
    "layer_pole": "极区",
    "layer_area": "研究领域",
    "layer_facet": "高频研究要素",
    "matching_sources": "{count} 篇相关文献",
    "source_count": "{count} 篇文献",
    "source_graph": "文献证据邻域",
    "source_graph_note": "档案连线显示论文采集、测量或分析的对象。高亮箭头表示经过整理的原子化论断；其证据类型与局限性列于右侧档案。",
    "evidence_profile": "证据档案",
    "evidence_profile_subtitle": "明确论文能够支持与不能支持的结论。",
    "how_to_read": "图谱阅读方法",
    "how_to_read_body": "选择论文可查看完整证据档案。总览图仅汇总符合当前筛选条件的精选文献。",
    "evidence_classes": "证据类型",
    "reported": "实测",
    "reported_definition": "由原文直接观察或通过实验测得。",
    "inferred": "推断",
    "inferred_definition": "依据基因组内容、宿主预测、代用指标、关联分析或重建结果得出。",
    "modeled": "模拟",
    "modeled_definition": "数值模型或统计模型的结果与预测。",
    "synthesized": "综合",
    "synthesized_definition": "综述对多项研究进行归纳后得出的结论。",
    "citation_safety": "引用边界",
    "citation_safety_body": "每条记录均区分适合引用的结论，以及超出研究设计、采样范围或分析依据的表述。",
    "open_doi": "打开 DOI",
    "copy_key": "复制引文键",
    "copy_bibtex": "复制 BibTeX",
    "study_design": "研究设计",
    "type": "类型",
    "space": "空间范围",
    "time": "时间范围",
    "sampling": "采样设计",
    "methods": "研究方法",
    "variables": "测量或推导变量",
    "key_findings": "主要发现",
    "cite_for": "适合引用于",
    "atomic_claim": "原子化论断",
    "atomic_claims": "原子化论断",
    "scope": "适用范围",
    "basis": "证据依据",
    "confidence_reason": "置信度说明",
    "confidence": "置信度",
    "limitations": "研究局限",
    "do_not_overcite": "不宜引申用于",
    "data_curation": "数据与整理信息",
    "accessions": "数据登录号",
    "none_recorded": "本档案未记录",
    "checked": "核验日期",
    "key": "引文键",
    "citation_key_copied": "已复制引文键",
    "bibtex_copied": "已复制 BibTeX",
    "concept_filter": "概念筛选：{label}",
    "clear_concept_filter": "清除概念筛选",
    "matching_papers": "符合条件的论文：{count} 篇",
    "no_sources": "没有符合当前筛选条件的精选文献。",
    "built_status": "图谱构建于 {built} · 精选记录核验至 {verified}",
    "candidate_footer": "候选文献须经审核后方可进入知识图谱",
    "interface_credit": "界面设计参考 ThreeUI Community（MIT）",
    "command_title": "检索极地证据图谱",
    "command_dialog": "检索精选极地文献",
    "command_placeholder": "输入标题、作者、研究发现、概念或 DOI…",
    "command_results": "检索结果",
    "command_preview": "证据预览",
    "command_empty": "没有符合检索条件的精选文献。",
    "command_hint_move": "移动",
    "command_hint_open": "打开",
    "command_hint_close": "关闭",
    "command_initial": "开始输入，即可同时检索中英文证据内容。",
    "published_title": "原文标题",
    "translated_title": "中文译题",
    "translation_note": "中文内容经过术语规范化，正式引用仍以原始出版信息为准。",
}


UI_EN.update({
    "site_title": "Earth & Ocean Evidence Atlas", "brand_name": "Earth & Ocean Evidence Atlas",
    "stat_candidates": "Discovery records",
    "meta_description": "Polar systems and South China Sea cold-seep literature, with microbial evidence and citation guidance.",
    "brand_home": "Earth & Ocean Evidence Atlas home", "brand_version": "Polar systems · cold seeps",
    "hero_title": "Connect evidence across Earth and ocean.",
    "hero_subtitle": "Explore polar systems and South China Sea cold seeps. Follow microbial communities from water columns to sediments, with every curated claim linked to its study scope and citation limits.",
    "pole": "Region", "all_poles": "All regions", "layer_pole": "Region",
    "graph_description": "A layered graph connecting regions, research areas, sources, and study concepts.",
    "graph_note_overview": "Node counts and edge thickness reflect matching curated sources. Select a region, area, or facet to narrow the corpus; select a paper for its evidence neighborhood.",
    "command_dialog": "Search curated literature", "collection": "Collection", "compartment": "Compartment", "topic": "Topic", "site": "Study site",
    "all_collections": "All collections", "all_compartments": "All compartments", "all_topics": "All topics", "all_sites": "All sites",
    "cold_seep_guide": "Cold-seep guide", "library_title": "Cold-seep literature", "library_window": "Publication window", "discussion_use": "Use in the discussion", "discussion_guide": "Discussion comparisons ↗",
    "library_note": "Discover studies by sampled compartment, topic, and site. Inventory tags are provisional title/abstract classifications. Open a curated evidence profile for findings checked against the source. Published titles retain their original language for citation.",
    "library_search": "Title, DOI, author, or topic…", "priority": "Focus", "all_priorities": "All studies", "microbial_priority": "Microbial studies", "context_priority": "Environmental context",
    "published": "First publication", "paper": "Paper", "source_review": "Source review", "review_pending": "Source review pending", "view_evidence": "View evidence",
    "library_count": "{count} of {total} inventory records", "library_empty": "No inventory records match these filters.",
    "download_inventory": "Download inventory ↓", "apa_references": "APA 7 references ↗", "preprint": "Preprint",
    "all_review_statuses": "All review stages", "review_curated": "Curated evidence", "review_awaiting_source_review": "Awaiting source review",
    "review_awaiting_source_text": "Source text needed", "review_screened_context": "Screened: context", "review_excluded": "Excluded after screening", "review_linked_notice": "Linked correction notice",
    "access_full_text_extracts": "Full-text excerpts checked", "access_abstract": "Abstract-scoped evidence",
    "review_version_check": "Check publication version",
    "review_ledger": "Review ledger ↗", "profile_export": "Evidence profiles ↗",
})
UI_ZH.update({
    "site_title": "地球与海洋证据图谱", "brand_name": "地球与海洋证据图谱",
    "stat_candidates": "发现文献记录",
    "meta_description": "汇集极地系统与南海冷泉文献，提供微生物证据及引用指引。",
    "brand_home": "返回地球与海洋证据图谱首页", "brand_version": "极地系统 · 南海冷泉",
    "hero_title": "以证据串联地球与海洋系统",
    "hero_subtitle": "探索极地系统与南海冷泉，追踪水体和沉积物中的微生物群落。每条精选论断均对应明确的研究范围与引用边界。",
    "pole": "区域", "all_poles": "全部区域", "layer_pole": "区域",
    "graph_description": "分层图谱连接区域、研究领域、文献与研究概念。",
    "graph_note_overview": "节点计数与连线粗细表示符合条件的精选文献数量。选择区域、领域或研究要素可缩小范围；选择论文可查看其证据邻域。",
    "command_title": "检索证据图谱", "command_dialog": "检索精选研究文献",
    "collection": "文献专题", "compartment": "采样介质", "topic": "研究主题", "site": "研究站位",
    "all_collections": "全部专题", "all_compartments": "全部采样介质", "all_topics": "全部主题", "all_sites": "全部站位",
    "cold_seep_guide": "冷泉文献指南", "library_title": "冷泉文献目录", "library_window": "发表时间范围", "discussion_use": "讨论部分的引用用途", "discussion_guide": "讨论比较指南 ↗",
    "library_note": "按采样介质、主题和站位查找文献。目录标签来自标题与摘要的初步分类；已核查的研究发现可在精选证据档案中查看。正式发表的标题保留原始语言，便于准确引用。",
    "library_search": "输入标题、DOI、作者或主题…", "priority": "研究重点", "all_priorities": "全部研究", "microbial_priority": "微生物研究", "context_priority": "环境背景",
    "published": "首次发表", "paper": "论文", "source_review": "原文核查", "review_pending": "待核查原文", "view_evidence": "查看证据档案",
    "library_count": "符合条件：{count} 条，共 {total} 条", "library_empty": "没有符合筛选条件的目录记录。",
    "download_inventory": "下载文献目录 ↓", "apa_references": "APA 7 参考文献 ↗", "preprint": "预印本",
    "all_review_statuses": "全部核查阶段", "review_curated": "已建立证据档案", "review_awaiting_source_review": "待核查原文",
    "review_awaiting_source_text": "需获取支持性原文", "review_screened_context": "已初筛：背景文献", "review_excluded": "初筛后排除", "review_linked_notice": "已关联勘误",
    "access_full_text_extracts": "已核查相关全文段落", "access_abstract": "证据范围限于摘要",
    "review_version_check": "需核查发表版本",
    "review_ledger": "核查记录 ↗", "profile_export": "证据档案导出 ↗",
})

# Two-tier field library (recent works and highly cited classics).
UI_EN.update({
    "field_library_title": "Field literature: recent and classic", "field_library_window": "Recent window", "field_library_as_of": "Citations retrieved",
    "field_library_note": "Every field lists recent works from its rolling window, highly cited classics published before it, and foundations: older works the field's recent papers rely on whose titles do not name its region. Records are discovery candidates, not evidence; citation counts are Crossref counts used for ranking only. Open a curated profile for checked findings.",
    "download_field_library": "Download field library ↓", "field_label": "Field", "tier_label": "Tier", "facet_label": "Theme", "status_label": "Status", "sort_label": "Sort",
    "citations_label": "Citations", "field_library_search": "Title, DOI, author, or journal…",
    "all_tiers": "All tiers", "tier_classic": "Classic", "tier_foundation": "Foundation", "tier_recent": "Recent", "tier_baseline": "Curated baseline", "all_facets": "All themes",
    "field_status_curated": "Curated evidence", "field_status_screened": "Screened in a ledger", "field_status_awaiting_screening": "Awaiting screening",
    "sort_tier": "Classics first", "sort_citations": "Most cited", "sort_local": "Most cited by recent field papers", "sort_newest": "Newest first", "sort_oldest": "Oldest first",
    "field_library_local": "cited by {count} recent field papers", "field_library_more": "Show {count} more", "jump_field_library": "Field literature",
    "field_library_pointer": "The field literature table below lists {count} papers across the fields: recent works, classics and foundations. Most are discovery records awaiting review, not evidence.",
    "field_library_count": "{count} of {total} field records", "field_library_truncated": "(first {shown} shown; refine filters or download the CSV)",
    "field_library_summary": "Field summary ↗", "field_library_classics": "Classics, APA 7 ↗", "field_library_full_text": "Full-text reviews ↗",
})
UI_ZH.update({
    "field_library_title": "领域文献：近期与经典", "field_library_window": "近期窗口", "field_library_as_of": "引用次数检索于",
    "field_library_note": "各领域列出滚动窗口内的近期文献、窗口之前发表的高被引经典文献，以及基础文献（近期领域文献依赖、但标题不含领域地理词的早期研究）。记录仅为发现候选，不构成证据；引用次数取自 Crossref，仅用于排序。已核查的研究发现请查看精选证据档案。",
    "download_field_library": "下载领域文献库 ↓", "field_label": "领域", "tier_label": "层级", "facet_label": "主题", "status_label": "状态", "sort_label": "排序",
    "citations_label": "被引次数", "field_library_search": "输入标题、DOI、作者或期刊…",
    "all_tiers": "全部层级", "tier_classic": "经典", "tier_foundation": "基础文献", "tier_recent": "近期", "tier_baseline": "已建档基线", "all_facets": "全部主题",
    "field_status_curated": "已建立证据档案", "field_status_screened": "已在核查记录中筛查", "field_status_awaiting_screening": "待筛查",
    "sort_tier": "经典优先", "sort_citations": "被引最多", "sort_local": "近期领域文献引用最多", "sort_newest": "最新优先", "sort_oldest": "最早优先",
    "field_library_local": "被 {count} 篇近期领域文献引用", "field_library_more": "再显示 {count} 条", "jump_field_library": "领域文献",
    "field_library_pointer": "下方领域文献表收录各领域共 {count} 篇论文，包括近期文献、经典文献与基础文献；其中多数为待核查的发现记录，不构成证据。",
    "field_library_count": "符合条件：{count} 条，共 {total} 条领域记录", "field_library_truncated": "（仅显示前 {shown} 条；请缩小筛选范围或下载 CSV）",
    "field_library_summary": "领域概览 ↗", "field_library_classics": "经典文献 APA 7 ↗", "field_library_full_text": "全文核查 ↗",
})

# Public navigation and geographic overview. Only UI copy changes here.
UI_EN.update({
    "skip_explorer": "Skip to evidence explorer", "site_nav": "Atlas sections",
    "nav_intro": "Overview", "nav_evidence": "Evidence", "nav_literature": "Literature", "nav_project": "Project",
    "intro_kicker": "Polar science and cold seeps", "intro_title_a": "From polar ice", "intro_title_b": "to the deep ocean.",
    "intro_summary": "Explore microbial life, ocean circulation, and seafloor geochemistry. Follow each curated finding back to the study, the sample, and the limits of the evidence.",
    "intro_explore": "Explore evidence", "intro_library": "Browse literature", "intro_claims": "Evidence claims", "intro_fields": "Research fields", "intro_discovery": "Field-library DOIs",
    "matching_papers": "{count} matching", "field_library_pointer": "The field library contains {count} DOI records. Most are discovery records awaiting review, not checked evidence.",
    "globe_kicker": "Geographic index", "globe_views": "Geographic views", "globe_open": "View evidence",
    "globe_note": "Regional orientation; markers do not show sampling stations.", "globe_scope": "{count} curated papers in this view",
    "region_world": "World", "region_arctic": "Arctic", "region_antarctic": "Antarctic", "region_scs": "South China Sea", "region_global": "Global seeps",
    "map_gulf": "Gulf of Mexico", "map_costa_rica": "Costa Rica margin", "map_ne_pacific": "NE Pacific margin", "globe_credit": "Basemap: Natural Earth",
    "explorer_kicker": "Research workbench", "explorer_title": "Evidence explorer", "explorer_summary": "Filter the curated corpus, then open a paper to inspect its methods, findings, and citation limits.",
    "jump_seep_library": "Cold-seep library", "graph_structure": "Evidence pathways", "graph_structure_subtitle": "Leading connections in the filtered evidence.",
    "graph_description": "Interactive links between regions, research areas, and study concepts. Select a node to filter the curated corpus.",
    "graph_note_overview": "The graph shows leading links; wider lines mean more matching papers. Hover or focus a node to trace its links. Select it to filter. A paper may appear in more than one category.",
    "graph_scroll_hint": "Scroll sideways to see all columns.", "layer_facet": "Study facet", "source_count": "{count} papers",
    "project_title": "Read, cite, and reuse.", "project_summary": "The evidence, classification rules, and exports live in the same public repository. Discovery records are distinct from checked evidence.",
    "project_read": "Reading guides", "project_data": "Data downloads", "project_source": "Project source", "project_repo": "GitHub repository", "project_contribute": "Contributing guide", "project_voyages": "Arctic voyage guide",
    "download_inventory": "Download inventory", "download_field_library": "Download field library", "apa_references": "APA 7 references", "review_ledger": "Review ledger",
    "profile_export": "Evidence profiles", "discussion_guide": "Discussion comparisons", "field_library_summary": "Field summary", "field_library_classics": "Classics, APA 7", "field_library_full_text": "Full-text reviews",
})
UI_ZH.update({
    "skip_explorer": "跳转至证据浏览器", "site_nav": "图谱栏目",
    "nav_intro": "概览", "nav_evidence": "证据", "nav_literature": "文献", "nav_project": "项目",
    "intro_kicker": "极地科学与冷泉研究", "intro_title_a": "从极地冰层", "intro_title_b": "到深海",
    "intro_summary": "探索微生物多样性、海洋环流与海底地球化学。每条精选结论均可追溯到原始研究、样品范围和证据局限。",
    "intro_explore": "浏览证据", "intro_library": "查阅文献", "intro_claims": "证据论断", "intro_fields": "研究领域", "intro_discovery": "领域文献库 DOI",
    "matching_papers": "符合条件：{count} 篇", "field_library_pointer": "领域文献库共收录 {count} 条 DOI 记录，多数是待核查的检索记录，并非已核查的证据。",
    "globe_kicker": "地理索引", "globe_views": "地理视图", "globe_open": "查看证据",
    "globe_note": "标记仅指示大致区域，不代表实际采样站位。", "globe_scope": "此视图包含 {count} 篇精选文献",
    "region_world": "全球概览", "region_arctic": "北极", "region_antarctic": "南极", "region_scs": "南海", "region_global": "全球冷泉",
    "map_gulf": "墨西哥湾", "map_costa_rica": "哥斯达黎加陆缘", "map_ne_pacific": "东北太平洋陆缘", "globe_credit": "底图：Natural Earth",
    "explorer_kicker": "研究工作台", "explorer_title": "证据浏览器", "explorer_summary": "筛选精选文献，打开论文档案查看研究方法、主要发现及引用边界。",
    "jump_seep_library": "冷泉文献目录", "graph_structure": "证据关联", "graph_structure_subtitle": "当前筛选条件下的主要证据关联。",
    "graph_description": "区域、研究领域与研究要素之间的交互图。选择节点可筛选精选文献。",
    "graph_note_overview": "图中仅展示主要关联。连线越粗，符合条件的文献越多。悬停或聚焦节点可查看相关连线，选择节点可筛选。一篇文献可归入多个类别。",
    "graph_scroll_hint": "横向滚动以查看全部列。", "layer_facet": "研究要素", "source_count": "{count} 篇",
    "project_title": "查阅、引用与复用", "project_summary": "证据档案、分类规则和导出文件统一保存在公开仓库。检索发现的文献记录与已核查的证据分开管理。",
    "project_read": "阅读指南", "project_data": "数据下载", "project_source": "项目源码", "project_repo": "GitHub 仓库", "project_contribute": "参与贡献", "project_voyages": "北极航次文献指南",
    "download_inventory": "下载文献目录", "download_field_library": "下载领域文献库", "apa_references": "APA 7 参考文献", "review_ledger": "核查记录",
    "profile_export": "证据档案", "discussion_guide": "讨论比较指南", "field_library_summary": "领域概览", "field_library_classics": "经典文献（APA 7）", "field_library_full_text": "全文核查",
})

UI_EN.update({
    "nav_literature": "Discovery",
    "mark_name": "Earth & Ocean", "mark_kind": "Evidence Atlas", "header_search": "Search", "nav_regions": "Regions",
    "intro_kicker": "Field guide to polar and deep-sea research",
    "intro_title_a": "From sea ice", "intro_title_b": "to cold seeps.",
    "intro_summary": "What lives in the ice, moves with the water, or persists beneath the seafloor? Follow the samples back to the studies and see what the evidence supports.",
    "intro_explore": "Browse full-text papers", "intro_library": "Open research desk", "intro_regions": "Explore by region",
    "plate_title": "Habitat cross-section", "plate_schematic": "Different sites · not to scale",
    "plate_controls": "Choose a sample habitat", "plate_ice": "Sea ice", "plate_water": "Water column", "plate_seafloor": "Seafloor",
    "plate_reference": "Read the study · {year}", "plate_read": "{sample}. Read: {title}",
    "plate_study_ice": "Bottom-ice filters near Utqiaġvik", "plate_study_water": "Microplankton in the western Arctic",
    "plate_study_seafloor": "Sediment cores at Jiaolong F3", "plate_unavailable": "No reviewed example is available.",
    "intro_discovery": "Discovery records", "stat_full_text": "Full-text reviewed",
    "review_stamp": "Latest full-text review · {date}",
    "nav_updates": "Updates", "updates_kicker": "Editorial record", "updates_title": "Review releases.",
    "updates_intro": "See what changed in each batch. Newly curated papers and records upgraded from abstract-only evidence are counted separately.",
    "updates_release_label": "Review release", "updates_kind_label": "Type of review change",
    "updates_meta": "Release {version} · {date}", "updates_all": "All",
    "updates_new": "New profiles", "updates_upgraded": "Upgrades",
    "updates_new_tag": "New profile", "updates_upgraded_tag": "Full-text upgrade",
    "updates_browse_all": "Browse papers", "updates_browse": "Browse papers ({count})",
    "updates_export": "Download APA 7", "updates_share": "Copy batch link",
    "updates_empty": "This release has no papers in this category.",
    "updates_export_title": "Atlas review release {version} · APA 7",
    "updates_corpus": "Release {version} · {kind}", "updates_selection": "Review release {version}",
    "updates_status": "Release {version}: {count} papers in {kind}.",
    "coverage_kicker": "Geographic index", "coverage_title": "Where the studies are.",
    "coverage_summary": "Select a region to browse its papers. A study can appear in more than one region.",
    "register_region": "Research region", "register_curated": "Curated", "register_checked": "Full text",
    "register_key": "Each bar shows the share of curated papers with inspected full-text evidence.",
    "register_open": "Browse {region}: {total} curated papers, {reviewed} full-text reviewed.",
    "coverage_full_text": "{count} full-text reviewed", "coverage_total": "{count} curated",
    "coverage_no_papers": "No curated papers in this view",
    "refine_corpus": "More filters", "full_text_only": "Full text only", "desk_aria": "Evidence views",
    "mode_papers": "Papers", "mode_graph": "Connections", "mode_compare": "Compare", "mode_coverage": "Coverage",
    "coverage_matrix_title": "What the evidence covers",
    "coverage_matrix_intro": "Each cell counts curated papers that support at least one claim of that kind. Select a cell to read them; empty cells show where the atlas has nothing yet.",
    "coverage_domain": "Research area", "coverage_papers": "Papers",
    "coverage_legend": "Deeper cells hold more papers. Selecting a cell filters the corpus; selecting it again clears that filter.",
    "coverage_cell_label": "{count} papers in {domain} with {evidence} evidence",
    "coverage_row_label": "{count} papers in {domain}",
    "coverage_years_title": "Publication years",
    "coverage_years_intro": "Bar height is the number of papers; the filled part is the share with full-text review.",
    "coverage_year_label": "{year}: {count} papers, {reviewed} full-text reviewed",
    "coverage_empty": "No curated papers match the current filters, so there is nothing to summarize.",
    "copy_view": "Copy link to this view", "view_link_copied": "View link copied. It reopens these filters.",
    "sort_relevance": "Best match", "matched_concept": "Concept",
    "search_corrected": "No exact match for “{typed}”; showing “{used}”.",
    "search_synonyms": "Also matching {terms}.", "search_tagged": "papers tagged “{label}”",
    "theme_compact": "Color theme: {mode}. Select to change.",
    "sort_reviewed": "Latest reviewed", "sort_recent_papers": "Newest publication", "sort_title_az": "Title A–Z",
    "reviewed_label": "Full-text reviewed", "abstract_label": "Abstract-scoped", "bibliographic_label": "Bibliographic only",
    "limited_label": "Other review scope", "checked_on": "Checked {date}",
    "discovery_loading": "Loading the discovery index…",
    "discovery_failed": "The discovery index could not be loaded. Check the connection and try again, or download the CSV above.",
    "discovery_retry": "Try again", "download_offline": "Offline atlas (one HTML file)",
    "paper_more": "Show {count} more papers", "paper_summary": "Citation guidance", "back_to_papers": "Back to papers",
    "inspected_source": "Inspected source", "copy_apa": "Copy APA 7", "apa_copied": "APA 7 citation copied",
    "share_paper": "Copy paper link", "link_copied": "Link copied", "copy_failed": "Could not copy. Select the text and copy it manually.",
    "pin_paper": "Add to comparison", "unpin_paper": "Remove from comparison", "compare_limit": "Compare up to three papers. Remove one to add another.",
    "comparison_title": "Compare evidence", "comparison_kicker": "Reading desk",
    "comparison_empty": "Put two or three papers side by side.",
    "comparison_guide": "Open a paper and choose Add to comparison. Compare sampling, findings, and interpretation limits before citing. Your selection stays on this browser.",
    "comparison_add_more": "Add another paper to compare it with this one.",
    "compare_share": "Copy comparison link", "compare_citations": "Copy APA 7 references",
    "compare_open": "Open profile", "compare_remove": "Remove {title}",
    "compare_study": "Study", "compare_finding": "Located findings", "compare_source_scope": "Sampling scope", "compare_evidence": "Review scope",
    "compare_scroll": "Scroll sideways for more papers.", "compare_unavailable": "No located claims in this profile.",
    "index_controls": "Choose a discovery index", "index_fields": "All research fields", "index_seeps": "Cold-seep inventories",
    "print_profile": "Print profile", "print_comparison": "Print comparison",
    "discovery_kicker": "Literature discovery", "discovery_title": "The discovery index.",
    "discovery_summary": "Search candidate records independently of the evidence desk. A DOI in this index does not mean its full text has been reviewed.",
})
UI_ZH.update({
    "nav_literature": "检索",
    "mark_name": "地球与海洋", "mark_kind": "证据图谱", "header_search": "搜索", "nav_regions": "区域",
    "intro_kicker": "极地与深海研究图册",
    "intro_title_a": "从海冰", "intro_title_b": "到冷泉",
    "intro_summary": "海冰里生活着什么？水中有哪些浮游生物？海床之下又藏着怎样的群落？从采样环境出发，回到原始论文，看看研究发现能支持哪些结论。",
    "intro_explore": "浏览已核查全文的论文", "intro_library": "打开研究工作台", "intro_regions": "按区域浏览",
    "plate_title": "采样环境剖面", "plate_schematic": "多地综合示意 · 非等比例",
    "plate_controls": "选择采样环境", "plate_ice": "海冰", "plate_water": "水体", "plate_seafloor": "海床",
    "plate_reference": "阅读研究案例 · {year}", "plate_read": "{sample}。阅读论文：{title}",
    "plate_study_ice": "乌特恰格维克近岸的底冰滤膜", "plate_study_water": "北冰洋西部的微型浮游生物",
    "plate_study_seafloor": "蛟龙冷泉 F3 站的沉积物岩芯", "plate_unavailable": "暂无已核查全文的研究案例。",
    "intro_discovery": "检索候选记录", "stat_full_text": "已核查全文",
    "review_stamp": "最近一次全文核查 · {date}",
    "nav_updates": "更新", "updates_kicker": "文献核查记录", "updates_title": "近期核查发布",
    "updates_intro": "按批次查看新增文献和核查进展。新建档的论文与从摘要核查提升为全文核查的论文分开统计。",
    "updates_release_label": "选择发布版本", "updates_kind_label": "查看的更新类型",
    "updates_meta": "版本 {version} · {date}", "updates_all": "全部",
    "updates_new": "新建档", "updates_upgraded": "补核全文",
    "updates_new_tag": "新建档", "updates_upgraded_tag": "已补核全文",
    "updates_browse_all": "浏览论文", "updates_browse": "浏览论文（{count} 篇）",
    "updates_export": "下载 APA 7 参考文献", "updates_share": "复制批次链接",
    "updates_empty": "此批次没有这类记录。",
    "updates_export_title": "图谱版本 {version} · APA 7 参考文献",
    "updates_corpus": "版本 {version} · {kind}", "updates_selection": "核查版本 {version}",
    "updates_status": "版本 {version}：{kind}，共 {count} 篇。",
    "coverage_kicker": "地理索引", "coverage_title": "研究分布在哪里？",
    "coverage_summary": "选择区域，浏览对应的研究。同一篇论文可能涉及多个区域。",
    "register_region": "研究区域", "register_curated": "精选论文", "register_checked": "已核查全文",
    "register_key": "横条表示该区域精选论文中已核查全文的比例。", "register_open": "浏览{region}：共 {total} 篇精选论文，其中 {reviewed} 篇已核查全文。",
    "coverage_full_text": "{count} 篇已核查全文", "coverage_total": "{count} 篇精选",
    "coverage_no_papers": "此视图暂无精选论文",
    "refine_corpus": "更多筛选条件", "full_text_only": "仅看全文核查", "desk_aria": "证据视图",
    "mode_papers": "论文", "mode_graph": "关联图", "mode_compare": "对比", "mode_coverage": "覆盖情况",
    "coverage_matrix_title": "证据覆盖了什么",
    "coverage_matrix_intro": "每个单元格统计至少支持一条该类论断的精选论文。点选单元格即可查看；空白单元格表示图谱尚无相关证据。",
    "coverage_domain": "研究领域", "coverage_papers": "论文数",
    "coverage_legend": "颜色越深表示论文越多。点选单元格即按其筛选，再次点选取消该筛选。",
    "coverage_cell_label": "{domain}领域中具有{evidence}证据的论文 {count} 篇",
    "coverage_row_label": "{domain}领域论文 {count} 篇",
    "coverage_years_title": "发表年份",
    "coverage_years_intro": "柱高表示论文数量，填充部分为已完成全文核查的比例。",
    "coverage_year_label": "{year} 年：论文 {count} 篇，其中已核查全文 {reviewed} 篇",
    "coverage_empty": "当前筛选条件下没有精选论文，无法生成统计。",
    "copy_view": "复制当前视图链接", "view_link_copied": "已复制视图链接，可重新打开当前筛选条件。",
    "sort_relevance": "最相关", "matched_concept": "概念",
    "search_corrected": "未找到“{typed}”的精确匹配，已显示“{used}”的结果。",
    "search_synonyms": "同时匹配：{terms}。", "search_tagged": "标注为“{label}”的论文",
    "theme_compact": "配色模式：{mode}。点按以切换。",
    "sort_reviewed": "按核查日期", "sort_recent_papers": "按发表年份", "sort_title_az": "按题名排序",
    "reviewed_label": "已核查全文", "abstract_label": "仅核查摘要", "bibliographic_label": "仅核查书目",
    "limited_label": "其他核查范围", "checked_on": "核查于 {date}",
    "discovery_loading": "正在加载候选文献索引…",
    "discovery_failed": "候选文献索引加载失败。请检查网络后重试，或下载上方的 CSV 文件。",
    "discovery_retry": "重试", "download_offline": "离线版图谱（单个 HTML 文件）",
    "paper_more": "再显示 {count} 篇", "paper_summary": "引用指南", "back_to_papers": "返回论文",
    "inspected_source": "查看核查原文", "copy_apa": "复制 APA 7 引文", "apa_copied": "已复制 APA 7 引文",
    "share_paper": "复制论文链接", "link_copied": "已复制链接", "copy_failed": "复制失败，请选择文本后手动复制。",
    "pin_paper": "加入对比", "unpin_paper": "移出对比", "compare_limit": "最多对比三篇论文。请移出一篇后再添加。",
    "comparison_title": "并排对比证据", "comparison_kicker": "阅读工作台",
    "comparison_empty": "并排查看两至三篇论文",
    "comparison_guide": "打开论文后选择「加入对比」，引用前可核对采样范围、发现与解释边界。对比清单保存在当前浏览器。",
    "comparison_add_more": "再添加一篇论文即可进行对比。",
    "compare_share": "复制对比链接", "compare_citations": "复制 APA 7 参考文献",
    "compare_open": "查看档案", "compare_remove": "移出「{title}」",
    "compare_study": "对比项目", "compare_finding": "有原文定位的发现", "compare_source_scope": "采样范围", "compare_evidence": "核查范围",
    "compare_scroll": "横向滚动可查看其余论文。", "compare_unavailable": "该档案暂无可定位的论断。",
    "index_controls": "选择候选文献目录", "index_fields": "各研究领域", "index_seeps": "冷泉专题",
    "print_profile": "打印论文档案", "print_comparison": "打印对比表",
    "discovery_kicker": "文献检索", "discovery_title": "候选文献索引",
    "discovery_summary": "在独立目录中检索候选文献。收录 DOI 并不代表已核查该论文的全文。",
})

# The curated catalogue includes several evidence access levels.
UI_EN.update({
    "intro_title_a": "Polar seas", "intro_title_b": "and cold seeps",
    "intro_summary": "Studies of polar ecosystems and deep-sea cold seeps, indexed by where and how the researchers collected their samples.",
    "intro_search": "Subject, place, author or DOI",
    "intro_regions": "Browse by region",
    "review_stamp": "Last reviewed {date}",
    "updates_title": "Recent reviews",
    "updates_intro": "Choose a batch to find new papers and earlier entries revisited in full text, or download the references.",
    "coverage_title": "Study regions",
    "explorer_totals": "The collection contains {count} findings. Open a paper to check the methods, supporting passage and limits on interpretation.",
    "discovery_totals": "The field index contains {count} records, including papers still awaiting review. Only curated studies contribute findings to the atlas.",
    "discovery_title": "Discovery index",
    "project_title": "Read, cite, and reuse",
    "abstract_label": "Abstract only",
    "plate_schematic": "A composite of different sites, not to scale.",
    "updates_upgraded_tag": "Upgraded to full text",
    "stat_abstract_only": "Abstract-only evidence",
    "evidence_tier_filter": "Evidence tier",
    "all_tiers": "All evidence tiers",
    "tier_full_text": "Full-text evidence",
    "tier_abstract_only": "Abstract-only evidence",
    "tier_limited": "Limited review",
    "tier_full_text_abstract_locators": "Full-text review; claims located to the abstract",
    "full_text_abstract_locator_notice": "This profile is recorded as full-text reviewed, but every claim locator is the abstract. Those findings are not located full-text claims. Cite the paper by DOI.",
    "recorded_review_scope": "Recorded review scope",
    "jump_unavailable_passage": "The recorded locator is not a passage or sentence location, so there is no exact full-text sentence to open.",
    "full_text_notice": "Full-text evidence: claims were extracted from inspected passages and keep their locators.",
    "abstract_only_notice": "Abstract-only evidence. The findings below come from the abstract and are not located full-text claims. Cite the paper by DOI.",
    "limited_notice": "Limited review. This record is not full-text evidence and is not an abstract-only finding set. Check the recorded review scope before citing.",
    "abstract_finding": "Abstract finding",
    "abstract_findings": "Abstract findings",
    "abstract_locator_prefix": "Abstract only:",
    "open_access_status": "Open-access status",
    "oa_gold": "Open access (gold)",
    "oa_hybrid": "Open access (hybrid)",
    "oa_green": "Open access (green)",
    "oa_diamond": "Open access (diamond)",
    "oa_bronze": "Free to read (bronze; no open license)",
    "oa_closed": "Not open access",
    "oa_unknown": "Open-access status unknown",
    "compare_finding": "Findings and locators",
    "mode_timeline": "Timeline",
    "mode_related": "Related claims",
    "export_bibtex": "Export BibTeX",
    "export_references": "Export reference list",
    "export_empty": "No papers in the current view have citations to export.",
    "export_bibtex_done": "Downloaded BibTeX for {count} papers.",
    "export_references_done": "Downloaded APA 7 references for {count} papers.",
    "export_references_title": "Atlas reference list · APA 7",
    "jump_to_passage": "Open recorded passage",
    "jump_passage_note": "The atlas records this passage locator. It does not store a sentence-level anchor, so the link opens the inspected full text rather than a specific sentence.",
    "jump_unavailable_abstract": "This paper is abstract-only, so there is no full-text sentence to open.",
    "jump_unavailable_limited": "This record has only a limited review, so there is no full-text sentence to open.",
    "jump_unavailable_locator": "No passage locator is recorded for this claim.",
    "jump_unavailable_abstract_locator": "The recorded locator is the abstract, not a full-text sentence.",
    "jump_unavailable_url": "No accessible full-text link is recorded for this paper.",
    "related_none_for_claim": "No other paper in the atlas shares this claim's recorded concept.",
    "related_for_claim": "{count} related claims in other papers share a recorded concept.",
    "related_more": "{count} more related claims are listed in the Related claims view.",
    "timeline_title": "Evidence by year",
    "timeline_intro": "This view counts curated papers and claims already in the atlas, grouped by publication year. It does not add new findings.",
    "timeline_topic": "Topic",
    "timeline_current_view": "Current filtered view",
    "timeline_empty": "No curated papers match this topic and the current filters.",
    "timeline_summary": "{papers} papers and {claims} claims in this topic.",
    "timeline_year_label": "{year}: {papers} papers, {claims} claims, {full} full-text, {abstract} abstract-only",
    "timeline_year_counts": "{papers} papers · {claims} claims · {full} full-text · {abstract} abstract-only",
    "timeline_axis": "Publication year",
    "timeline_year_heading": "{year}",
    "nav_timeline": "Timeline",
    "stat_timeline": "Evidence by year",
    "related_title": "Related claims",
    "related_intro": "Claims are linked only when they share a recorded concept, subject, or object. The atlas does not infer extra relationships.",
    "related_concept": "Shared concept",
    "related_empty": "No recorded concepts are available in the current view.",
    "related_single": "{concept}: {claims} claims in {papers} papers. Overlap across papers needs at least two papers.",
    "related_summary": "{concept}: {claims} claims across {papers} papers.",
})
UI_ZH.update({
    "intro_title_a": "极地海洋", "intro_title_b": "与深海冷泉",
    "intro_summary": "按采样地点和研究方法查阅极地生态系统与深海冷泉文献，了解各项研究的发现及其适用范围。",
    "intro_search": "检索主题、地点、作者或 DOI",
    "intro_regions": "按区域浏览",
    "review_stamp": "最近核查：{date}",
    "updates_title": "近期文献核查",
    "updates_intro": "按批次查阅新增论文和补充核查全文的既有论文，或下载该批次的参考文献。",
    "coverage_title": "研究区域",
    "explorer_totals": "共收录 {count} 条研究发现。打开论文档案，可查看研究方法、原文出处及结论的适用范围。",
    "discovery_totals": "领域文献索引共收录 {count} 条记录，其中包括待核查的论文。只有经过核查的精选论文才会为图谱提供研究证据。",
    "plate_schematic": "多个地点的综合示意，未按比例绘制。",
    "stat_abstract_only": "仅摘要证据",
    "evidence_tier_filter": "证据层级",
    "all_tiers": "全部证据层级",
    "tier_full_text": "全文证据",
    "tier_abstract_only": "仅摘要证据",
    "tier_limited": "有限核查",
    "tier_full_text_abstract_locators": "已核查全文；论断仅定位到摘要",
    "full_text_abstract_locator_notice": "该档案记录为全文核查，但每条论断的证据位置都是摘要。这些发现不是已定位的全文论断。请通过 DOI 引用该论文。",
    "recorded_review_scope": "记录的核查范围",
    "jump_unavailable_passage": "已记录的位置不是段落或句子位置，因此没有可打开的全文原句。",
    "full_text_notice": "全文证据：论断摘自已核查段落，并保留证据位置。",
    "abstract_only_notice": "仅摘要证据。下列发现来自摘要，不是已定位的全文论断。请通过 DOI 引用该论文。",
    "limited_notice": "有限核查。该记录既不是全文证据，也不是仅摘要发现集。引用前请核对其记录的核查范围。",
    "abstract_finding": "摘要发现",
    "abstract_findings": "摘要发现",
    "abstract_locator_prefix": "仅摘要：",
    "open_access_status": "开放获取状态",
    "oa_gold": "开放获取（金色）",
    "oa_hybrid": "开放获取（混合）",
    "oa_green": "开放获取（绿色）",
    "oa_diamond": "开放获取（钻石）",
    "oa_bronze": "可免费阅读（Bronze，无开放许可）",
    "oa_closed": "非开放获取",
    "oa_unknown": "开放获取状态未知",
    "compare_finding": "发现与证据位置",
    "reviewed_label": "全文证据",
    "abstract_label": "仅摘要证据",
    "mode_timeline": "时间线",
    "mode_related": "相关论断",
    "export_bibtex": "导出 BibTeX",
    "export_references": "导出参考文献列表",
    "export_empty": "当前视图中没有可导出的引文。",
    "export_bibtex_done": "已下载 {count} 篇论文的 BibTeX。",
    "export_references_done": "已下载 {count} 篇论文的 APA 7 参考文献。",
    "export_references_title": "图谱参考文献列表 · APA 7",
    "jump_to_passage": "打开已记录段落",
    "jump_passage_note": "图谱记录了该段落位置，但没有句子级锚点，因此链接打开的是已核查全文，而不是某一句原文。",
    "jump_unavailable_abstract": "该论文仅核查摘要，因此没有可打开的全文句子。",
    "jump_unavailable_limited": "该记录仅有有限核查，因此没有可打开的全文句子。",
    "jump_unavailable_locator": "该论断没有记录段落位置。",
    "jump_unavailable_abstract_locator": "已记录的位置是摘要，不是全文句子。",
    "jump_unavailable_url": "该论文没有记录可访问的全文链接。",
    "related_none_for_claim": "图谱中没有其他论文共享该论断已记录的概念。",
    "related_for_claim": "其他论文中有 {count} 条相关论断共享已记录的概念。",
    "related_more": "其余 {count} 条相关论断见「相关论断」视图。",
    "timeline_title": "按年份查看证据",
    "timeline_intro": "此视图按发表年份统计图谱中已有的精选论文和论断，不新增研究发现。",
    "timeline_topic": "主题",
    "timeline_current_view": "当前筛选视图",
    "timeline_empty": "没有精选论文符合该主题和当前筛选条件。",
    "timeline_summary": "该主题共有 {papers} 篇论文、{claims} 条论断。",
    "timeline_year_label": "{year} 年：{papers} 篇论文，{claims} 条论断，其中全文 {full} 篇，仅摘要 {abstract} 篇",
    "timeline_year_counts": "{papers} 篇论文 · {claims} 条论断 · 全文 {full} 篇 · 仅摘要 {abstract} 篇",
    "timeline_axis": "发表年份",
    "timeline_year_heading": "{year} 年",
    "nav_timeline": "时间线",
    "stat_timeline": "按年份查看证据",
    "related_title": "相关论断",
    "related_intro": "仅当论断共享已记录的概念、主语或宾语时才建立关联。图谱不会推断额外关系。",
    "related_concept": "共享概念",
    "related_empty": "当前视图中没有可用的已记录概念。",
    "related_single": "{concept}：{papers} 篇论文中有 {claims} 条论断。跨论文重叠至少需要两篇论文。",
    "related_summary": "{concept}：{papers} 篇论文中有 {claims} 条论断。",
})

LABELS_ZH = {
    "domains": {
        "Antarctic prokaryotes": "南极原核生物",
        "Antarctic viruses": "南极病毒",
        "Arctic prokaryotes": "北极原核生物",
        "Arctic viruses": "北极病毒",
        "Polar Earth system": "极地地球系统",
        "Polar eukaryotes": "极地真核生物",
        "Cold-seep prokaryotes": "冷泉原核生物",
        "Cold-seep viruses": "冷泉病毒",
        "Cold-seep microeukaryotes": "冷泉微型真核生物",
        "Cold-seep eukaryotes": "冷泉真核生物",
        "Cold-seep microbial resources": "冷泉微生物资源",
        "Cold-seep symbioses": "冷泉共生系统",
        "Cold-seep biogeochemistry": "冷泉生物地球化学",
    },
    "poles": {"Arctic": "北极", "Antarctic": "南极", "Bipolar": "两极", "Global": "全球", "South China Sea": "南海"},
    "evidence": {"reported": "实测", "inferred": "推断", "modeled": "模拟", "synthesized": "综合"},
    "confidence": {"high": "高", "moderate": "中等", "low": "低"},
    "predicates": {
        "harbours": "蕴含", "associated_with": "相关于", "infects_or_targets": "感染或靶向",
        "encodes_potential_for": "编码相关潜力", "drives": "驱动", "increases": "增加",
        "decreases": "降低", "shifts_to": "转变为", "supplies": "供应", "exports": "输出",
        "transports": "输送", "mixes_with": "与之混合", "limits": "限制", "co_limits": "共同限制",
        "supports": "支持", "formed_by": "由其形成", "separates": "分隔", "connects": "连接",
        "catalogues": "编目", "projects": "预测", "broader": "上位概念", "covers_pole": "涵盖极区",
        "covers_domain": "涵盖领域", "samples": "采样于", "uses_method": "采用方法",
        "studies_taxon": "研究类群", "studies_process": "研究过程", "evaluates_driver": "评估驱动因素", "covers_region": "涵盖区域",
    },
    "types": {
        "Pole": "极区", "Region": "区域", "WaterMass": "水团或洋流", "Habitat": "生境",
        "Taxon": "生物类群", "Process": "生态过程", "Driver": "环境驱动因素", "Method": "研究方法",
        "Nutrient": "营养盐", "Geology": "地质要素", "Geochemistry": "地球化学要素",
        "Domain": "研究领域", "Source": "文献来源", "Concept": "概念",
    },
}


# Labels and titles receive a human editorial pass because they are the most
# visible strings and short phrases provide too little context for MT systems.
CONCEPT_LABEL_OVERRIDES_ZH = {
    "pole:bipolar": "两极",
    "region:storfjordrenna": "Storfjordrenna 海槽",
    "region:bonanza-creek": "博南扎溪长期生态研究站",
    "region:qeqertarsuaq": "Qeqertarsuaq（西格陵兰）",
    "region:ross-ice-shelf": "罗斯冰架",
    "region:mercer-subglacial-lake": "默瑟冰下湖",
    "region:dome-fuji": "富士冰穹",
    "region:mertz-polynya": "默茨冰间湖",
    "region:western-antarctic-peninsula": "南极半岛西部",
    "habitat:melt-pond": "融池",
    "habitat:geothermal-soil": "南极地热生境",
    "habitat:sponge-holobiont": "海绵共生整体",
    "habitat:coastal-polynya": "沿岸冰间湖",
    "habitat:plastisphere": "海洋塑料际",
    "taxon:mirusviricota": "Mirusviricota 门",
    "taxon:crassvirales": "Crassvirales 目",
    "taxon:polinton-like-viruses": "Polinton 样病毒",
    "taxon:nitrosopumilaceae": "Nitrosopumilaceae 科",
    "taxon:nitrosopumilus": "“候选”Nitrosopumilus 属",
    "taxon:thioglobus": "Thioglobus 属",
    "taxon:patescibacteria": "Patescibacteria",
    "taxon:tariuqbacteria": "“候选”Tariuqbacteria",
    "taxon:haptophytes": "定鞭藻类",
    "taxon:cryptophytes": "隐藻类",
    "taxon:syndiniales": "Syndiniales 目",
    "taxon:cercozoa": "Cercozoa（丝足虫类）",
    "taxon:mast": "海洋异养型不等鞭毛类群（MAST）",
    "process:sulfur-reduction": "硫与硫酸盐还原",
    "process:atlantification": "大西洋化",
    "process:overturning-circulation": "翻转环流",
    "process:dense-water-formation": "密水形成",
    "driver:sea-ice-cover": "海冰覆盖",
    "driver:light": "光照可用性与光谱",
    "driver:oxygen": "氧可用性",
    "driver:moisture": "水分可用性",
    "driver:water-mass": "水团属性",
    "driver:bathymetry": "海底地形",
    "driver:wind": "风场强迫",
    "water:atlantic-water": "大西洋水",
    "water:pacific-water": "太平洋水",
    "method:stable-isotope-probing": "稳定同位素探针技术",
    "method:review-synthesis": "综述整合",
    "method:seda-dna": "沉积物古 DNA 宏条形码分析",
    "method:genome-resolved-analysis": "基因组解析宏基因组分析",
    "region:aasiaat": "阿西亚特沿岸地区",
    "region:bayelva": "Bayelva 多年冻土观测站",
    "habitat:active-layer-soil": "多年冻土活动层土壤",
    "habitat:benthic-microbial-mat": "底栖微生物席",
    "process:southern-ocean-teleconnection": "南大洋—热带遥相关",
    "driver:southern-annular-mode": "南半球环状模（SAM）",
    "method:community-knowledge": "社区知识协同生产",
    "taxon:antarctic-fur-seal": "南极毛皮海豹（Arctocephalus gazella）",
    "taxon:micromonas-polaris": "Micromonas polaris（极地微单胞藻）",
    "taxon:mpov-44t-a": "Micromonas polaris 病毒 MpoV-44T.A",
    "taxon:mpov-44t-b": "Micromonas polaris 病毒 MpoV-44T.B",
    "process:antimicrobial-resistance": "抗微生物药物耐药潜力",
    "taxon:bacteroidia": "拟杆菌纲",
    "taxon:ice-algae": "海冰藻类",
    "taxon:oleispira": "Oleispira 属",
    "taxon:bermanella": "Bermanella 属",
    "taxon:pseudoalteromonas": "假交替单胞菌属",
    "process:turbulent-nutrient-supply": "湍流营养盐输送",
    "process:sea-ice-melt-export": "海冰融化物质输出",
    "method:edna-metabarcoding": "环境 DNA 宏条形码分析",
    "method:primary-production-assay": "初级生产力测定",
    "method:mesocosm": "中尺度围隔实验",
}


SOURCE_TITLE_OVERRIDES_ZH = {
    "Seasonal dynamics and diversity of Antarctic marine viruses reveal a novel viral seascape": "南极海洋病毒的季节动态与多样性揭示全新的病毒群落图景",
    "Viruses under the Antarctic Ice Shelf are active and potentially involved in global nutrient cycles": "南极冰架下病毒具有活性，并可能参与全球营养元素循环",
    "Novel adaptive immune systems in pristine Antarctic soils": "未受扰动的南极土壤中的新型适应性免疫系统",
    "Distinct and rich assemblages of giant viruses in Arctic and Antarctic lakes": "北极和南极湖泊中独特而丰富的巨型病毒群集",
    "Viral Diversity in Polar Hydrocarbon-Contaminated Soils: A Transect Study from King George Island, Antarctica": "极地烃污染土壤中的病毒多样性：南极乔治王岛横断面研究",
    "Arctic Ocean virus communities and their seasonality, bipolarity, and prokaryotic associations": "北冰洋病毒群落及其季节性、两极分布和原核生物关联",
    "Surface microlayer-mediated virome dissemination in the Central Arctic": "中央北极海表微层介导的病毒组传播",
    "Active virus-host interactions at sub-freezing temperatures in Arctic peat soil": "北极泥炭土中亚冰点温度下的活跃病毒—宿主相互作用",
    "Past and present giant viruses diversity explored through permafrost metagenomics": "通过多年冻土宏基因组学探索古今巨型病毒多样性",
    "Genomic adaptation of giant viruses in polar oceans": "极地海洋巨型病毒的基因组适应",
    "Isolation of a Cohort of Giant Viruses From Above the Arctic Circle in Northern Norway": "从挪威北部北极圈以北地区分离出一组巨型病毒",
    "Genetic isolation and metabolic complexity of an Antarctic subglacial microbiome": "南极冰下微生物组的遗传隔离与代谢复杂性",
    "Metabolically flexible microorganisms rapidly establish glacial foreland ecosystems": "代谢灵活的微生物迅速构建冰川前缘地生态系统",
    "Unveiling unique microbial nitrogen cycling and nitrification driver in coastal Antarctica": "揭示南极沿岸独特的微生物氮循环及硝化作用驱动者",
    "Genomic profiling of Antarctic geothermal microbiomes using long-read, Hi-C, and single-cell techniques": "利用长读长、Hi-C 与单细胞技术解析南极地热微生物组",
    "Unveiling microbial guilds and symbiotic relationships in Antarctic sponge microbiomes": "揭示南极海绵微生物组中的微生物功能群与共生关系",
    "Seasonal recurrence and modular assembly of an Arctic pelagic marine microbiome": "北极远洋微生物组的季节性重现与模块化群落构建",
    "Metagenome-assembled-genomes recovered from the Arctic drift expedition MOSAiC": "MOSAiC 北极漂流考察中回收的宏基因组组装基因组",
    "Atlantic water influx and sea-ice cover drive taxonomic and functional shifts in Arctic marine bacterial communities": "大西洋水输入与海冰覆盖驱动北极海洋细菌群落的分类与功能转变",
    "Discovery of a novel bacterial class with the capacity to drive sulfur cycling and microbiome structure in a paleo-ocean analog": "在古海洋类比环境中发现可驱动硫循环和微生物组结构的新细菌纲",
    "Compendium of 530 metagenome-assembled bacterial and archaeal genomes from the polar Arctic Ocean": "极地北冰洋 530 个宏基因组组装细菌和古菌基因组汇编",
    "Water mass specific genes dominate the Southern Ocean microbiome": "水团特异性基因主导南大洋微生物组",
    "Antarctic soil prokaryotic diversity: a dataset of 319 metagenome-assembled genomes from Deception and Livingston Islands": "南极土壤原核生物多样性：欺骗岛和利文斯顿岛 319 个宏基因组组装基因组数据集",
    "Temporal succession and assembly of marine bacterial communities in Maxwell Bay, Antarctica during summer": "南极麦克斯韦湾夏季海洋细菌群落的时间演替与构建",
    "Nitrogen fixation in Arctic coastal waters (Qeqertarsuaq, West Greenland): influence of glacial melt on diazotrophs, nutrient availability, and seasonal blooms": "北极沿岸水域（西格陵兰 Qeqertarsuaq）的固氮作用：冰川融水对固氮生物、营养盐可用性和季节性藻华的影响",
    "Antarctic phytoplankton communities restructure under shifting sea-ice regimes": "海冰格局变化下南极浮游植物群落的重组",
    "Southern Ocean regime shift: divergent trends in surface phytoplankton community composition using a diagnostic pigment framework": "南大洋生态格局转变：利用诊断色素框架识别表层浮游植物群落组成的分化趋势",
    "Beyond blooms: the winter ecosystem reset determines microeukaryotic community dynamics in the Fram Strait": "超越藻华：冬季生态系统重置决定弗拉姆海峡微型真核生物群落动态",
    "Antarctic benthic ecological change": "南极底栖生态变化",
    "Biogeographic gradients of picoplankton diversity indicate increasing dominance of prokaryotes in warmer Arctic fjords": "微微型浮游生物多样性的生物地理梯度表明较暖北极峡湾中原核生物优势度上升",
    "Surface darkening by abundant and diverse algae on an Antarctic ice cap": "丰富多样的藻类使南极冰帽表面变暗",
    "Oceanic regions shape the composition of the Antarctic plastisphere": "海洋区域塑造南极塑料际群落组成",
    "Intense autumnal coastal biogenic particle settling fluxes align with phytoplankton phenology changes off the western Antarctic Peninsula": "南极半岛西部近海强烈的秋季沿岸生源颗粒沉降通量与浮游植物物候变化一致",
    "Marine eukaryote community responses to the climate and oceanographic changes in Storfjordrenna (southern Svalbard) over the past ~13.3 kyr BP: insights from sedimentary ancient DNA analysis": "过去约 1.33 万年以来 Storfjordrenna 海槽（斯瓦尔巴南部）海洋真核生物群落对气候与海洋变化的响应：沉积物古 DNA 分析",
    "Arctic Ocean bathymetry and its connections to tectonics, oceanography and climate": "北冰洋海底地形及其与构造、海洋学和气候的联系",
    "Antarctic Bottom Water in a changing climate": "变化气候中的南极底层水",
    "Antarctic coastal polynyas in the global climate system": "全球气候系统中的南极沿岸冰间湖",
    "The role of biota in the Southern Ocean carbon cycle": "生物群在南大洋碳循环中的作用",
    "Climate change and terrigenous inputs decrease the efficiency of the future Arctic Ocean’s biological carbon pump": "气候变化和陆源输入降低未来北冰洋生物碳泵效率",
    "Sea ice loss drives a regime shift in Arctic Ocean nitrogen biogeochemistry": "海冰消退驱动北冰洋氮生物地球化学格局转变",
    "The Antarctic Subglacial Hydrological Environment and International Drilling Projects: A Review": "南极冰下水文环境与国际钻探计划：综述",
    "Tectonic structures of the Dome Fuji region, East Antarctica, based on new magnetic data": "基于新磁测数据的东南极富士冰穹区域构造",
    "Tectonic evolution of the Amerasia Basin, Arctic Ocean": "北冰洋阿美拉西亚盆地的构造演化",
    "Recent advances in mineralogy, petrology, geochemistry, and geochronology in East Antarctica": "东南极矿物学、岩石学、地球化学和地质年代学最新进展",
    "The Pan‐Arctic Continental Slope as an Intensifying Conveyer Belt for Nutrients in the Central Arctic Ocean (1985–2015)": "泛北极大陆坡作为中央北冰洋日益强化的营养盐输送带（1985—2015 年）",
    "Around one third of current Arctic Ocean primary production sustained by rivers and coastal erosion": "河流和海岸侵蚀维持当前北冰洋约三分之一的初级生产",
    "Manganese co-limitation of phytoplankton growth and major nutrient drawdown in the Southern Ocean": "锰共同限制南大洋浮游植物生长及主要营养盐消耗",
    "Giant iceberg meltwater increases upper-ocean stratification and vertical mixing": "巨型冰山融水增强上层海洋层化与垂向混合",
    "Arctic Permafrost Thawing Enhances Sulfide Oxidation": "北极多年冻土融化增强硫化物氧化",
    "Geology of the Eurasia Basin and Gakkel Ridge, Arctic Ocean: Review and update": "北冰洋欧亚盆地与加克尔海岭地质：综述与更新",
    "Limited impact of Greenland meltwater on abruptness and reversibility of future Atlantic overturning changes": "格陵兰融水对未来大西洋翻转环流突变性和可逆性的影响有限",
    "Tropical impacts of the Southern Ocean underestimated by mean-state biases": "平均态偏差导致低估南大洋对热带地区的影响",
    "Recent Dominant Transposition Events Affect Gene Regulatory Regions, but Not Coding Sequences, in Polar and Brown Bear Genomes": "近期主要转座事件影响北极熊和棕熊基因组的基因调控区，而不影响编码序列",
    "Impacts of future sea level change on Greenland from community knowledge, coastal mapping, and glacial isostatic adjustment models": "融合社区知识、沿岸测绘和冰川均衡调整模型评估未来海平面变化对格陵兰的影响",
    "Functional genetic potential of benthic microbial mat communities in Arctic, Antarctic, and sub-Antarctic lakes": "北极、南极及亚南极湖泊底栖微生物席群落的遗传功能潜力",
    "Interdecadal shift in the spring Southern Annular Mode intensifies its lagged influence on Antarctic summer sea ice": "春季南半球环状模年代际转变增强其对南极夏季海冰的滞后影响",
    "Capacity of Arctic fjord sediments to degrade carbohydrates from permafrost active layer": "北极峡湾沉积物降解多年冻土活动层来源碳水化合物的能力",
    "Seasonal thawing of high Arctic soils triggers selective microbial growth and predation": "高北极土壤季节性融化触发选择性微生物生长和捕食",
    "Investigating high pathogenicity avian influenza virus incursions to remote islands: detection of H5N1 on Gough Island in the South Atlantic Ocean": "调查高致病性禽流感病毒侵入偏远岛屿：在南大西洋高夫岛检出 H5N1",
    "Chromosome-scale genome assembly and annotation of Jonah's icefish Neopagetopsis ionah": "乔纳冰鱼 Neopagetopsis ionah 的染色体水平基因组组装与注释",
    "Infection Dynamics and Coexistence of Two Novel Arctic Phytoplankton Viruses": "两种新型北极浮游植物病毒的感染动态与共存",
    "Deep metagenomics uncovers functional adaptations and pathogenic risks in the gut microbiome of Antarctic fur seals (Arctocephalus gazella)": "深度宏基因组测序揭示南极毛皮海豹（Arctocephalus gazella）肠道微生物组的功能适应与致病风险",
    "Viral genetic diversity and functional potential in polar and subarctic sea ice": "极地和亚北极海冰中的病毒遗传多样性与功能潜力",
    "Dimethylsulfoniopropionate metabolism shapes microbial ecology and physiological adaptation during the austral winter in Southern Ocean sea ice and seawater": "二甲基巯基丙酸内盐代谢塑造南大洋海冰和海水中南半球冬季的微生物生态与生理适应",
    "High sea ice algal primary production near marine-terminating glaciers linked to turbulence-driven nutrient fluxes across the ice–ocean interface": "入海冰川附近的高海冰藻类初级生产与冰—海界面湍流驱动的营养盐通量相关",
    "Unique microbes released by retreating glaciers are rarely propagated to coastal ecosystems": "退缩冰川释放的特有微生物很少向沿岸生态系统扩散",
    "Distinct Distribution Patterns of Dissolved and Particulate Trace Metals in Surface Waters of the Amundsen Sea: From Polynya to Open Waters": "阿蒙森海表层水中溶解态与颗粒态微量金属的独特分布：从冰间湖到开阔水域",
    "Unveiling Ross Sea eukaryotic diversity through environmental DNA metabarcoding": "利用环境 DNA 宏条形码揭示罗斯海真核生物多样性",
    "Microbial succession and hydrocarbon-degrading potential in Arctic sea ice exposed to dispersed crude oil and chemical dispersant": "暴露于分散原油和化学分散剂的北极海冰中微生物演替及烃降解潜力",
    "Arctic sea-ice ridges are biomass hotspots harboring diverse microbial communities": "北极海冰压力脊是孕育多样微生物群落的生物量热点",
    "Microbial Ecology of Rotten Sea Ice: Implications for Arctic Carbon Cycling with Global Warming": "腐朽海冰的微生物生态：全球变暖背景下对北极碳循环的启示",
    "Microbial and chemical signatures of melting sea-ice: export of bacteria, microeukaryotes, and molecules": "融化海冰的微生物与化学特征：细菌、微型真核生物和分子的输出",
}


# A small number of short or idiomatic fields need more context than a general
# translation service can infer. Keep these editorial overrides beside the
# title pass so subsequent refreshes reproduce the reviewed wording.
SOURCE_CONTENT_OVERRIDES_ZH = {
    "src:piedade-2024-antarctic-viral-seascape": {
        "study_type": "病毒富集组分与细胞组分配对的观察性宏基因组时间序列",
    },
    "src:queiroz-2026-arctic-giant-virus-isolates": {
        "study_type": "基于培养的巨型病毒分离与比较基因组学",
        "do_not_overcite": [
            "整个北极地区的丰度",
            "巨型病毒的完整宿主范围",
            "气候变化驱动的巨型病毒流行率变化",
        ],
    },
}


CLAIM_CONTENT_OVERRIDES_ZH = {
    "claim:028-fram-winter-reset": {
        "statement": "弗拉姆海峡四年时间序列支持“冬季重置”机制：冬季整体环境状态强烈制约次年春季藻华中出现的微型真核生物。",
        "scope": "一套高时间分辨率的海洋微型真核生物时间序列及其动力学网络模型。",
        "evidence_basis": "时间序列观测结合动力学网络与群落状态分析。",
        "locator": "结果与讨论：冬季重置",
        "confidence_note": "时间上的重复出现与模型分析共同支持冬季重置；光照只是综合冬季环境状态的一个组成部分。",
    },
    "claim:047-manganese-colimitation": {
        "statement": "在南大洋外海采样站，同时添加铁和锰所促进的浮游植物生长及主要营养盐消耗均强于仅添加铁。",
        "scope": "在极锋以南选定站点开展的短期、无痕量金属污染船载培养实验。",
        "evidence_basis": "设置铁添加、锰添加、铁锰联合添加及对照处理，并测量生物学与营养盐指标。",
        "locator": "结果：痕量金属添加响应",
        "confidence_note": "这些站点的实验直接支持铁—锰共同限制，但其空间普遍性尚未厘清。",
    },
    "claim:069-mpov-b-arctic-metagenomes": {
        "statement": "在所分析的 Tara 北极宏基因组中，MpoV-44T.B 样测序读段始终多于 MpoV-44T.A 样测序读段，这与营养盐充足条件下双重感染实验所见的竞争排序相反。",
        "scope": "2013 年 5—9 月在 Tara Oceans Polar Circle 七个站位采集的 14 个表层和深层叶绿素最大值层样本。",
        "evidence_basis": "使用 Kraken2 将环境宏基因组测序读段分类至两个分离株基因组，并进行配对的站位水平比较。",
        "locator": "结果 3.4；图 6",
        "confidence_note": "整个数据集中的相对测序读段信号在统计上保持一致，但结果依赖分类器特异性，且不能确定绝对病毒颗粒丰度。",
    },
    "claim:081-amundsen-iron-response-varies": {
        "statement": "五天铁添加实验在冰间湖内几乎未引起叶绿素响应，在外海引起较强响应，而海冰区的响应变异很大，表明阿蒙森海不同水文分区对铁的敏感性不同。",
        "scope": "4 个冰间湖站位，以及外海和海冰区各 5 个培养实验站位。",
        "evidence_basis": "比较船载铁添加实验第五天的叶绿素 a 与配对对照之比。",
        "locator": "结果与讨论 3.1；图 1d 和图 S2",
        "confidence_note": "叶绿素响应为直接测量结果，但实验未分别检验碳固定、物种更替及其他营养盐共同限制。",
    },
    "claim:091-melting-ice-exports-molecules": {
        "statement": "原始海冰特有的 128 个分子式中，有 10 个随后在融水中检出，为冰—水物质连通提供了化学指纹。",
        "scope": "持续 49 小时的弗拉姆海峡海冰融化微宇宙实验。",
        "evidence_basis": "使用 FT-ICR-MS 比较原始海冰、海水和融水中的分子式。",
        "locator": "结果 3.4：海冰融化的化学特征",
        "confidence_note": "分子式重叠支持物质转移，但无法唯一确定分子结构、生物可利用性或生态系统尺度通量。",
    },
    "claim:089-rotten-ice-retains-particulates": {
        "statement": "尽管溶解态物质已排出并在垂向趋于均一，腐化海冰的上层仍保留了颗粒有机碳、颗粒氮和胞外聚合物。",
        "scope": "7 月在乌特恰维克附近两块腐化浮冰上获得的垂向剖面。",
        "evidence_basis": "测量颗粒碳、颗粒氮、胞外聚合物、孔隙率及其垂向分布。",
        "locator": "讨论 4.1 与结论",
        "confidence_note": "样本浮冰中的滞留现象得到直接观测；浮冰解体后物质释放的规模与去向尚未测量。",
    },
}


# Longest entries are protected first.  The Chinese terms follow common usage
# in polar microbiology and oceanography rather than literal word substitution.
TERM_MAP = {
    "paired virus-enriched and cellular-fraction assemblies": "病毒富集组分与细胞组分的配对组装结果",
    "virus-enriched and cellular-fraction assemblies": "病毒富集组分与细胞组分组装结果",
    "cellular-fraction assemblies": "细胞组分组装结果",
    "virus-enriched": "病毒富集",
    "community knowledge co-production": "社区知识协同生产",
    "community knowledge": "社区知识",
    "microbial community assembly": "微生物群落构建",
    "bacterial community assembly": "细菌群落构建",
    "community assembly": "群落构建",
    "modular assembly": "模块化构建",
    "supercontinent assembly": "超大陆聚合",
    "reference genome assemblies": "参考基因组组装结果",
    "reference assemblies": "参考基因组组装结果",
    "genome assembly": "基因组组装",
    "metagenomic assembly": "宏基因组组装",
    "co-assembled": "共组装",
    "co-assembly": "共组装",
    "assembly recovery": "组装恢复率",
    "metagenome-assembled genome": "宏基因组组装基因组",
    "metagenome-assembled genomes": "宏基因组组装基因组",
    "viral operational taxonomic units": "病毒操作分类单元",
    "viral operational taxonomic unit": "病毒操作分类单元",
    "operational taxonomic units": "操作分类单元",
    "operational taxonomic unit": "操作分类单元",
    "single-amplified genomes": "单细胞扩增基因组",
    "single-amplified genome": "单细胞扩增基因组",
    "virus-enriched fraction": "病毒富集组分",
    "virus-enriched and cellular fractions": "病毒富集组分和细胞组分",
    "cellular-size fraction": "细胞粒级组分",
    "cellular fraction": "细胞组分",
    "viral fraction": "病毒组分",
    "size fractions": "粒级组分",
    "size fraction": "粒级组分",
    "size-fractionated": "分粒级",
    "deep chlorophyll maximum": "深层叶绿素最大层",
    "high-rank diversity": "高阶分类多样性",
    "host and bloom succession": "宿主与藻华演替",
    "active infection": "活跃感染",
    "productive-season windows": "高生产力季节时段",
    "productive season": "高生产力季节",
    "seasonal abundance": "季节丰度",
    "relative abundance": "相对丰度",
    "taxonomic richness": "分类单元丰富度",
    "species richness": "物种丰富度",
    "viral seascape": "病毒群落图景",
    "microbial communities": "微生物群落",
    "microbial community": "微生物群落",
    "bacterial communities": "细菌群落",
    "bacterial community": "细菌群落",
    "viral communities": "病毒群落",
    "viral community": "病毒群落",
    "phytoplankton communities": "浮游植物群落",
    "phytoplankton community": "浮游植物群落",
    "eukaryotic communities": "真核生物群落",
    "eukaryotic community": "真核生物群落",
    "community composition": "群落组成",
    "community structure": "群落结构",
    "community dynamics": "群落动态",
    "communities": "群落",
    "community": "群落",
    "assemblages": "群集",
    "assemblage": "群集",
    "abundance": "丰度",
    "richness": "丰富度",
    "seasonal blooms": "季节性藻华",
    "blooms": "藻华",
    "bloom": "藻华",
    "succession": "演替",
    "ecological guilds": "生态功能群",
    "microbial guilds": "微生物功能群",
    "guilds": "功能群",
    "guild": "功能群",
    "picoplankton": "微微型浮游生物",
    "picoeukaryotes": "微微型真核生物",
    "microeukaryotic": "微型真核生物",
    "microeukaryotes": "微型真核生物",
    "microeukaryote": "微型真核生物",
    "water-mass-specific": "水团特异性",
    "water mass specific": "水团特异性",
    "water masses": "水团",
    "water mass": "水团",
    "upper-ocean stratification": "上层海洋层化",
    "vertical mixing": "垂向混合",
    "nutrient drawdown": "营养盐消耗",
    "nutrient fluxes": "营养盐通量",
    "nutrient flux": "营养盐通量",
    "nutrient supply": "营养盐供应",
    "nutrient availability": "营养盐可用性",
    "trace metals": "微量金属",
    "trace metal": "微量金属",
    "regime shift": "生态格局转变",
    "mean-state bias": "平均态偏差",
    "biogenic particles": "生源颗粒",
    "biogenic particle": "生源颗粒",
    "particle settling fluxes": "颗粒沉降通量",
    "particle settling flux": "颗粒沉降通量",
    "marine-terminating glaciers": "入海冰川",
    "marine-terminating glacier": "入海冰川",
    "environmental DNA metabarcoding": "环境 DNA 宏条形码分析",
    "metabarcoding": "宏条形码分析",
    "long-read": "长读长",
    "primary-production assay": "初级生产力测定",
    "mesocosm experiment": "中尺度围隔实验",
    "Southern Annular Mode": "南半球环状模（SAM）",
    "Southern Ocean": "南大洋",
    "Central Arctic Ocean": "中央北冰洋",
    "Arctic Ocean": "北冰洋",
    "West Antarctic Peninsula": "南极半岛西部",
    "Antarctic Peninsula": "南极半岛",
    "East Antarctic Ice Sheet": "东南极冰盖",
    "West Antarctic Ice Sheet": "西南极冰盖",
    "West Spitsbergen Current": "西斯匹次卑尔根海流",
    "East Greenland Current": "东格陵兰海流",
    "Antarctic Circumpolar Current": "南极绕极流",
    "Atlantic Meridional Overturning Circulation": "大西洋经向翻转环流",
    "North Atlantic Current": "北大西洋流",
    "Pacific-origin water": "太平洋源水",
    "Atlantic-origin water": "大西洋源水",
    "glacial forelands": "冰川前缘地",
    "glacial foreland": "冰川前缘地",
    "ice-shelf cavity": "冰架下空腔",
    "ice shelf cavity": "冰架下空腔",
    "ice shelves": "冰架",
    "ice shelf": "冰架",
    "sea-ice": "海冰",
    "sea ice": "海冰",
    "brine channels": "卤水通道",
    "melt ponds": "融池",
    "ice algae": "冰藻",
    "subglacial": "冰下",
    "permafrost active layer": "多年冻土活动层",
    "active layer": "活动层",
    "permafrost": "多年冻土",
    "shotgun metagenomics": "鸟枪法宏基因组测序",
    "viral metagenomics": "病毒宏基因组学",
    "metatranscriptomics": "宏转录组学",
    "metaproteomics": "宏蛋白质组学",
    "metagenomics": "宏基因组学",
    "metagenomic": "宏基因组",
    "microbiomes": "微生物组",
    "microbiome": "微生物组",
    "viromes": "病毒组",
    "virome": "病毒组",
    "bacteriophages": "噬菌体",
    "bacteriophage": "噬菌体",
    "prokaryotes": "原核生物",
    "prokaryotic": "原核生物",
    "eukaryotes": "真核生物",
    "eukaryotic": "真核生物",
    "archaea": "古菌",
    "bacteria": "细菌",
    "viruses": "病毒",
    "virus": "病毒",
    "flow cytometry": "流式细胞术",
    "amplicon sequencing": "扩增子测序",
    "chlorophyll a": "叶绿素 a",
    "dissolved organic carbon": "溶解有机碳",
    "particulate organic carbon": "颗粒有机碳",
    "dissolved inorganic carbon": "溶解无机碳",
    "dissolved inorganic nutrients": "溶解无机营养盐",
    "primary production": "初级生产",
    "carbon fixation": "碳固定",
    "nitrogen fixation": "固氮作用",
    "denitrification": "反硝化作用",
    "nitrification": "硝化作用",
    "chemoautotrophy": "化能自养",
    "viral lysis": "病毒裂解",
    "lysogeny": "溶原状态",
    "host prediction": "宿主预测",
    "host links": "宿主关联",
    "co-occurrence": "共现关系",
    "assembly": "组装",
    "assemblies": "组装结果",
    "catalogues": "目录",
    "catalogue": "目录",
    "polynyas": "冰间湖",
    "polynya": "冰间湖",
    "plastisphere": "塑料际",
    "holobiont": "共生整体",
    "primary productivity": "初级生产力",
    "productivity": "生产力",
    "Fram Strait": "弗拉姆海峡",
    "Bering Strait": "白令海峡",
    "Chukchi Sea": "楚科奇海",
    "Beaufort Sea": "波弗特海",
    "Barents Sea": "巴伦支海",
    "Weddell Sea": "威德尔海",
    "Ross Sea": "罗斯海",
    "Amundsen Sea": "阿蒙森海",
}


TERM_MAP.update({
    "South China Sea": "南海", "cold seep": "冷泉", "cold seeps": "冷泉",
    "Haima": "海马", "sediment-water interface": "沉积物–水界面", "bottom-water interface": "底层水界面",
    "bottom water": "底层水", "water column": "水体", "porewater": "孔隙水",
    "anaerobic oxidation of methane": "厌氧甲烷氧化", "anaerobic methane oxidation": "厌氧甲烷氧化",
    "aerobic methane oxidation": "好氧甲烷氧化", "sulfate reduction": "硫酸盐还原",
    "sulfate-methane transition": "硫酸盐–甲烷转换带", "methanotrophy": "甲烷氧化",
    "methanotrophs": "甲烷氧化微生物", "methanogenesis": "产甲烷作用",
    "syntrophy": "互营", "quorum sensing": "群体感应", "reductive dehalogenation": "还原脱卤",
    "gas hydrate": "天然气水合物", "authigenic carbonates": "自生碳酸盐",
    "microeukaryotes": "微型真核生物", "free-living": "游离型", "particle-attached": "颗粒附着型",
    "chemosynthetic": "化能合成", "methylmercury": "甲基汞",
})

def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def source_payload(source: dict) -> dict:
    profile = source["study_profile"]
    return {
        "title": source["title"],
        "study_type": source["study_type"],
        "study_profile": {
            "spatial_scope": profile["spatial_scope"],
            "temporal_scope": profile["temporal_scope"],
            "sample_design": profile["sample_design"],
            "measured_or_derived": profile["measured_or_derived"],
        },
        "key_findings": source["key_findings"],
        "limitations": source["limitations"],
        "cite_for": source["cite_for"],
        "do_not_overcite": source["do_not_overcite"],
        "curation_basis": source["curation"]["basis"],
    }


def claim_payload(claim: dict) -> dict:
    return {
        "statement": claim["statement"],
        "scope": claim["scope"],
        "evidence_basis": claim["evidence_basis"],
        "locator": claim["locator"],
        "confidence_note": claim["confidence_note"],
    }


def concept_payload(concept: dict) -> dict:
    return {"label": concept["label"], "description": concept["description"]}


def flatten(value, path=()):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from flatten(item, path + (index,))
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, path + (key,))


def set_path(target, path, value):
    current = target
    for part in path[:-1]:
        current = current[part]
    current[path[-1]] = value


def protect_terms(text: str) -> tuple[str, dict[str, str]]:
    protected = text
    replacements: dict[str, str] = {}
    terms = sorted(TERM_MAP.items(), key=lambda item: len(item[0]), reverse=True)
    for index, (english, chinese) in enumerate(terms):
        token = f"ZXQ{index:06d}QXZ"
        pattern = re.compile(r"(?<![A-Za-z])" + re.escape(english) + r"(?![A-Za-z])", re.IGNORECASE)
        if pattern.search(protected):
            protected = pattern.sub(token, protected)
            replacements[token] = chinese
    return protected, replacements


def polish(text: str) -> str:
    protected_phrases = {
        "社区知识": "ZXQ900001QXZ",
        "社区参与": "ZXQ900002QXZ",
        "社区优先": "ZXQ900003QXZ",
    }
    for phrase, token in protected_phrases.items():
        text = text.replace(phrase, token)
    fixes = (
        ("大会产生", "组装获得"), ("大会生成", "组装获得"), ("大会", "组装"),
        ("组件产生", "组装获得"), ("组件生成", "组装获得"),
        ("组分组件", "组分组装结果"), ("参考组件", "参考基因组组装结果"),
        ("所使用的组件恢复", "所采用的组装恢复率"),
        ("冰川前陆", "冰川前缘地"), ("元基因组", "宏基因组"),
        ("操作分类单位", "操作分类单元"), ("病毒操作分类单位", "病毒操作分类单元"),
        ("南极周极流", "南极绕极流"), ("南极环流", "南极绕极流"),
        ("有机体", "生物"), ("古细菌", "古菌"), ("活动性感染", "活跃感染"),
        ("大小分数", "粒级组分"), ("季节性丰富", "季节丰度"),
        ("开花演替", "藻华演替"), ("季节性水华", "季节性藻华"),
        ("社区", "群落"), ("群落复发", "群落复现"),
        ("群落继承", "群落演替"), ("群落集会", "群落构建"), ("群落组装", "群落构建"),
        ("细胞分数", "细胞粒级组分"), ("病毒分数", "病毒组分"),
        ("元条形码", "宏条形码分析"), ("中宇宙", "中尺度围隔实验"),
        ("南方冬季", "南半球冬季"), ("海洋终止冰川", "入海冰川"),
        ("体制转变", "生态格局转变"), ("制度转变", "生态格局转变"),
        ("海冰政权", "海冰格局"), ("海冰制度", "海冰格局"),
        ("营养通量", "营养盐通量"), ("天文台", "观测站"),
        ("极地熊", "北极熊"), ("颠覆性变化", "翻转环流变化"),
        ("核细胞病毒目", "Nucleocytoviricota 各目"),
        ("核细胞病毒门", "Nucleocytoviricota 门"), ("核细胞病毒", "Nucleocytoviricota"),
        ("横噬菌体", "crAss-like 噬菌体"), ("波林顿样", "Polinton 样"),
        ("尾虫", "丝足虫类"), ("海洋原生藻菌", "海洋异养型不等鞭毛类群（MAST）"),
        ("弹匣", "MAG"), ("弹夹", "MAG"), ("显着", "显著"),
        ("中高品质", "中高质量"), ("高级多样性", "高阶分类多样性"),
        ("宿主链接", "宿主关联"), ("巨噬细胞", "crAss-like 噬菌体"),
        ("南极核病毒", "南极 Nucleocytoviricota"),
        ("生产季节窗口", "高生产力季节时段"), ("生产季节", "高生产力季节"),
        ("元转录组", "宏转录组"), ("病毒片段读数", "病毒组分测序读段"),
        ("主机独占性", "宿主专一性"), ("主机链接", "宿主关联"),
        ("病毒——主机", "病毒—宿主"), ("主机", "宿主"),
        ("长读程序集", "长读长组装结果"), ("参考程序集", "参考基因组组装结果"),
        ("程序集", "组装结果"), ("装配", "组装"),
        ("宏基因组读取", "宏基因组测序读段"), ("读取招募", "测序读段招募"),
        ("读取映射", "测序读段比对"), ("读取图谱", "测序读段比对率"),
        ("HiFi 读取", "HiFi 测序读段"), ("Illumina 读取", "Illumina 测序读段"),
        ("驱动程序", "驱动者"), ("邻近链接", "邻近连接信息"),
        ("古 ASV", "古菌 ASV"), ("代谢行会", "代谢功能群"),
        ("政权过渡", "格局转变"), ("搁置反硝化作用预算", "陆架反硝化预算"),
        ("无花果。", "图"), ("代表一个人", "仅代表一个个体"),
        ("放线蕨直系同源物", "辐鳍鱼纲直系同源基因"),
        ("通过作图、k-mer", "通过序列比对、k-mer"),
        ("测序读段图谱超过", "测序读段比对率超过"),
        ("通用实验宿主确认", "普遍的实验宿主验证"),
        ("巨-病毒", "巨型病毒"),
        ("巨蛋白-病毒", "巨型病毒"), ("大量新颖性", "高度新颖性"),
        ("SAG分类法", "SAG 分类鉴定"), ("MAG分类法", "MAG 分类鉴定"),
        ("平均核苷酸同一性", "平均核苷酸一致性"),
        ("行会结构", "功能群结构"), ("公会", "功能群"),
        ("直接清洁进入冰下湖时获得的样品", "通过洁净钻探直接进入冰下湖后获得的样品"),
        ("澳大利亚夏季", "南半球夏季"), ("澳大利亚春季", "南半球春季"),
        ("澳大利亚冬季", "南半球冬季"), ("澳大利亚季节", "南半球季节"),
        ("南方-夏季", "南半球夏季"), ("南方夏季", "南半球夏季"),
        ("加工速率", "过程速率"), ("环境协会", "环境关联"),
        ("古环境协会", "古环境关联"), ("冰流协会", "冰流关联"),
        ("代理协会", "代用指标关联"), ("冰川融化协会", "冰川融水关联"),
        ("协会网络", "关联网络"),
        ("养分利用率", "营养盐可用性"), ("开花时间", "藻华时间"),
        ("开花区", "藻华面积"), ("春季开花", "春季藻华"),
        ("熔体贡献", "融化贡献"), ("地区特有现象", "区域特有性"),
        ("在观察到的条件下，熔体变暗占总表面熔化量的 2.4%。", "在观测条件下，藻华导致的表面变暗对地表总融化量的贡献最高达 2.4%。"),
        ("群落以绿藻纲、三线藻纲和钩线藻纲为主；钩线虫变异表明存在大量未充分表征的区域多样性。", "群落以绿藻纲（Chlorophyceae）、Trebouxiophyceae 和 Ancylonema 为主；Ancylonema 的变异表明该地区仍存在大量未被充分表征的多样性。"),
        ("高夫的人口患病率", "高夫岛种群中的感染率"),
        ("人群患病率", "种群感染率"), ("未解决内部不一致", "尚未厘清内部不一致"),
        ("两项调查均以夏末为样本，因此季节性演替和冬季群落仍未解决。", "两项调查均在夏末采样，因此尚不能解析季节演替及冬季群落。"),
        ("年份之间的不平等站点", "两年间采样站数量不一致"),
        ("映射读数", "比对测序读段"),
        ("微观世界", "微宇宙实验"), ("海冰熔炼缩影", "海冰融化微宇宙实验"),
        ("短海冰熔体微宇宙实验", "短期海冰融化微宇宙实验"),
        ("海冰熔体供应铁", "海冰融水输入铁"), ("海冰熔体的归因", "海冰融水来源归因"),
        ("熔体分数", "融化比例"), ("布卢姆变暗", "藻华致暗"),
        ("掠过", "摄食"), ("当代邮轮调查", "当代科考航次调查"),
        ("船上孵化", "船载培养实验"), ("清洁船载培养实验", "无痕量金属污染船载培养实验"),
        ("SCALE 巡航", "SCALE 科考航次"), ("南极环球航行收藏", "南极绕极航行采样集"),
        ("开放式流层薄冰", "开放漂流区的饼状冰"),
        ("95% ANI/85% 比对分数", "95% ANI/85% 比对覆盖比例"),
        ("基于序列的分类法", "基于序列的分类鉴定"),
        ("相对读取信号", "相对测序读段信号"), ("样读数", "样测序读段"),
        ("Illumina DNA 和 RNA 读数", "Illumina DNA 和 RNA 测序读段"),
        ("菌株特异性读数对", "菌株特异性测序读段由分类器对"),
        ("底栖微生物垫", "底栖微生物席"), ("湖垫", "湖泊微生物席"),
        ("17 个垫子", "17 个微生物席"), ("垫子之间", "微生物席之间"),
        ("一张垫子", "一处微生物席"), ("极地垫轮廓", "极地微生物席模式"),
        ("极性微生物垫", "极地微生物席"),
        ("这些垫子", "这些微生物席"), ("湖泊微生物垫", "湖泊微生物席"),
        ("澳大利亚夏末", "南半球夏末"), ("同一性", "一致性"),
        ("双极", "两极"), ("Giant-病毒", "巨型病毒"),
        ("极性病毒", "极地病毒"), ("极性相关基因", "极地相关基因"),
        ("非极性海绵", "非极地海绵"), ("极性限制", "极地限定"),
        ("完全的极性分布", "极地限定分布"), ("极性分布", "极地分布"),
        ("仅出现极性", "仅在极地出现"), ("环极性颜料合成", "环极诊断色素综合分析"),
        ("每个极性相关基因", "每个极地相关基因"), ("极性基因组", "极地相关基因组"),
        ("各类船用病毒", "各类海洋病毒"), ("唯一的司机", "唯一的驱动因素"),
        ("人口特有现象", "种群特有性"), ("人口", "种群"),
        ("签名人群", "特征种群"), ("居民微生物组", "常驻微生物组"),
        ("常住种群", "常驻种群"), ("季节性波动的种群", "季节波动种群"),
        ("整个北极地区的制服更换", "整个北极范围内一致的群落替代"),
        ("货架", "大陆架"), ("省份", "分区"), ("放牧", "摄食"),
        ("气海碳汇", "海气碳汇"), ("固定植物", "定鞭藻"),
        ("附着植物", "定鞭藻"), ("隐生植物", "隐藻"), ("隐植物", "隐藻"),
        ("疣微生物", "疣微菌门"), ("恢复的拟杆菌和疣微菌门基因组", "重建获得的拟杆菌门和疣微菌门基因组"),
        ("碳出口", "碳输出"), ("潜在的碳输出影响", "对碳输出的潜在影响"),
        ("该地区是一个巨大的大气净碳汇", "该区域是显著的净大气碳汇"),
        ("微生物回收", "微生物再循环"), ("固定碳到达深度", "固定碳输送至深层"),
        ("不同的出口范围和方法", "不同的碳输出参考深度与方法"),
        ("审查规模范围", "综述尺度的估计范围"), ("南大洋碳输出管制", "南大洋碳输出的控制因素"),
        ("审查指出", "综述指出"), ("该审查", "该综述"),
        ("区域审查综合", "区域综述整合"), ("审查摘要", "综述摘要"),
        ("审查结论", "综述结论"), ("审查雷达", "综述整合雷达"),
        ("评论文本", "综述文本"), ("评论材料", "综述材料"),
        ("评论摘要", "综述摘要"), ("开放获取评论", "开放获取综述"),
        ("海洋地质学和构造学评论", "海洋地质与构造综述"),
        ("该评论", "该综述"), ("评论：", "综述："),
        ("易于理解的全文", "可获取的全文"), ("易于理解的出版商文本", "可获取的出版商文本"),
        ("易于理解的综述文本", "可获取的综述文本"),
        ("摇滚时代", "岩石年龄"), ("超级大陆", "超大陆"),
        ("太古代寒武纪", "太古代至寒武纪"), ("地球年代学", "地质年代学"),
        ("稀有的沿海露头", "稀少的沿海露头"),
        ("均匀的东南南极地壳", "均一的东南极地壳"),
        ("最近的矿物学和地质年代学限制", "最新矿物学与地质年代学约束"),
        ("每个冰雪覆盖区域下方的直接地质学", "每个冰雪覆盖区下方的直接地质证据"),
        ("瓶子孵化", "瓶中培养"), ("CAN SINE 和 LINE 签名", "CAN SINE 与 LINE 特征"),
        ("横截面", "横断面"), ("在架下", "在冰架下"), ("冰下洞穴", "冰架下空腔"),
        ("活动信号", "活性信号"), ("溶源生活方式", "溶原生活史"),
        ("每个回收的病毒", "每个重建获得的病毒"),
        ("易于理解的出版商全文", "可获取的出版商全文"),
        ("可访问的", "可获取的"), ("摘要且", "摘要及"),
        ("探险", "科考"), ("无法解决", "无法解析"), ("仍未解决", "尚未厘清"),
        ("案例研究解决了", "案例研究解析了"),
        ("集会制度", "群落构建格局"), ("永久制度", "永久性格局"),
        ("输出制度", "输出格局"), ("政权转变", "格局转变"),
        ("低范围状态", "低面积格局"),
        ("数据受限的海洋生物地球化学产品", "受观测数据约束的海洋生物地球化学产品"),
        ("水华绘图", "藻华范围制图"), ("无需咨询初步研究", "未查阅原始研究"),
        ("特别是当审查涉及更广泛的组合时微生物底栖生物", "综述所讨论的更广泛底栖生物群集中的微生物底栖类群"),
        ("沿海通量与近海南大洋输出格局不同", "沿岸通量不同于南大洋外海输出格局"),
        ("该时机支持耦合的格局转变", "这一时间对应关系支持相互耦合的格局转变"),
        ("架子回收", "陆架再循环"), ("常量营养素", "宏量营养盐"),
        ("近海水域的生长和宏量营养盐的减少", "外海水域的浮游植物生长和宏量营养盐消耗"),
        ("未来固定碳汇", "固定不变的未来碳汇"),
        ("微观范围", "微宇宙实验范围"), ("giant-病毒", "巨型病毒"),
        ("Mercer 冰下 Lake", "默瑟冰下湖"), ("扩增和排序", "扩增和测序"),
        ("机载磁图案", "机载航磁图"), ("再加工", "改造"),
        ("网格观测产品", "网格化观测产品"), ("生态生活方式", "生态策略"),
        ("冰层密集的水域", "海冰密集覆盖水域"),
        ("大西洋的流入和冰层的减少", "大西洋水输入和海冰减少"),
        ("大西洋的流入和冰的减少", "大西洋水输入和海冰减少"),
        ("细菌状况", "细菌群落格局"), ("实验孤立原因", "实验上单独验证的原因"),
        ("栖息地宽度", "生境广度"),
        ("38 种生境通才、111 种专家", "38 个生境广适种、111 个生境专性种"),
        ("固定与隔离的状态", "特有性与隔离状态"),
        ("解决了不同的早期和晚期生长部分", "区分出不同的早期与晚期生长组分"),
        ("分类单元解决的早期和晚期生长", "分类单元分辨的早期与晚期生长"),
        ("大量非增长多样性部分", "大量未检测到生长的多样性组分"),
        ("水文地理状况", "水文分区"),
        ("仅回收了两块易碎的腐烂絮凝物，并且一块尝试的絮凝物解体，限制了复制和标准化。", "仅成功采集了两块脆弱的腐化浮冰，另一次浮冰采样过程中样品解体，因此重复性和标准化程度有限。"),
        ("架子、斜坡、盆地、山脊、窗台和通道", "大陆架、陆坡、海盆、海岭、海槛和通道"),
        ("结构化摘要和易于理解的支持文章摘要", "结构化摘要及可获取的文章补充摘要"),
        ("结构化抽象且易于理解的纸质文本", "结构化摘要及可获取的论文正文"),
        ("数据受限的底栖氮循环建模研究", "受观测数据约束的底栖氮循环模拟研究"),
        ("融水池", "融池"), ("2026 年发布的当代隔离调查", "发表于 2026 年的当代分离株调查"),
        ("成功隔离", "成功分离"),
        ("隔离表明了收集的可行性，但不表明区域丰富度或生态优势。", "分离培养证实了病毒活性，但不能代表其区域丰富度或生态优势。"),
        ("现有参考文献的相似度", "现有参考基因组的相似度"),
        ("南极洲和瑞士沿海地区", "南极和瑞士冰川前缘地"),
        ("候选冷/共生功能", "候选冷适应与共生功能"),
        ("未来亚特兰化结果", "未来大西洋化情景下的结果"),
        ("排他性估计", "专一性估计"), ("高度微观多样性", "高度微多样性"),
        ("卫星海洋颜色", "卫星海色遥感产品"), ("能源景观", "能量景观"),
        ("对预期的亚特兰化具有更大的适应性", "面对预期的大西洋化具有更强恢复力"),
        ("操作性实验", "操纵实验"),
        ("短读映射", "短读长序列比对"), ("冰块预测", "冰盖变化预测"),
        ("PacBio HiFi 读数", "PacBio HiFi 测序读段"),
        ("两条病毒", "两株病毒"), ("微胞菌菌株", "Micromonas polaris 株系"),
        ("批量海冰宏基因组学", "常规海冰宏基因组学"),
        ("批量 0.2 微米过滤器宏基因组", "0.2 µm 滤膜常规宏基因组"),
        ("五天的叶绿素反应并不能隔离所有共同限制的营养物质、物种转变或长期生态系统反应。", "五天叶绿素响应实验无法分别检验所有共同限制营养盐、物种更替或长期生态系统响应。"),
        ("阶段解析结果", "溶解态—颗粒态分级结果"),
        ("上层冰上", "海冰上层"), ("既成为管道又成为暂时的储存库", "既充当输送通道，也构成暂时储库"),
        ("氨氧化亚硝化菌宿主", "氨氧化古菌“候选”Nitrosopumilus 宿主"),
        ("公共加入", "公共数据登录号"), ("引线", "开阔水道"),
        ("全局测序读段招募", "全球数据集测序读段招募"),
        ("存放的原始读数", "已归档的原始测序读段"),
        ("映射和 BUSCO", "序列比对和 BUSCO"),
        ("537 个分类 vOTU", "537 个已分类的 vOTU"),
        ("尾号为噬菌体的订单。", "有尾噬菌体的一个分类目。"),
        ("原先被视为病毒的培养物", "原先被视为单一病毒的培养物"),
        ("之前被视为病毒的培养物", "原先被视为单一病毒的培养物"),
        ("在单次感染中，MpoV-44T.A 可以更快地裂解共享的北极微胞菌宿主；在等粒子双重感染中，MpoV-44T.B基因组产量下降至其单次感染产量的18正负8%。", "在单独感染中，MpoV-44T.A 对共同的极地微单胞藻（Micromonas polaris）宿主裂解更快；在等病毒颗粒数的双重感染中，MpoV-44T.B 的基因组产量降至单独感染时的 18 ± 8%。"),
        ("尽管实验室竞争较弱，但在分析的北极塔拉宏基因组中，MpoV-44T.B 样测序读段明显比 MpoV-44T.A 样测序读段丰富。", "尽管 MpoV-44T.B 在实验室竞争中较弱，但在所分析的 Tara 北极宏基因组中，MpoV-44T.B 样测序读段显著多于 MpoV-44T.A 样测序读段。"),
        ("对比北极小单胞菌的感染和双重竞争动态", "比较两株病毒感染极地微单胞藻时的动力学与双重感染竞争"),
        ("所有北极天然浮游植物的竞争等级病毒", "所有北极天然浮游植物—病毒系统中的竞争排序"),
        ("结构化摘要和可获取的支持文章摘要", "结构化摘要及可获取的文章补充摘要"),
    )
    for before, after in fixes:
        text = text.replace(before, after)
    text = re.sub(r"长读(?!长)", "长读长", text)
    text = re.sub(r"(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])", "", text)
    text = re.sub(r"\s+([，。；：！？、）])", r"\1", text)
    text = re.sub(r"（\s+", "（", text)
    for phrase, token in protected_phrases.items():
        text = text.replace(token, phrase)
    return text.strip()


def normalize_translation(value):
    if isinstance(value, str):
        return polish(value)
    if isinstance(value, list):
        return [normalize_translation(item) for item in value]
    if isinstance(value, dict):
        return {key: normalize_translation(item) for key, item in value.items()}
    return value


def request_translation(text: str, attempts: int = 5) -> str:
    encoded = urllib.parse.urlencode({
        "client": "dict-chrome-ex", "sl": "en", "tl": "zh-CN", "dt": "t", "q": text,
    }).encode()
    for attempt in range(attempts):
        last_error = None
        for url in TRANSLATE_URLS:
            request = urllib.request.Request(
                url,
                data=encoded,
                headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Mozilla/5.0"},
            )
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    payload = json.load(response)
                return "".join(part[0] for part in payload[0])
            except Exception as exc:
                last_error = exc
        if attempt + 1 == attempts and last_error:
            raise last_error
        time.sleep(2.5 * (attempt + 1))
    raise RuntimeError("translation request failed")


def translate_strings(strings: list[str], cache: dict[str, str]) -> list[str]:
    output: list[str] = [""] * len(strings)
    pending: list[tuple[int, str, dict[str, str]]] = []
    for index, text in enumerate(strings):
        if text in cache:
            output[index] = cache[text]
            continue
        protected, replacements = protect_terms(text)
        pending.append((index, protected, replacements))

    # Keep requests short enough for the public endpoint while amortizing latency.
    cursor = 0
    while cursor < len(pending):
        batch: list[tuple[int, str, dict[str, str]]] = []
        char_count = 0
        while cursor < len(pending):
            candidate = pending[cursor]
            next_size = char_count + len(candidate[1]) + len(SPLITTER) + 2
            if batch and next_size > 5200:
                break
            batch.append(candidate)
            char_count = next_size
            cursor += 1
        joined = f"\n{SPLITTER}\n".join(item[1] for item in batch)
        translated = request_translation(joined)
        parts = translated.split(SPLITTER)
        if len(parts) != len(batch):
            # Fall back to individual requests when a provider alters a separator.
            parts = [request_translation(item[1]) for item in batch]
        for (index, _protected, replacements), part in zip(batch, parts):
            value = part.strip()
            for token, chinese in replacements.items():
                value = value.replace(token, chinese)
            value = polish(value)
            output[index] = value
            cache[strings[index]] = value
        time.sleep(0.12)
    return output


def translate_payload(payload: dict, cache: dict[str, str]) -> dict:
    result = json.loads(json.dumps(payload, ensure_ascii=False))
    paths_and_strings = list(flatten(payload))
    translated = translate_strings([value for _, value in paths_and_strings], cache)
    for (path, _), value in zip(paths_and_strings, translated):
        set_path(result, path, value)
    return result


def status(translations: dict, sources: list[dict], claims: list[dict], concepts: list[dict]):
    groups = {
        "sources": (sources, source_payload),
        "claims": (claims, claim_payload),
        "concepts": (concepts, concept_payload),
    }
    missing = []
    stale = []
    for group, (records, payload_for) in groups.items():
        existing = translations.get(group, {})
        for record in records:
            record_id = record["id"]
            entry = existing.get(record_id)
            if not entry:
                missing.append(f"{group}:{record_id}")
            elif entry.get("_source_hash") != digest(payload_for(record)):
                stale.append(f"{group}:{record_id}")
    return missing, stale


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="translate missing or changed records")
    parser.add_argument("--force", action="store_true", help="regenerate all translated records")
    parser.add_argument(
        "--group", choices=("all", "concepts", "sources", "claims"), default="all",
        help="limit generation to one translation group",
    )
    args = parser.parse_args()

    sources = load_json(DATA / "sources.json")
    claims = load_json(DATA / "claims.json")
    concepts = load_json(DATA / "concepts.json")
    if OUTPUT.exists():
        translations = load_json(OUTPUT)
    else:
        translations = {"sources": {}, "claims": {}, "concepts": {}}

    translations["schema_version"] = "1.0"
    translations["language"] = "zh-CN"
    translations["source_language"] = "en"
    ui = {"en": UI_EN, "zh-CN": UI_ZH}
    ui_stale = translations.get("ui") != ui
    translations["ui"] = ui
    translations["labels"] = LABELS_ZH
    translations.setdefault("sources", {})
    translations.setdefault("claims", {})
    translations.setdefault("concepts", {})

    missing, stale = status(translations, sources, claims, concepts)
    if not args.generate:
        print(f"Chinese translation coverage: {len(missing)} missing, {len(stale)} stale.")
        if missing:
            print("Missing: " + ", ".join(missing[:12]) + ("…" if len(missing) > 12 else ""))
        if stale:
            print("Stale: " + ", ".join(stale[:12]) + ("…" if len(stale) > 12 else ""))
        if ui_stale:
            print("The bundled interface translations are stale; run make translations.")
        return 1 if missing or stale or ui_stale else 0

    cache: dict[str, str] = {}
    groups = (
        ("concepts", concepts, concept_payload),
        ("sources", sources, source_payload),
        ("claims", claims, claim_payload),
    )
    if args.group != "all":
        groups = tuple(group for group in groups if group[0] == args.group)
    total_changed = 0
    for group, records, payload_for in groups:
        pending_records = []
        all_strings = []
        for record in records:
            payload = payload_for(record)
            fingerprint = digest(payload)
            existing = translations[group].get(record["id"])
            if not args.force and existing and existing.get("_source_hash") == fingerprint:
                continue
            paths_and_strings = list(flatten(payload))
            pending_records.append((record["id"], payload, fingerprint, paths_and_strings, len(all_strings)))
            all_strings.extend(value for _, value in paths_and_strings)

        if not pending_records:
            continue
        print(f"Translating {len(pending_records)} {group} record(s)…", flush=True)
        translated_strings = translate_strings(all_strings, cache)
        for record_id, payload, fingerprint, paths_and_strings, offset in pending_records:
            translated = json.loads(json.dumps(payload, ensure_ascii=False))
            values = translated_strings[offset:offset + len(paths_and_strings)]
            for (path, _), value in zip(paths_and_strings, values):
                set_path(translated, path, value)
            translated["_source_hash"] = fingerprint
            translations[group][record_id] = translated
            total_changed += 1
        translations["generated_at"] = datetime.now(timezone.utc).isoformat()
        OUTPUT.write_text(json.dumps(translations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Translated {total_changed} changed record(s) in total.", flush=True)

    for group in ("concepts", "sources", "claims"):
        translations[group] = normalize_translation(translations[group])
    for concept_id, label in CONCEPT_LABEL_OVERRIDES_ZH.items():
        if concept_id in translations["concepts"]:
            translations["concepts"][concept_id]["label"] = label
    for source in sources:
        override = SOURCE_TITLE_OVERRIDES_ZH.get(source["title"])
        if override and source["id"] in translations["sources"]:
            translations["sources"][source["id"]]["title"] = override
    for source_id, fields in SOURCE_CONTENT_OVERRIDES_ZH.items():
        if source_id in translations["sources"]:
            translations["sources"][source_id].update(fields)
    for claim_id, fields in CLAIM_CONTENT_OVERRIDES_ZH.items():
        if claim_id in translations["claims"]:
            translations["claims"][claim_id].update(fields)

    # Editorial translations for the SCS release retain original published
    # bibliographic strings while providing readable Chinese evidence text.
    seep_overrides = ROOT / "config" / "cold_seep_zh.json"
    if seep_overrides.exists():
        for slug, fields in load_json(seep_overrides).items():
            source_id = "src:scs-" + slug
            claim_id = "claim:scs-" + slug
            if source_id in translations["sources"]:
                entry = translations["sources"][source_id]
                entry["title"] = fields["title"]
                entry["study_type"] = fields["type"]
                entry["study_profile"].update({"spatial_scope": fields["space"], "temporal_scope": fields["time"], "sample_design": fields["design"]})
                entry["key_findings"] = [fields["finding"]]
                entry["limitations"] = [fields["limit"]]
                entry["cite_for"] = [fields["type"] + "，适用范围以采样设计为准。", fields["finding"]]
                entry["do_not_overcite"] = ["不应将证据延伸为未经检验的因果机制、原位速率或更广区域的普遍结论。"]
                source = next(item for item in sources if item["id"] == source_id)
                access = source["curation"].get("access_level", "abstract")
                entry["curation_basis"] = "已独立核查 DOI 出版信息，证据位置见论断记录。核查材料：" + ("可访问的全文摘录与摘要。" if "full_text" in access else "公开摘要。")
                variable_file = ROOT / "config" / "cold_seep_variables_zh.json"
                if variable_file.exists():
                    variable_labels = load_json(variable_file)
                    entry["study_profile"]["measured_or_derived"] = [variable_labels.get(value, value) for value in source["study_profile"]["measured_or_derived"]]
            if claim_id in translations["claims"]:
                translations["claims"][claim_id].update({"statement": fields["finding"], "scope": fields["space"], "evidence_basis": fields["design"], "confidence_note": fields["limit"]})
    seep_concepts = ROOT / "config" / "cold_seep_concepts_zh.json"
    if seep_concepts.exists():
        for concept_id, (label, description) in load_json(seep_concepts).items():
            if concept_id in translations["concepts"]:
                translations["concepts"][concept_id].update({"label": label, "description": description})

    valid_source_ids = {record["id"] for record in sources}
    valid_claim_ids = {record["id"] for record in claims}
    valid_concept_ids = {record["id"] for record in concepts}
    for group, valid_ids in (("sources", valid_source_ids), ("claims", valid_claim_ids), ("concepts", valid_concept_ids)):
        translations[group] = {key: value for key, value in translations[group].items() if key in valid_ids}

    translations["generated_at"] = datetime.now(timezone.utc).isoformat()
    translations["translation_note"] = "Terminology-normalized Simplified-Chinese reading translation; English evidence records remain canonical."
    OUTPUT.write_text(json.dumps(translations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    missing, stale = status(translations, sources, claims, concepts)
    print(f"Chinese translation coverage: {len(missing)} missing, {len(stale)} stale; {total_changed} updated.")
    return 1 if missing or stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
