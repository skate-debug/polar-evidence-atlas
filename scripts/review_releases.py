"""Validate editorial release membership and resolve DOI records for the site."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

FULL_TEXT = {"full_text_extracts", "publisher_full_text_extracts"}
KINDS = ("new", "upgraded")
VERSION = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")


def review_releases(path: Path, sources: list[dict]) -> list[dict]:
    """The review date and release version are separate from publication dates."""
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("releases"), list):
        raise ValueError("Review release manifest must contain a releases list")
    by_doi = {source.get("doi", "").lower(): source for source in sources}
    exported: list[dict] = []
    seen: set[str] = set()
    previous = None
    for release in manifest["releases"]:
        if not isinstance(release, dict) or set(release) != {"version", "date", *KINDS}:
            raise ValueError("Each review release needs version, date, new and upgraded")
        version, day = release["version"], release["date"]
        if not isinstance(version, str) or not VERSION.fullmatch(version):
            raise ValueError(f"Invalid review release version: {version!r}")
        if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
            raise ValueError(f"Invalid review release date for {version}")
        marker = (tuple(map(int, version.split("."))), day)
        if previous and (marker[0] >= previous[0] or day > previous[1]):
            raise ValueError(f"Review releases must be newest first: {version}")
        previous = marker
        result: dict = {"version": version, "date": day}
        for kind in KINDS:
            dois = release[kind]
            if not isinstance(dois, list):
                raise ValueError(f"{version}: {kind} must be a DOI list")
            result[kind] = []
            for doi in dois:
                if not isinstance(doi, str) or doi != doi.lower() or doi not in by_doi:
                    raise ValueError(f"{version}: unknown or non-canonical review DOI {doi!r}")
                if doi in seen:
                    raise ValueError(f"{version}: DOI increases full-text count more than once: {doi}")
                source = by_doi[doi]
                curation = source.get("curation", {})
                if curation.get("access_level") not in FULL_TEXT or curation.get("last_verified", "") < day:
                    raise ValueError(f"{version}: DOI does not have eligible, dated full-text evidence: {doi}")
                seen.add(doi)
                result[kind].append(source["id"])
        if not any(result[kind] for kind in KINDS):
            raise ValueError(f"{version}: empty review release")
        exported.append(result)
    return exported
