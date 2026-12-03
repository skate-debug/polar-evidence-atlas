"""Shared version-of-record date handling for scholarly citations."""

import gzip
import json


def bibliographic_date_parts(record: dict) -> list:
    if record.get("volume") and record.get("issue"):
        parts = record.get("published-print", {}).get("date-parts", [[]])[0]
        if parts:
            return parts
    return record.get("issued", {}).get("date-parts", [[]])[0]


def discovery_citation_records(cache_dir, dois):
    """Copy only bibliographic fields from the dated Crossref discovery cache."""
    records = {}
    keep = {
        "DOI", "type", "title", "author", "container-title", "issued",
        "published", "published-print", "published-online", "volume",
        "issue", "page", "article-number", "update-to", "updated-by",
    }

    def accept(work):
        if not work:
            return
        doi = work.get("DOI", "").lower()
        authors = work.get("author") or []
        if doi not in dois or not authors or work.get("author_count") != len(authors):
            return
        record = {key: value for key, value in work.items() if key in keep}
        record["author"] = [{"family": family, "given": given} if family else {"literal": given}
                            for family, given in authors]
        # A positive version flag in either cache must not be hidden by a
        # record that lacks it.
        for key in ("update-to", "updated-by"):
            if not record.get(key) and records.get(doi, {}).get(key):
                record[key] = records[doi][key]
        records[doi] = record

    for path in sorted(cache_dir.glob("*.json.gz")):
        if path.name in {"crossref-doi-records.json.gz", "crossref-references.json.gz"}:
            continue
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            envelope = json.load(stream)
        if envelope.get("key", "").startswith("crossref|"):
            for work in envelope["payload"]["results"]:
                accept(work)
    doi_path = cache_dir / "crossref-doi-records.json.gz"
    if doi_path.exists():
        with gzip.open(doi_path, "rt", encoding="utf-8") as stream:
            doi_records = json.load(stream)
        for doi in sorted(dois):
            accept(doi_records.get(doi))
    return records
