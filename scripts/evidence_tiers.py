"""Evidence-tier and open-access labels for curated sources.

`curation.access_level` records how deeply a source was reviewed. It is not an
open-access flag. `curation.evidence_tier` is the reader-facing two-tier label
derived from that review depth. `open_access` stores a confirmed license or
availability status and stays `unknown` when it cannot be confirmed.
"""

from __future__ import annotations

FULL_TEXT_LEVELS = {"full_text_extracts", "publisher_full_text_extracts"}
ABSTRACT_LEVELS = {"abstract", "publisher_abstract"}
EVIDENCE_TIERS = {"full_text", "abstract_only", "limited"}
OPEN_ACCESS_STATUSES = {"gold", "hybrid", "green", "diamond", "bronze", "closed", "unknown"}
OPEN_LICENSE_STATUSES = {"gold", "hybrid", "green", "diamond"}
FREE_TO_READ_STATUSES = OPEN_LICENSE_STATUSES | {"bronze"}


def evidence_tier_for(access_level: str | None) -> str:
    """Map recorded review depth onto the reader-facing evidence tier."""
    if access_level in FULL_TEXT_LEVELS:
        return "full_text"
    if access_level in ABSTRACT_LEVELS:
        return "abstract_only"
    return "limited"


def unknown_open_access(reason: str = "Open-access status has not been confirmed") -> dict:
    return {
        "status": "unknown",
        "is_oa": None,
        "free_to_read": None,
        "source": None,
        "checked_at": None,
        "note": reason,
    }


def open_access_from_lookup(record: dict | None, checked_at: str, source: str = "OpenAlex") -> dict:
    """Turn a confirmed lookup row into the source field. Never guess."""
    if not record:
        return unknown_open_access("No confirmed open-access lookup for this DOI")
    status = record.get("status")
    if status not in OPEN_ACCESS_STATUSES or status == "unknown":
        payload = unknown_open_access(record.get("reason") or "Open-access status could not be confirmed")
        payload["source"] = source
        payload["checked_at"] = checked_at
        if record.get("openalex_id"):
            payload["openalex_id"] = record["openalex_id"]
        return payload
    payload = {
        "status": status,
        "is_oa": status in OPEN_LICENSE_STATUSES,
        "free_to_read": status in FREE_TO_READ_STATUSES,
        "source": source,
        "checked_at": checked_at,
    }
    if record.get("openalex_id"):
        payload["openalex_id"] = record["openalex_id"]
    if status == "bronze":
        payload["note"] = "Free to read on the publisher site; no open license recorded."
    return payload


def stamp_source(source: dict, previous: dict | None = None) -> dict:
    """Keep review depth, derive the evidence tier, and never invent OA status."""
    curation = source.setdefault("curation", {})
    curation["evidence_tier"] = evidence_tier_for(curation.get("access_level"))
    existing = (previous or source).get("open_access")
    if isinstance(existing, dict) and existing.get("status") in OPEN_ACCESS_STATUSES:
        source["open_access"] = existing
    elif not isinstance(source.get("open_access"), dict) or source["open_access"].get("status") not in OPEN_ACCESS_STATUSES:
        source["open_access"] = unknown_open_access()
    return source


def stamp_sources(sources: list[dict], previous_by_doi: dict[str, dict] | None = None) -> list[dict]:
    previous_by_doi = previous_by_doi or {}
    for source in sources:
        stamp_source(source, previous_by_doi.get(str(source.get("doi", "")).lower()))
    return sources
