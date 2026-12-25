#!/usr/bin/env python3
"""Materialize explicit Arctic-voyage reviews; never promote search hits.

The default operation is a report-only, offline regeneration. --materialize
requires inspected packets and independently retrieved bibliographic metadata.
Existing source records are never overwritten. Public clones can regenerate
all reports without private abstract/full-text caches.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from citation_utils import bibliographic_date_parts
from export_cold_seep_references import one, reference
from update_global_cold_seep_candidates import load, publication, in_window
from update_zh_translations import source_payload, claim_payload, concept_payload, digest
from evidence_tiers import stamp_sources

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PACKET_PATH = ROOT / "config/arctic_voyage_reviewed.json"
CONTEXT_PATH = ROOT / "config/arctic_voyage_context.json"
NEW_CONCEPTS = [
    ("habitat:hydrothermal-plume", "Habitat", "Hydrothermal plume", "热液羽状体", "Water influenced by hydrothermal discharge; not automatically a methane-driven cold seep.", "受热液排放影响的水体，不等同于甲烷驱动冷泉。"),
    ("habitat:hydrothermal-biofilm", "Habitat", "Hydrothermal biofilm and vent substrate", "热液生物膜与喷口基底", "Biofilms and associated substrates at hydrothermal vents, distinct from cold-seep sediments.", "热液喷口生物膜及相关基底，区别于冷泉沉积物。"),
    ("method:microscopy", "Method", "Microscopy and cell imaging", "显微观察与细胞成像", "Study-specific optical or electron microscopy; morphology alone does not establish a metabolic pathway.", "文献特定的光学或电子显微分析；形态本身不能确定代谢途径。"),
    ("method:viability-staining", "Method", "Cell viability and respiratory staining", "细胞存活与呼吸染色", "Operational membrane-integrity or dye-reduction measurements; assay limitations remain source-specific.", "操作性膜完整或染料还原测量，具体局限以各研究为准。"),
]


def load_packets():
    """Keep dated editorial batches separate while reporting one DOI-unique set."""
    paths = [PACKET_PATH] + sorted((ROOT / 'config').glob('arctic_voyage_reviewed_*.json'))
    packets = []
    for path in paths:
        for packet in json.loads(path.read_text()):
            packets.append({**packet, '_packet_path': str(path.relative_to(ROOT))})
    if len({packet['doi'] for packet in packets}) != len(packets):
        raise SystemExit('Duplicate Arctic packet DOI across dated batches')
    return packets


def write(path, value):
    if path.name == 'global_cold_seep_reviewed.json':
        path.write_text('[\n' + ',\n'.join(json.dumps(item, ensure_ascii=False, separators=(',', ':')) for item in value) + '\n]\n', encoding='utf-8')
        return
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def expedition_ids(packet):
    return list(dict.fromkeys(packet.get("expedition_ids", []) + ([packet["expedition_id"]] if packet.get("expedition_id") else [])))


def polar_claims(packet):
    """One primary claim by default; independent findings keep their own evidence and locator."""
    stem = 'claim:av-' + packet['slug']
    items = [(stem, {**packet, 'design': packet.get('finding_basis', packet['design']),
                     'locator': packet.get('finding_locator', packet['locator'])})]
    for detail in packet.get('additional_claims', []):
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', detail['suffix']):
            raise ValueError('Invalid claim suffix in ' + packet['doi'])
        items.append((stem + '-' + detail['suffix'], detail))
    if len({cid for cid, _ in items}) != len(items):
        raise ValueError('Duplicate claim suffix in ' + packet['doi'])
    return items


def prepare_global(packets, context):
    path = ROOT / "config/global_cold_seep_reviewed.json"
    original = json.loads(path.read_text())
    existing = {packet['doi'] for packet in original}
    added = []
    for packet in packets:
        if not packet.get("global_seep") or packet['doi'] in existing:
            continue
        entry = {**{key: value for key, value in packet.items() if not key.startswith('_')}, "slug": "av-" + packet['slug'], "reviewed_at": packet.get('reviewed_at') or context['as_of'], "sites": ["arctic-seeps"],
            "variables": [[packet['design'][0], packet['design'][1]]], "processes": [packet['object'].split(':', 1)[1]] if packet['object'].startswith('process:') else []}
        entry['compartments'] = ['symbiosis' if item == 'host-associated' else item for item in packet['compartments']]
        entry['topics'] = ['symbioses' if item == 'symbiosis' else item for item in packet['topics']]
        if 'methanotrophs' in packet['slug'] or packet['slug'] == 'storfjord-foraminifer-feeding-test':
            entry['domains'] = ["Cold-seep eukaryotes", "Cold-seep biogeochemistry"]
        if packet['slug'] == 'langseth-fossil-seep-sponges':
            entry['domains'] = ["Cold-seep symbioses", "Cold-seep biogeochemistry"]
        original.append(entry)
        added.append(entry['doi'])
    write(path, original)
    print(f"Prepared {len(added)} new explicit international packets; no source promoted by this step.")


def materialize(packets, context, refresh_owned=False):
    sources, claims, concepts = (load(name + '.json', []) for name in ('sources', 'claims', 'concepts'))
    prior_reviews = {item['doi']: item for item in load('arctic_voyage_reviews.json', {'reviews': []})['reviews']}
    if refresh_owned:
        owned_sources = {'src:av-' + packet['slug'] for packet in packets if not packet.get('global_seep')}
        owned_claims = {cid for packet in packets if not packet.get('global_seep') for cid, _ in polar_claims(packet)}
        sources = [item for item in sources if item['id'] not in owned_sources]
        claims = [item for item in claims if item['id'] not in owned_claims]
    metadata = load('metadata.json', {'records': {}})
    overrides = json.loads((ROOT / 'config/arctic_voyage_metadata_overrides.json').read_text())
    for doi, fields in overrides.items():
        if doi in metadata['records']:
            metadata['records'][doi] = {**metadata['records'][doi], **fields}
    global_metadata = load('global_cold_seep_metadata.json', {'records': {}})
    global_metadata_changed = False
    for doi, fields in overrides.items():
        if doi in global_metadata['records'] and any(global_metadata['records'][doi].get(key) != value for key, value in fields.items()):
            global_metadata['records'][doi] = {**global_metadata['records'][doi], **fields}
            global_metadata_changed = True
    translations = load('i18n.zh-CN.json', {})
    known = {item['id'] for item in concepts}
    by_doi = {source['doi']: source for source in sources}
    claim_ids = {claim['id'] for claim in claims}
    definitions = {item['id']: item for item in context['expedition_definitions']}
    for packet in packets:
        if packet.get('expedition_label'):
            definitions[packet['expedition_id']] = {'id': packet['expedition_id'], 'label': packet['expedition_label'][0], 'zh': packet['expedition_label'][1], 'vessel': packet.get('vessel', '')}
    additions = list(NEW_CONCEPTS)
    for item in definitions.values():
        additions.append(('expedition:' + item['id'], 'Expedition', item['label'], item['zh'],
            'Documented sampling campaign or explicitly named multi-cruise program' + ('; vessel: ' + item['vessel'] if item.get('vessel') else '') + '. Not a claim of a Sanya departure.',
            '有文献依据的采样调查或明确具名的多航次计划' + ('；船舶：' + item['vessel'] if item.get('vessel') else '') + '。不代表从三亚出发。'))
    for cid, kind, label, zh, description, description_zh in additions:
        if cid in known:
            continue
        concept = {'id': cid, 'type': kind, 'label': label, 'description': description}
        concepts.append(concept)
        known.add(cid)
        translations['concepts'][cid] = {'label': zh, 'description': description_zh, '_source_hash': digest(concept_payload(concept))}
    reviews = []
    for packet in packets:
        doi = packet['doi']
        review_date = packet.get('reviewed_at') or prior_reviews.get(doi, {}).get('reviewed_at') or context['as_of']
        cache_path = ROOT / '.research-cache' / (re.sub('[^a-z0-9]+', '-', doi) + '.json')
        cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        record = cache.get('csl') or metadata['records'].get(doi)
        if record and doi in overrides:
            record = {**record, **overrides[doi]}
        if not record or not record.get('author') or not bibliographic_date_parts(record):
            raise SystemExit('Missing independently verified author/date metadata: ' + doi)
        if one(record.get('DOI', doi)).lower() != doi:
            raise SystemExit('DOI mismatch: ' + doi)
        if record.get('type') == 'posted-content' or re.match(r'^(RETRACTED|WITHDRAWN)', one(record.get('title')), re.I):
            raise SystemExit('Unresolved publication status: ' + doi)
        if record.get('update-to') or cache.get('record', {}).get('isRetracted') == 'Y':
            raise SystemExit('Publication update requires editorial inspection: ' + doi)
        supporting = cache.get('record', {}).get('abstractText') or record.get('abstract') or packet.get('evidence_url')
        if doi not in by_doi and not supporting:
            raise SystemExit('No inspected supporting material: ' + doi)
        sid = ('src:gcs-av-' if packet.get('global_seep') else 'src:av-') + packet['slug']
        url = packet.get('evidence_url') or ('https://europepmc.org/articles/' + cache['record']['pmcid'] if cache.get('record', {}).get('pmcid') else 'https://doi.org/' + doi)
        basis = 'Explicit Arctic-voyage evidence review; ' + ('only the listed full-text passages were inspected.' if 'full_text' in packet['access'] else 'findings limited to the inspected abstract.')
        basis_zh = '北极航次专题明确证据核查；' + ('仅核查所列全文段落。' if 'full_text' in packet['access'] else '发现限定于所核查摘要。')
        correction = packet.get('correction')
        if correction:
            if record.get('updated-by') and not any(row.get('DOI', '').lower() == correction['doi'] and row.get('type') == 'correction' for row in record['updated-by']):
                raise SystemExit('Inspected correction does not match the DOI status record: ' + doi)
            basis += ' ' + correction['note'][0]
            basis_zh += correction['note'][1]
        if doi not in by_doi:
            if packet.get('global_seep'):
                raise SystemExit('Materialize this explicit global packet first: ' + doi)
            domains = ['Arctic prokaryotes']
            if packet['category'] in {'hydrothermal-setting', 'expedition-methods', 'oceanographic-context', 'methane-geochemistry'}:
                domains = ['Polar Earth system']
            if packet['slug'] in {'green-edge-under-ice-eukaryotes', 'mosaic-low-light-photosynthesis', 'hausgarten-pelagic-benthic-edna', 'chinare-ciliate-water-masses'}:
                domains = ['Polar eukaryotes']
            domains = packet.get('domains', domains)
            findings = polar_claims(packet)
            source = {'id': sid, 'citation_key': 'AV' + ''.join(part.title() for part in packet['slug'].split('-')), 'doi': doi,
                'title': one(record.get('title')), 'year': int(bibliographic_date_parts(record)[0]), 'collection': 'polar', 'poles': packet.get('poles', ['Arctic']), 'domains': domains,
                'study_type': packet['type'][0], 'study_profile': {'spatial_scope': packet['scope'][0], 'temporal_scope': packet['time'][0], 'sample_design': packet['design'][0],
                    'habitats': ['habitat:' + item for item in packet['habitats']], 'methods': ['method:' + item for item in packet['methods']],
                    'measured_or_derived': [packet['design'][0]], 'focal_taxa': [], 'focal_processes': list(dict.fromkeys(f['object'] for _, f in findings if f['object'].startswith('process:'))), 'environmental_drivers': []},
                'key_findings': [f['finding'][0] for _, f in findings], 'limitations': [packet['limit'][0]], 'cite_for': [packet['discussion'][0]], 'do_not_overcite': [packet['limit'][0]],
                'data_accessions': packet.get('accessions', []), 'curation': {'status': 'curated', 'basis': basis, 'access_level': packet['access'], 'last_verified': review_date, 'evidence_url': url, 'review_packet': packet.get('_packet_path', 'config/arctic_voyage_reviewed.json')}}
            sources.append(source)
            by_doi[doi] = source
            translations['sources'][sid] = {'title': packet['title_zh'], 'study_type': packet['type'][1],
                'study_profile': {'spatial_scope': packet['scope'][1], 'temporal_scope': packet['time'][1], 'sample_design': packet['design'][1], 'measured_or_derived': [packet['design'][1]]},
                'key_findings': [f['finding'][1] for _, f in findings], 'limitations': [packet['limit'][1]], 'cite_for': [packet['discussion'][1]], 'do_not_overcite': [packet['limit'][1]], 'curation_basis': basis_zh, '_source_hash': digest(source_payload(source))}
            for cid, finding in findings:
                if cid in claim_ids:
                    raise SystemExit('Cannot assign an existing claim ID to a newly added source: ' + cid)
                claim = {'id': cid, 'source_id': sid, 'subject': sid, 'predicate': finding.get('predicate', 'associated_with'), 'object': finding['object'], 'statement': finding['finding'][0], 'scope': packet['scope'][0],
                    'evidence_type': finding['evidence_type'], 'evidence_basis': finding['design'][0], 'locator': finding['locator'][0], 'confidence': 'moderate', 'confidence_note': finding['limit'][0]}
                claims.append(claim)
                claim_ids.add(cid)
                translations['claims'][cid] = {'statement': finding['finding'][1], 'scope': packet['scope'][1], 'evidence_basis': finding['design'][1], 'locator': finding['locator'][1], 'confidence_note': finding['limit'][1], '_source_hash': digest(claim_payload(claim))}
        source = by_doi[doi]
        if correction:
            source['curation']['correction'] = correction
        if source['id'] != sid:
            raise SystemExit('DOI already exists under another ID; explicitly reuse rather than overwrite: ' + doi)
        source['expedition_ids'] = ['expedition:' + value for value in expedition_ids(packet)]
        if set(source['expedition_ids']) - known:
            raise SystemExit('Undefined expedition: ' + doi)
        source['expedition_provenance'] = {'classification': 'comparison_not_direct_sanya', 'description': packet['provenance'][0], 'description_zh': packet['provenance'][1],
            'locator': packet['locator'][0], 'evidence_url': url, 'checked_at': review_date}
        metadata['records'][doi] = record
        first = packet.get('first_publication_date') or prior_reviews.get(doi, {}).get('first_publication_date') or cache.get('record', {}).get('firstPublicationDate') or publication(record)
        if packet.get('first_publication_date') and not packet.get('date_evidence_url'):
            raise SystemExit('Explicit publication date needs a source URL: ' + doi)
        reviews.append({'doi': doi, 'source_id': sid, 'status': 'curated', 'reviewed_at': review_date, 'category': packet['category'], 'access_level': packet['access'],
            'metadata_status': 'verified', 'support_status': 'supported_after_narrowing', 'evidence_url': url, 'locator': packet['locator'][0],
            'first_publication_date': first, 'recent_window': in_window(first, context['recent_since'], context['as_of']), 'expedition_ids': source['expedition_ids'],
            'sanya_link': 'not_established', 'provenance': packet['provenance'][0], 'provenance_zh': packet['provenance'][1],
            'publication_status_check': {'crossref_update_to': record.get('update-to', []), 'europepmc_is_retracted': cache.get('record', {}).get('isRetracted'), 'checked_at': review_date, 'limit': 'Available DOI/Europe PMC status fields checked; not an exhaustive misconduct audit.'},
            'evidence_fingerprint': (prior_reviews.get(doi, {}).get('evidence_fingerprint') if not (cache.get('record', {}).get('abstractText') or record.get('abstract')) else None) or hashlib.sha256(json.dumps({'abstract': cache.get('record', {}).get('abstractText') or record.get('abstract'), 'locator': packet['locator'][0], 'url': url}, sort_keys=True).encode()).hexdigest()})
        if packet.get('date_evidence_url'):
            reviews[-1]['publication_date_evidence_url'] = packet['date_evidence_url']
        if correction:
            reviews[-1]['publication_status_check']['verified_correction'] = correction
    metadata['generated_at'] = context['as_of']
    stamp_sources(sources, {item['doi'].lower(): item for item in load('sources.json', [])})
    for name, value in [('sources', sources), ('claims', claims), ('concepts', concepts), ('metadata', metadata), ('i18n.zh-CN', translations)]:
        write(DATA / (name + '.json'), value)
    if global_metadata_changed:
        global_metadata['generated_at'] = context['as_of']
        write(DATA / 'global_cold_seep_metadata.json', global_metadata)
    write(DATA / 'arctic_voyage_reviews.json', {'schema_version': '1.0', 'as_of': context['as_of'], 'recent_since': context['recent_since'], 'baseline_sources': context['baseline_sources'],
        'policy': 'Only explicit inspected packets enter the graph. Voyage provenance, publication date, sample date and access level are separate. No paper in this batch is attributed directly to the Sanya voyage.', 'reviews': reviews})
    print(f"Arctic voyage packets={len(packets)}; total unique sources={len(sources)}, claims={len(claims)}")


def report(packets, context):
    sources = {source['doi']: source for source in load('sources.json', [])}
    metadata = load('metadata.json', {'records': {}})['records']
    ledger = load('arctic_voyage_reviews.json', {'reviews': []})
    reviews = {item['doi']: item for item in ledger['reviews']}
    if set(reviews) != {packet['doi'] for packet in packets}:
        raise SystemExit('Arctic review packets/ledger differ; materialize the explicitly inspected changes first.')
    recent = sum(item['recent_window'] for item in reviews.values())
    access = Counter('full_text_passages' if 'full_text' in item['access_level'] else 'abstract' for item in reviews.values())
    releases = Counter(item['reviewed_at'] for item in reviews.values())
    latest_count = releases[context['as_of']]
    reused = [doi for doi in context['reused_dois'] if doi in sources]
    if len(reused) != len(context['reused_dois']):
        raise SystemExit('Missing previously curated comparison DOI')
    entries = [reference(sources[doi], metadata[doi]) for doi in list(reviews) + reused]
    entries.sort(key=lambda item: (item[1], str(item[2]), item[0]))
    reading_day = context.get("reading_set_as_of", context["as_of"])
    refs = ['# Arctic voyages and seeps: APA 7 / 北极航次与冷泉参考文献', '', f"Reading set as of {reading_day}: {len(packets)} dedicated reviews and {len(reused)} reused sources; {len(entries)} unique references. Dedicated review window ends {context['as_of']}. / 阅读专题截至 {reading_day}：专门核查 {len(packets)} 篇，复用 {len(reused)} 篇，合计 {len(entries)} 篇唯一参考文献。航次专题核查窗口截至 {context['as_of']}。", '',
        'This is a thematic bibliography, not a claim that these papers used the Sanya–Arctic voyage. Publication and sampling dates differ. Official reports and unresolved preprints are excluded from this peer-reviewed-paper list. / 这是专题参考文献表，不代表这些论文采用三亚至北极航次样品。发表和采样日期不同。官方报道和待查预印本不计入此同行评议论文表。', '']
    refs += [entry[0] + '\n' for entry in entries]
    (ROOT / 'references/arctic-voyage-apa7.md').write_text('\n'.join(refs), encoding='utf-8')
    profiles = ['# Arctic voyage evidence profiles / 北极航次证据档案', '', f"Evidence snapshot: {context['as_of']}. {len(packets)} cumulative profiles, including {latest_count} added this release; {recent} first published within {context['recent_since']}–{context['as_of']}, {len(packets)-recent} older baselines. Individual inspection dates are retained below. / 累计 {len(packets)} 篇，本轮新增 {latest_count} 篇；{recent} 篇首次发表位于近五年窗口、{len(packets)-recent} 篇为较早基线；各篇保留实际核查日期。", '',
        f"Evidence access: {access['abstract']} abstract-scoped; {access['full_text_passages']} inspected full-text passages. Neither category implies complete supplement review. / 核查材料：{access['abstract']} 篇限摘要，{access['full_text_passages']} 篇核查相关全文段落，均不代表完整核查全部补充材料。", '',
        'No newly curated paper is assigned directly to the 2025 Sanya voyage. Other Chinese Arctic cruises, international cruises, ice camps and regional comparators are labeled individually. / 无新增论文直接归属 2025 年三亚航次；其他中国北极航次、国际航次、冰站及区域比较均分别标注。', '']
    for packet in sorted(packets, key=lambda item: (item['category'], -sources[item['doi']]['year'], sources[item['doi']]['title'])):
        source, review = sources[packet['doi']], reviews[packet['doi']]
        profiles += ['## ' + source['title'], '', packet['title_zh'], '', reference(source, metadata[packet['doi']])[0], '',
            '**Category / 类别**: ' + ' / '.join(context['categories'][packet['category']]), '']
        for label, key in [('Scope / 范围', 'scope'), ('Sampling / 采样时间', 'time'), ('Design / 设计', 'design'), ('Finding / 发现', 'finding'), ('Citation limits / 引用边界', 'limit'), ('Use / 用途', 'discussion'), ('Voyage provenance / 航次来源', 'provenance')]:
            profiles += [f"**{label}**: {packet[key][0]}", '', packet[key][1], '']
        if packet.get('additional_claims'):
            profiles += ['**Additional findings and citation limits / 其他发现及引用边界**', '']
            for finding in packet['additional_claims']:
                profiles += ['- ' + ' '.join(finding[key][0] for key in ('finding', 'limit', 'locator')) +
                             ' / ' + ''.join(finding[key][1] for key in ('finding', 'limit', 'locator'))]
            profiles.append('')
        if packet.get('correction'):
            notice = packet['correction']
            profiles += [f"[Publisher correction / 出版社勘误](https://doi.org/{notice['doi']}) ({notice['published']}). " +
                         ' / '.join(notice['note']), '']
        profiles += [f"Evidence / 证据：{review['access_level']}; {packet['locator'][0]} {packet['locator'][1]}", '',
            f"[Inspected source / 核查来源]({review['evidence_url']}) · `{source['id']}` · {review['reviewed_at']}", '']
        if packet.get('accessions'):
            profiles += ['Data / 数据：' + ', '.join(packet['accessions']), '']
    profiles += ['## Reused evidence / 复用证据', '', f'Reading set updated {reading_day}. These profiles are reused without counting a paper again. / 阅读专题更新于 {reading_day}；以下复用档案不重复计为新增论文。', '',
        '| Source / 来源 | Previous verification / 原核查日期 | Scope / 范围 |', '|---|---|---|']
    for doi in reused:
        source = sources[doi]
        profiles.append(f"| [{source['title']}](https://doi.org/{doi}) | {source['curation']['last_verified']} | {source['study_profile']['spatial_scope'].replace('|', '/')} |")
    (ROOT / 'dist/arctic-voyage-evidence-profiles.md').write_text('\n'.join(profiles) + '\n', encoding='utf-8')
    counts = Counter(item['category'] for item in reviews.values())
    summary = ['# Arctic voyage review ledger / 北极航次核查记录', '', f"As of {context['as_of']}. Original baseline {context['baseline_sources']} unique papers; {len(packets)} cumulative additions ({latest_count} this release); atlas now {len(sources)} unique sources. / 原基线 {context['baseline_sources']} 篇，累计新增 {len(packets)} 篇（本轮 {latest_count} 篇），图谱现共 {len(sources)} 个唯一来源。", '',
        f"{recent}/{len(packets)} additions are within the recent first-publication window. {len(reused)} previously curated sources are reused only in this reading set. / 新增中 {recent}/{len(packets)} 篇位于近五年首次发表窗口，阅读专题另复用 {len(reused)} 篇已有来源。", '',
        f"Access: {dict(access)}. No direct Sanya-voyage peer-reviewed attribution was established in this batch; this is not an exhaustive absence claim. / 本批未确立任何论文与三亚航次的直接同行评议归属，不代表穷尽性文献缺失结论。", '',
        '| Category / 类别 | Cumulative additions / 累计新增 |', '|---|---:|']
    summary += ['| ' + ' / '.join(context['categories'][key]) + ' | ' + str(value) + ' |' for key, value in sorted(counts.items())]
    summary += ['', '## Release history / 版本记录', '', '| Inspection date / 核查日期 | Added papers / 新增论文 |', '|---|---:|']
    summary += [f'| {day} | {count} |' for day, count in sorted(releases.items())]
    summary += ['', '## Official context, not paper counts / 官方背景不计论文', '']
    for item in context['official_reports']:
        summary += [f"- [{item['title']}]({item['url']}) ({item['published']}; `{item['status']}`). {item['finding'][0]} {item['finding'][1]} {item['limit'][0]} {item['limit'][1]}"]
    summary += ['', '## Version watch / 版本待查', '']
    for item in context['version_watch']:
        summary += [f"- [{item['title']}](https://doi.org/{item['doi']}) (`{item['status']}`). {item['reason'][0]} {item['reason'][1]}"]
    summary += ['', '## Next source-review work / 后续原文核查', '',
        '- Obtain the actual Sanya voyage code, station/event table, dive IDs, sample accessions and any deposited cruise report before assigning publication provenance. / 在归属论文前取得三亚航次代码、站位事件表、潜次、样品登录号及正式航次报告。',
        '- For abstract-scoped records, inspect Methods/supplements before extracting filter pore sizes, sample volumes, detailed rates or depth-resolved mechanisms not reported here. / 对摘要级记录，提取本档未记载的孔径、水量、详细速率或分层机制前核查方法及补充材料。',
        '- Keep new searches quarantined; the query manifest is discovery provenance, not a systematic-review denominator. / 新检索保持候选状态；查询清单记录发现来源，不是系统综述分母。',
        '- Prefer a formally published successor to a preprint and link versions by DOI rather than counting both as independent studies. / 优先正式发表后续版本，以 DOI 关联版本而非重复计算。', '']
    discovery = load('arctic_voyage_candidates.json', {'candidates': []})
    if discovery['candidates']:
        status_counts = Counter(item['status'] for item in discovery['candidates'])
        summary += ['## Focused discovery queue / 专题发现队列', '',
            f"Discovery snapshot {discovery['as_of']}: {len(discovery['candidates'])} active DOI records; {dict(status_counts)}. These overlap the curated atlas and are not additional papers. / 候选队列截至 {discovery['as_of']}，共 {len(discovery['candidates'])} 个活跃 DOI 记录，与图谱有重叠，不是新增论文数。", '']
        for item in discovery['candidates']:
            if item['status'] != 'curated':
                successor = ' Published successor: https://doi.org/' + item['published_successor_doi'] if item.get('published_successor_doi') else ''
                summary.append(f"- [{item['title']}](https://doi.org/{item['doi']}) (`{item['status']}`). {item['next_action']}{successor}")
    (ROOT / 'dist/arctic-voyage-review-summary.md').write_text('\n'.join(summary), encoding='utf-8')
    print(f"Arctic voyage reading set: {len(packets)} cumulative + {len(reused)} reused = {len(entries)} references; latest={latest_count}; {recent} recent; {dict(access)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare-global', action='store_true', help='append only explicit seep packets to the existing global workflow')
    parser.add_argument('--materialize', action='store_true', help='materialize inspected packets; default is report-only')
    parser.add_argument('--refresh-owned', action='store_true', help='intentionally regenerate only this module’s non-seep source/claim IDs; never pre-existing or global sources')
    args = parser.parse_args()
    packets = load_packets()
    context = json.loads(CONTEXT_PATH.read_text())
    if args.prepare_global:
        prepare_global(packets, context)
        return
    if args.materialize:
        materialize(packets, context, args.refresh_owned)
    elif args.refresh_owned:
        raise SystemExit('--refresh-owned requires --materialize')
    report(packets, context)


if __name__ == '__main__':
    main()
