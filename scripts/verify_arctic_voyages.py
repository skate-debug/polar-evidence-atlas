#!/usr/bin/env python3
"""Offline checks of Arctic review joins, numerical counts and citation rules."""
import json
from collections import Counter
from pathlib import Path
from export_cold_seep_references import author_text, reference, sentence_case
from prepare_public_data import restricted_paths
from update_global_cold_seep_candidates import load, in_window
from build import bibtex
from curate_arctic_voyage_reviews import load_packets, polar_claims

ROOT = Path(__file__).resolve().parents[1]


def main():
    packets = load_packets()
    context = json.loads((ROOT / 'config/arctic_voyage_context.json').read_text())
    reviews = load('arctic_voyage_reviews.json', {})
    sources = {item['doi']: item for item in load('sources.json', [])}
    metadata = load('metadata.json', {})['records']
    claims = {item['id']: item for item in load('claims.json', [])}
    reviews_by_doi = {item['doi']: item for item in reviews['reviews']}
    candidates = load('arctic_voyage_candidates.json', {})
    archive = load('arctic_voyage_archive.json', {})
    assert len({item['doi'] for item in packets}) == len(packets)
    assert {item['doi'] for item in reviews['reviews']} == {item['doi'] for item in packets}
    # The baseline is historical; other field workflows may subsequently add papers.
    assert len(reviews['reviews']) + context['baseline_sources'] <= len(sources)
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
    assert author_text({'given': 'Jing‐Chun', 'family': 'Feng'}) == 'Feng, J.-C.'
    assert author_text({'name': 'the PROSPECTOMICS Consortium'}) == 'the PROSPECTOMICS Consortium'
    assert author_text({'collectiveName': 'Research Consortium'}) == 'Research Consortium'
    assert 'White and Barents Seas' in sentence_case('THE WHITE AND BARENTS SEAS')
    assert 'Laptev Sea' in sentence_case('MICROBES IN THE LAPTEV SEA')
    assert sentence_case('Surface Gas Hydrates in the Krishna Godavari Basin, Bay of Bengal') == 'Surface gas hydrates in the Krishna Godavari Basin, Bay of Bengal'
    assert '*Yoldiella* (Bivalvia, Protobranchia, Yoldiidae)' in sentence_case('A new species of the genus Yoldiella (Bivalvia, Protobranchia, Yoldiidae) from Haima')
    freya = metadata['10.1038/s41467-025-67165-x']
    assert len(freya['author']) == 9 and freya['author'][7]['literal']
    assert 'and {the Arctic Deep - Extreme24 consortium} and' in bibtex(sources['10.1038/s41467-025-67165-x'], freya)
    minor_seep = metadata['10.3389/fmicb.2025.1720187']
    assert len(minor_seep['author']) == 10
    assert ', & the PROSPECTOMICS Consortium.' in reference(sources['10.3389/fmicb.2025.1720187'], minor_seep)[0]
    assert 'and {the PROSPECTOMICS Consortium}' in bibtex(sources['10.3389/fmicb.2025.1720187'], minor_seep)
    oceanog = metadata['10.5670/oceanog.2023.103']
    assert '6–17' in reference(sources['10.5670/oceanog.2023.103'], oceanog)[0]
    for packet in packets:
        source = sources[packet['doi']]
        if packet.get('domains'):
            assert source['domains'] == packet['domains']
        if packet.get('poles'):
            assert source['poles'] == packet['poles']
        if packet.get('first_publication_date'):
            review = reviews_by_doi[packet['doi']]
            assert review['first_publication_date'] == packet['first_publication_date']
            assert review['publication_date_evidence_url'] == packet['date_evidence_url']
        if not packet.get('global_seep'):
            expected = polar_claims(packet)
            assert source['key_findings'] == [finding['finding'][0] for _, finding in expected]
            for cid, finding in expected:
                claim = claims[cid]
                assert (claim['source_id'], claim['statement'], claim['locator'], claim['evidence_type']) == (
                    source['id'], finding['finding'][0], finding['locator'][0], finding['evidence_type'])
        if packet.get('correction'):
            notice = packet['correction']
            assert notice == source['curation']['correction'] == reviews_by_doi[packet['doi']]['publication_status_check']['verified_correction']
            assert notice['doi'] not in sources, 'Correction notice must not be counted as a second study'
    print('Arctic evidence/candidate joins, date windows, privacy and APA/BibTeX checks passed.')
    print('Curated access:', dict(Counter(item['access_level'] for item in reviews['reviews'])))
    print('Candidate status:', dict(Counter(item['status'] for item in candidates['candidates'])))


if __name__ == '__main__':
    main()
