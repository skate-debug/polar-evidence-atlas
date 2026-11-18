#!/usr/bin/env python3
"""Discover Arctic marine-voyage literature without creating scientific claims.

Publisher abstracts stay in the ignored private cache. Public records contain
bibliographic/discovery provenance and provisional scope only. This bounded
search is not a systematic review or a count of independent studies.
"""
from __future__ import annotations
import argparse
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from update_global_cold_seep_candidates import publication, in_window, load
from export_cold_seep_references import one
from update_cold_seep_candidates import plain_text

ROOT = Path(__file__).resolve().parents[1]
GEOGRAPHY = r'\bArctic\b|Svalbard|Barents|Laptev|Bering|Chukchi|Gakkel|MOSAiC|Beaufort|Fram|Greenland'
ENVIRONMENT = r'ocean|marine|sea\b|seawater|seep|plume|fjord|plankton|Gakkel|MOSAiC|Fram|Bering|Chukchi|Barents|Laptev'
BIOLOGY = r'microb|bacter|archae|metagenom|genom|diazotroph|nitrogen.fixation|methanotroph|virus|viral|virom|ciliat|protist|phytoplank|eukaryot|photosynth|prokaryot|foraminifer'


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'EarthOceanEvidenceAtlas/2.3 (+https://github.com/skate-debug/polar-evidence-atlas)'})
    with urllib.request.urlopen(req, timeout=55) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--until', help='inclusive as-of date; defaults to the dated query manifest, not the execution host clock')
    parser.add_argument('--since')
    parser.add_argument('--refresh', action='store_true', help='refresh network queries instead of reusing the dated private responses')
    args = parser.parse_args()
    config = json.loads((ROOT / 'config/arctic_voyage_queries.json').read_text())
    until = args.until or config['as_of']
    end = date.fromisoformat(until)
    try:
        rolling_start = end.replace(year=end.year - 5)
    except ValueError:
        rolling_start = end.replace(year=end.year - 5, day=28)
    since = args.since or (config['recent_since'] if not args.until else rolling_start.isoformat())
    cache = ROOT / '.research-cache' / ('arctic-voyages-' + until)
    cache.mkdir(parents=True, exist_ok=True)

    def query_epmc(query):
        path = cache / (query['id'] + '.json')
        if path.exists() and not args.refresh:
            value = json.loads(path.read_text())
        else:
            expression = '(' + query['query'] + ') AND FIRST_PDATE:[' + since + ' TO ' + until + ']'
            params = urllib.parse.urlencode({'query': expression, 'format': 'json', 'resultType': 'core', 'pageSize': 150})
            value = get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + params)
            write(path, value)
        return query, value

    records, logs = {}, []
    # Any failed query aborts before replacing the previous public inventory.
    with ThreadPoolExecutor(max_workers=3) as pool:
        for query, payload in pool.map(query_epmc, config['europe_pmc']):
            result = payload.get('resultList', {}).get('result', [])
            logs.append({**query, 'provider': 'Europe PMC core', 'hits': payload.get('hitCount'), 'retrieved': len(result), 'limit': 150})
            for record in result:
                doi = record.get('doi', '').lower()
                if doi:
                    item = records.setdefault(doi, {'record': record, 'queries': []})
                    item['queries'].append(query['id'])
    for index, query in enumerate(config['crossref']):
        path = cache / ('crossref-' + str(index) + '.json')
        if path.exists() and not args.refresh:
            payload = json.loads(path.read_text())
        else:
            params = urllib.parse.urlencode({'query.bibliographic': query, 'filter': f'from-pub-date:{since},until-pub-date:{until},type:journal-article', 'rows': 60})
            payload = get('https://api.crossref.org/works?' + params)
            write(path, payload)
        result = payload['message']['items']
        logs.append({'query': query, 'provider': 'Crossref', 'retrieved': len(result), 'limit': 60})
        for record in result:
            item = records.setdefault(record['DOI'].lower(), {'record': {}, 'queries': []})
            item['csl'] = record
            item['queries'].append('crossref:' + query)
    write(cache / 'records.json', records)
    raw_count = len(records)
    sources = {source['doi']: source for source in load('sources.json', [])}
    verified_metadata = load('metadata.json', {'records': {}})['records']
    successors = {}
    for doi, meta in load('metadata.json', {'records': {}})['records'].items():
        for relation in meta.get('relation', {}).get('has-preprint', []):
            if relation.get('id-type') == 'doi' and doi in sources:
                successors[relation['id'].lower()] = doi
    inspected = {item['doi']: item for item in load('arctic_voyage_reviews.json', {'reviews': []})['reviews']}
    for doi in config.get('supplement_dois', []):
        if doi not in inspected or doi not in verified_metadata:
            raise SystemExit('Explicit supplement requires a verified source-review record: ' + doi)
        item = records.setdefault(doi, {'record': {}, 'queries': []})
        item.setdefault('csl', verified_metadata[doi])
        item['queries'].append('explicit-inspected-supplement')
    selected = []
    for doi, item in records.items():
        record, csl = item.get('record', {}), item.get('csl', {})
        title = one(record.get('title') or csl.get('title'))
        text = title + ' ' + plain_text(record.get('abstractText') or csl.get('abstract', ''))
        antarctic_only_title = re.search(r'Antarctic|Southern Ocean|Cosmonaut|Patagonia', title, re.I) and not re.search(r'\bArctic\b|bipolar|both poles', title, re.I)
        if antarctic_only_title and doi not in inspected:
            continue
        # These are reproducible lexical gates, not manual source inclusion.
        if doi not in inspected and not (re.search(GEOGRAPHY, text, re.I) and re.search(ENVIRONMENT, title, re.I) and re.search(BIOLOGY, title, re.I)):
            continue
        first = inspected.get(doi, {}).get('first_publication_date') or record.get('firstPublicationDate') or publication(csl)
        if not in_window(first, since, until):
            continue
        preprint = csl.get('type') == 'posted-content' or doi.startswith(('10.1101/', '10.64898/', '10.21203/', '10.22541/', '10.32942/', '10.20944/', '10.2139/'))
        source = sources.get(doi)
        status = 'curated' if source else 'linked_preprint' if doi in successors else 'version_check' if preprint else 'awaiting_source_review'
        selected.append({'doi': doi, 'title': title, 'first_publication_date': first, 'publication_stage': 'preprint' if preprint else 'journal_record',
            'journal': one(csl.get('container-title') or record.get('journalInfo', {}).get('journal', {}).get('title')),
            'matched_queries': item['queries'], 'status': status, 'source_id': source['id'] if source else None,
            'published_successor_doi': successors.get(doi),
            'metadata_status': 'independently_verified_for_curated_source' if source else 'discovery_provider_record_only',
            'classification_basis': 'Provisional lexical marine/Arctic/biology screen; no scientific claim or voyage attribution is inferred.',
            'scope_screen': 'provisional_arctic_marine_biology',
            'access_level': source['curation'].get('access_level', 'see_existing_verification') if source else 'unreviewed',
            'next_action': 'Use the source-specific verification record.' if source else 'Check primary source, publication version, sampling date, cruise provenance and claim support before promotion.'})
    previous = load('arctic_voyage_candidates.json', {'candidates': []})
    archive = {item['doi']: item for item in load('arctic_voyage_archive.json', {'candidates': []})['candidates']}
    current = {item['doi']: item for item in selected}
    previous_by_doi = {item['doi']: item for item in previous['candidates']}
    for item in list(archive.values()) + previous['candidates']:
        doi = item['doi']
        if doi in inspected:
            item = {**item, 'first_publication_date': inspected[doi]['first_publication_date']}
        if not in_window(item['first_publication_date'], since, until):
            archive[doi] = {**item, 'archived_at': until, 'archive_reason': 'Outside active five-year discovery window; curated profiles and claims remain intact.'}
        elif doi not in current and item.get('scope_screen') == 'provisional_arctic_marine_biology':
            # A bounded search dropping a record below its result limit must
            # not erase that record or its review provenance.
            current[doi] = {key: value for key, value in item.items() if key not in {'archived_at', 'archive_reason'}}
    for doi, item in current.items():
        prior = previous_by_doi.get(doi, archive.get(doi, {}))
        item['first_discovered_at'] = prior.get('first_discovered_at', until)
        item['last_seen_at'] = until if doi in {entry['doi'] for entry in selected} else prior.get('last_seen_at', until)
        if doi in sources:
            item.update(status='curated', source_id=sources[doi]['id'], metadata_status='independently_verified_for_curated_source',
                access_level=sources[doi]['curation'].get('access_level', 'see_existing_verification'),
                next_action='Use the source-specific verification record.')
        if doi in successors and doi not in sources:
            item.update(status='linked_preprint', published_successor_doi=successors[doi], next_action='Use the linked version of record; retain the preprint only as version provenance.')
    selected = list(current.values())
    archive = {doi: item for doi, item in archive.items() if doi not in current}
    payload = {'schema_version': '1.0', 'as_of': until, 'since': since, 'until': until, 'queries': logs, 'raw_unique_doi_records': raw_count,
        'explicit_inspected_supplement_dois': config.get('supplement_dois', []),
        'policy': 'Bounded discovery, not a completed systematic review. No abstract/full text is published. Candidates never become scientific edges automatically. Classics outside the window remain in curated profiles, not this active list.',
        'candidates': sorted(selected, key=lambda item: (item['first_publication_date'], item['doi']), reverse=True)}
    write(ROOT / 'data/arctic_voyage_candidates.json', payload)
    write(ROOT / 'data/arctic_voyage_archive.json', {'schema_version': '1.0', 'as_of': until, 'policy': 'Persistent abstract-free archive of records outside the active window. No source or scientific claim is deleted by discovery.', 'candidates': sorted(archive.values(), key=lambda item: item['doi'])})
    print('Arctic marine-voyage discovery:', raw_count, 'raw search DOI records;', len(selected), 'active screened/supplement records;', {status: sum(item['status'] == status for item in selected) for status in ['curated', 'awaiting_source_review', 'version_check', 'linked_preprint']})


if __name__ == '__main__':
    main()
