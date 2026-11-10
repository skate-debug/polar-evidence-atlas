#!/usr/bin/env python3
"""Offline checks of Arctic review joins, numerical counts and citation rules."""
import json
from collections import Counter
from pathlib import Path
from export_cold_seep_references import author_text, reference, sentence_case
from prepare_public_data import restricted_paths
from update_global_cold_seep_candidates import load, in_window
from build import bibtex

ROOT = Path(__file__).resolve().parents[1]


def main():
    packets = json.loads((ROOT / 'config/arctic_voyage_reviewed.json').read_text())
    context = json.loads((ROOT / 'config/arctic_voyage_context.json').read_text())
    reviews = load('arctic_voyage_reviews.json', {})
    sources = {item['doi']: item for item in load('sources.json', [])}
    metadata = load('metadata.json', {})['records']
    candidates = load('arctic_voyage_candidates.json', {})
    archive = load('arctic_voyage_archive.json', {})
    assert len({item['doi'] for item in packets}) == len(packets)
    assert {item['doi'] for item in reviews['reviews']} == {item['doi'] for item in packets}
    assert reviews['as_of'] == context['as_of']
    for item in reviews['reviews']:
        assert sources[item['doi']]['id'] == item['source_id']
        assert item['metadata_status'] == 'verified' and item['support_status'] == 'supported_after_narrowing'
        assert item['evidence_url'] and item['locator'] and item['evidence_fingerprint']
        assert item['recent_window'] == in_window(item['first_publication_date'], reviews['recent_since'], reviews['as_of'])
        assert item['doi'] in metadata
    for payload in [reviews, candidates, archive]:
        assert not list(restricted_paths(payload)), 'Publisher text must remain private'
    assert len({item['doi'] for item in candidates['candidates']}) == len(candidates['candidates'])
    assert not {item['doi'] for item in candidates['candidates']} & {item['doi'] for item in archive['candidates']}
    for item in candidates['candidates']:
        assert in_window(item['first_publication_date'], candidates['since'], candidates['until'])
        assert item['status'] in {'curated', 'awaiting_source_review', 'version_check', 'linked_preprint'}
        if item['status'] == 'curated':
            assert item['source_id'] == sources[item['doi']]['id']
        else:
            assert item['source_id'] is None
        if item['publication_stage'] == 'preprint':
            assert item['status'] in {'version_check', 'linked_preprint'}
        assert not ('Antarctic' in item['title'] and 'Arctic' not in item['title'])
    assert author_text({'given': 'Cara C.M.', 'family': 'Manning'}) == 'Manning, C. C. M.'
    assert author_text({'given': 'Dong-Hun', 'family': 'Lee'}) == 'Lee, D.-H.'
    assert 'Laptev Sea' in sentence_case('MICROBES IN THE LAPTEV SEA')
    freya = metadata['10.1038/s41467-025-67165-x']
    assert len(freya['author']) == 9 and freya['author'][7]['literal']
    assert 'and {the Arctic Deep - Extreme24 consortium} and' in bibtex(sources['10.1038/s41467-025-67165-x'], freya)
    oceanog = metadata['10.5670/oceanog.2023.103']
    assert '6–17' in reference(sources['10.5670/oceanog.2023.103'], oceanog)[0]
    print('Arctic evidence/candidate joins, date windows, privacy and APA/BibTeX checks passed.')
    print('Curated access:', dict(Counter(item['access_level'] for item in reviews['reviews'])))
    print('Candidate status:', dict(Counter(item['status'] for item in candidates['candidates'])))


if __name__ == '__main__':
    main()
