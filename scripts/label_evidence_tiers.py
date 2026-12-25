#!/usr/bin/env python3
"""Label existing curated sources with evidence tier and confirmed OA status.

This script does not add papers, claims, findings, or locators. Open-access
status is copied from data/open_access_lookup.json. A DOI missing from that
ledger, or recorded there as unknown, stays unknown.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from evidence_tiers import evidence_tier_for, open_access_from_lookup, stamp_source

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCES = DATA / "sources.json"
LOOKUP = DATA / "open_access_lookup.json"


def main() -> int:
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    lookup = json.loads(LOOKUP.read_text(encoding="utf-8"))
    records = lookup.get("records") or {}
    checked_at = lookup.get("checked_at")
    provider = lookup.get("source") or "OpenAlex"
    if not checked_at:
        raise SystemExit("open_access_lookup.json must record checked_at")

    for source in sources:
        doi = str(source.get("doi", "")).lower()
        source["open_access"] = open_access_from_lookup(records.get(doi), checked_at, provider)
        stamp_source(source)
        source["curation"]["evidence_tier"] = evidence_tier_for(source.get("curation", {}).get("access_level"))

    SOURCES.write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tiers = Counter(source["curation"]["evidence_tier"] for source in sources)
    statuses = Counter(source["open_access"]["status"] for source in sources)
    print(f"Labeled {len(sources)} sources.")
    print("Evidence tiers: " + ", ".join(f"{key}={value}" for key, value in sorted(tiers.items())))
    print("Open-access status: " + ", ".join(f"{key}={value}" for key, value in sorted(statuses.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
