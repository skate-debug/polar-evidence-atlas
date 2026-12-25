#!/usr/bin/env python3
"""Materialize explicitly reviewed field packets, or resume the DOI-level queue.

Fetching and screening never promote evidence. A packet must identify the
inspected primary text, support each claim, and use a resolved journal DOI.
Builds and reports read no publisher text from the private cache.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from citation_utils import bibliographic_date_parts, discovery_citation_records
from export_cold_seep_references import one, reference
from prepare_public_data import restricted_paths
from update_field_library import CACHE_ROOT, CONFIG, DATA, OUTPUT, ROOT, date_class, load_data, write_inventory, curate_memberships
from update_zh_translations import claim_payload, digest, source_payload
from evidence_tiers import stamp_sources

FULL_TEXT = {"full_text_extracts", "publisher_full_text_extracts"}
SEEP_LEDGERS = {"scs-cold-seeps": "cold_seep", "global-cold-seeps": "global_cold_seep"}
PAIR_FIELDS = ("type", "scope", "time", "design", "use", "limit")


def dump(path, payload):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pair(value):
    return isinstance(value, list) and len(value) == 2 and all(isinstance(s, str) and s.strip() for s in value)


def load_batches():
    packets, holds = {}, {}
    for path in sorted((ROOT / "config").glob("field_reviewed_*.json")):
        batch = json.loads(path.read_text(encoding="utf-8"))
        checked = batch["reviewed_at"]
        date.fromisoformat(checked)
        require(not list(restricted_paths(batch)), f"Publisher text in {path}")
        for group, rows in ((packets, batch["papers"]), (holds, batch.get("holds", []))):
            for row in rows:
                doi = row["doi"]
                require(doi == doi.lower() and re.fullmatch(r"10\.\d{4,9}/\S+", doi), f"Malformed DOI: {doi}")
                if group is packets:
                    require(doi not in group, f"Duplicate full-text packet: {doi}")
                else:
                    require(row["decision"] in {"needs_full_text", "version_check", "excluded_scope"} and pair(row["reason"])
                            and row["evidence_url"].startswith("https://"), f"Invalid held decision: {doi}")
                group[doi] = {**row, "reviewed_at": checked, "packet": str(path.relative_to(ROOT))}
    # A later, completed review supersedes an earlier hold without deleting its history.
    return packets, {doi: row for doi, row in holds.items() if doi not in packets}


def editorial_followup(doi, row, record, candidate, library_fields):
    """Admit a source-reviewed supplement missed by the broad field search."""
    first = row.get("first_publication_date")
    require(first and row.get("date_evidence_url", "").startswith("https://"),
            "An editorial supplement needs a checked publisher date: " + doi)
    if candidate:
        require(candidate["publication_stage"] == "journal_record" and candidate["publication_date"] == first,
                "No matching date in the regional inventory: " + doi)
        provenance = "regional inventory"
    else:
        # Some journals deposit only a year under `published` but put the
        # publisher's exact release day in `published-print`. Never infer a
        # publication day from registration, acceptance, or update timestamps.
        dates = [(record.get(key) or {}).get("date-parts", [[]])[0]
                 for key in ("published-online", "published", "published-print")]
        deposited_day = next((parts for parts in dates if len(parts) == 3), [])
        published = date.fromisoformat(first)
        require(row.get("publisher_supplement") is True and row.get("collection", "polar") == "polar"
                and deposited_day == [published.year, published.month, published.day],
                "Publisher supplement lacks matching, day-precise DOI metadata: " + doi)
        candidate = {}
        provenance = "publisher and DOI record"
    fields = {}
    for fid in row["fields"]:
        window = library_fields[fid]
        when = date_class(first, date.fromisoformat(window["since"]), date.fromisoformat(window["until"]))
        late = when == "future" and row.get("after_discovery_cutoff") is True
        require(when == "recent" or (late and provenance == "publisher and DOI record" and first <= row["reviewed_at"]),
                "Supplement is outside the library window without a verified post-cutoff review: " + doi)
        fields[fid] = {"tier": "recent", "basis": "editorial", "queries": [], "facets": [],
                       "provenance": ["explicit supplement", provenance]}
        if late:
            fields[fid]["provenance"].append("verified after discovery cutoff")
    authors = [[a.get("family", ""), a.get("given") or a.get("literal", "")] for a in record["author"]]
    return {"doi": doi, "title": one(record["title"]), "year": int(bibliographic_date_parts(record)[0]),
            "publication_date": first, "publication_date_precision": "day",
            "type": "journal-article", "publication_stage": "journal_record",
            "authors": authors, "author_count": len(authors), "journal": one(record.get("container-title")),
            "volume": record.get("volume", ""), "issue": record.get("issue", ""),
            "pages": record.get("page", ""), "article_number": record.get("article-number", ""),
            "citations": {"crossref": None, "europe_pmc": None}, "pmid": candidate.get("pmid", ""), "pmcid": candidate.get("pmcid", ""),
            "crossref_resolved": True, "fields": fields, "status": "awaiting_screening", "source_id": "", "ledgers": {},
            "first_discovered_at": row["reviewed_at"], "last_seen_at": row["reviewed_at"]}


def materialize(library, packets):
    from validate import ALLOWED_PREDICATES, EVIDENCE_TYPES

    candidates = {row["doi"]: row for row in library["records"]}
    fields = {f["id"]: f for f in json.loads(CONFIG.read_text())["fields"]}
    library_fields = {f["id"]: f for f in library["fields"]}
    taxonomy = json.loads((ROOT / "config/collections.json").read_text())
    concepts = {c["id"] for c in load_data("concepts.json", [])}
    sources, claims = (load_data(name + ".json", []) for name in ("sources", "claims"))
    metadata = load_data("metadata.json", {"records": {}, "errors": {}})
    translations = load_data("i18n.zh-CN.json", {})
    source_by_doi = {s["doi"]: s for s in sources}
    source_ids, keys, claim_ids = {s["id"] for s in sources}, {s["citation_key"] for s in sources}, {c["id"] for c in claims}
    seep_candidates, seep_metadata, seep_reviews, changed = {}, {}, {}, set()
    for collection, prefix in SEEP_LEDGERS.items():
        active = load_data(prefix + "_candidates.json", {"candidates": []})["candidates"]
        archive = load_data(prefix + "_archive.json", {"candidates": []})["candidates"]
        seep_candidates[collection] = {c["doi"]: c for c in active + archive}
        seep_metadata[collection] = load_data(prefix + "_metadata.json", {"records": {}})
        seep_reviews[collection] = load_data(prefix + "_reviews.json", {"reviews": []})
    added = 0
    metadata_changed = False
    source_title_changed = False
    discovery_metadata = None
    for doi, row in packets.items():
        sid = "src:fl-" + row["slug"]
        if doi in source_by_doi:
            require(source_by_doi[doi]["id"] == sid, "DOI already has a different source ID: " + doi)
            edits = row.get("bibliographic_overrides", {})
            if edits:
                for ledger in [metadata, *seep_metadata.values()]:
                    rec = ledger["records"].get(doi)
                    if rec and any(rec.get(k) != v for k, v in edits.items()):
                        rec.update(edits)
                        metadata_changed = True
                        changed.update(k for k, v in seep_metadata.items() if v is ledger)
                if "author" in edits:
                    candidates[doi]["authors"] = [[a["family"], a["given"]] for a in edits["author"]]
                    candidates[doi]["author_count"] = len(edits["author"])
                if "title" in edits:
                    title = one(edits["title"])
                    candidates[doi]["title"] = title
                    source = source_by_doi[doi]
                    if source["title"] != title:
                        source["title"] = title
                        translations["sources"][sid]["_source_hash"] = digest(source_payload(source))
                        source_title_changed = True
            continue
        regional = seep_candidates.get(row.get("collection"), {}).get(doi)
        journal = candidates.get(doi) or regional
        require((journal and journal["publication_stage"] == "journal_record")
                or (not journal and row.get("publisher_supplement") is True and row.get("collection", "polar") == "polar"),
                "No journal candidate or explicit polar publisher supplement: " + doi)
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", row["slug"]) and sid not in source_ids, "Invalid or duplicate slug: " + doi)
        require(all(pair(row.get(k)) for k in PAIR_FIELDS), "Need bilingual scope, design and limits: " + doi)
        require(row["access"] in FULL_TEXT and row["evidence_url"].startswith("https://"), "Need inspected primary full-text passages: " + doi)
        cache_name = re.sub(r"[^a-z0-9]+", "-", doi) + ".json"
        cache_path = ROOT / ".research-cache" / cache_name
        cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        # A Crossref deposit verifies the citation, not the claim.
        record = cache.get("csl") or metadata["records"].get(doi) or next(
            (inventory["records"][doi] for inventory in seep_metadata.values() if doi in inventory["records"]), {}
        )
        if not record:
            # This fallback is reserved for a dated publisher-text review of a
            # journal DOI previously resolved in the field discovery run.
            require(row["access"] == "publisher_full_text_extracts" and journal and journal.get("crossref_resolved"),
                    "Resolve journal metadata first: " + doi)
            if discovery_metadata is None:
                snapshot_date = date.fromisoformat(library["as_of"]).isoformat()
                discovery_metadata = discovery_citation_records(CACHE_ROOT / snapshot_date, set(packets) - set(source_by_doi))
            record = discovery_metadata.get(doi, {})
        require(str(record.get("DOI", "")).lower() == doi and record.get("author") and record.get("type") == "journal-article", "Resolve journal metadata first: " + doi)
        correction = row.get("correction")
        updates = record.get("updated-by") or []
        if correction:
            require(len(updates) == 1 and updates[0].get("DOI", "").lower() == correction["doi"]
                    and updates[0].get("type", "").lower() in {"correction", "corrigendum"}
                    and pair(correction.get("note")), "Verify the linked non-result corrigendum: " + doi)
            date.fromisoformat(correction["published"])
        require(not record.get("update-to") and (not updates or correction) and cache.get("record", {}).get("isRetracted") != "Y"
                and not re.match(r"^(withdrawn|retracted|correction to|corrigendum)", one(record["title"]), re.I),
                "Inspect publication update/version separately: " + doi)
        if row["access"] == "full_text_extracts":
            require(len(cache.get("sections", [])) > 1, "No inspected body sections in source cache: " + doi)
        record = {**record, **row.get("bibliographic_overrides", {})}
        require(bool(bibliographic_date_parts(record)), "No citation year: " + doi)
        if row.get("first_publication_date"):
            date.fromisoformat(row["first_publication_date"])
            require(row.get("date_evidence_url", "").startswith("https://"), "Date override needs primary evidence: " + doi)
        collection = row.get("collection", "polar")
        joined = [collection] if collection in SEEP_LEDGERS else []
        if row.get("international_comparison") and "global-cold-seeps" not in joined:
            joined.append("global-cold-seeps")
        expected = {f["id"] for f in fields.values() if collection == "polar" and set(f.get("curated_domains", [])) & set(row["domains"])}
        expected |= set(joined)
        require(expected and expected == set(row["fields"]), "Reviewed field classification does not match domains/collection: " + doi)
        if doi not in candidates:
            candidates[doi] = editorial_followup(doi, row, record, regional, library_fields)
        tags = {k: row[k] for k in ("compartments", "topics", "sites")} if joined else {}
        for k, values in tags.items():
            require(values and set(values) <= {x["id"] for x in taxonomy[k]}, f"Invalid {k}: {doi}")
        for label in ("regions", "expedition_ids", "habitats", "methods", "taxa", "processes"):
            require(set(row.get(label, ())) <= concepts, f"Unknown {label} in {doi}")
        key = "FL" + "".join(word.title() for word in row["slug"].split("-"))
        require(key not in keys, "Duplicate citation key: " + key)
        findings = row["findings"]
        require(bool(findings), "No located findings: " + doi)
        basis = "Inspected Methods, Results and the specified primary-source evidence. Field classification follows sampled scope, not discovery terms."
        basis_zh = "已核查方法、结果及指定原始证据。领域归属以实际采样和研究对象为准，不沿用检索词推断。"
        source = {
            "id": sid, "doi": doi, "citation_key": key, "title": one(record["title"]),
            "year": int(bibliographic_date_parts(record)[0]), "collection": collection, "poles": row["poles"],
            "domains": row["domains"], "regions": row.get("regions", []), "expedition_ids": row.get("expedition_ids", []),
            "study_type": row["type"][0], **tags,
            "study_profile": {"spatial_scope": row["scope"][0], "temporal_scope": row["time"][0], "sample_design": row["design"][0],
                              "habitats": row["habitats"], "methods": row["methods"], "measured_or_derived": [f["basis"][0] for f in findings],
                              "focal_taxa": row.get("taxa", []), "focal_processes": row.get("processes", []), "environmental_drivers": []},
            "key_findings": [f["statement"][0] for f in findings], "limitations": [row["limit"][0]],
            "cite_for": [row["use"][0]], "do_not_overcite": [row["limit"][0]], "data_accessions": row.get("accessions", []),
            "curation": {"status": "curated", "basis": basis, "access_level": row["access"], "last_verified": row["reviewed_at"],
                         "evidence_url": row["evidence_url"], "review_packet": row["packet"], "verified_fields": row["fields"]},
        }
        if row.get("first_publication_date"):
            source["curation"].update(first_publication_date=row["first_publication_date"], date_evidence_url=row["date_evidence_url"])
        if row.get("after_discovery_cutoff") is True:
            source["curation"]["after_discovery_cutoff"] = True
        if correction:
            source["curation"]["correction"] = correction
        sources.append(source)
        source_ids.add(sid)
        keys.add(key)
        metadata["records"][doi] = record
        metadata.get("errors", {}).pop(doi, None)
        translations["sources"][sid] = {"title": row["title_zh"], "study_type": row["type"][1],
            "study_profile": {"spatial_scope": row["scope"][1], "temporal_scope": row["time"][1], "sample_design": row["design"][1],
                              "measured_or_derived": [f["basis"][1] for f in findings]},
            "key_findings": [f["statement"][1] for f in findings], "limitations": [row["limit"][1]], "cite_for": [row["use"][1]],
            "do_not_overcite": [row["limit"][1]], "curation_basis": basis_zh, "_source_hash": digest(source_payload(source))}
        for f in findings:
            cid = "claim:fl-" + row["slug"] + "-" + f["id"]
            p = f.get("predicate", "associated_with")
            require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", f["id"]) and cid not in claim_ids and f["object"] in concepts
                    and p in ALLOWED_PREDICATES and f["evidence"] in EVIDENCE_TYPES
                    and all(pair(f.get(k)) for k in ("statement", "basis", "locator")), "Invalid field claim: " + cid)
            claim = {"id": cid, "source_id": sid, "subject": sid, "predicate": p, "object": f["object"],
                     "statement": f["statement"][0], "scope": row["scope"][0], "evidence_type": f["evidence"],
                     "evidence_basis": f["basis"][0], "locator": f["locator"][0],
                     "confidence": "moderate", "confidence_note": row["limit"][0]}
            claims.append(claim)
            claim_ids.add(cid)
            translations["claims"][cid] = {"statement": f["statement"][1], "scope": row["scope"][1], "evidence_basis": f["basis"][1],
                                         "locator": f["locator"][1], "confidence_note": row["limit"][1], "_source_hash": digest(claim_payload(claim))}
        for field in joined:
            candidate = seep_candidates[field].get(doi)
            require(candidate, "Add inspected regional inventory supplement before materializing: " + doi)
            ledger = seep_reviews[field]
            reviews = {r["doi"]: r for r in ledger["reviews"]}
            reviews[doi] = {"doi": doi, "candidate_id": candidate["id"], "source_id": sid, "status": "curated",
                            "reviewed_at": row["reviewed_at"], "metadata_status": "verified", "support_status": "supported_after_narrowing",
                            "access_level": row["access"], "evidence_url": row["evidence_url"], "locator": findings[0]["locator"][0],
                            "reason": row["use"][0], "reason_zh": row["use"][1], **tags,
                            "next_action": "Use the located findings within the stated study scope."}
            if field == "global-cold-seeps":
                reviews[doi]["comparison_role"] = row.get("comparison_role", "regional_comparison")
            ledger["reviews"] = sorted(reviews.values(), key=lambda r: r["doi"])
            ledger["updated_at"] = row["reviewed_at"]
            seep_metadata[field]["records"][doi] = record
            changed.add(field)
        added += 1
    # Resumable with no duplicate sources or claims; existing profiles are not overwritten.
    if added or source_title_changed:
        library["records"] = sorted(candidates.values(), key=lambda item: item["doi"])
        metadata["generated_at"] = max(row["reviewed_at"] for row in packets.values())
        stamp_sources(sources, {item["doi"].lower(): item for item in load_data("sources.json", [])})
        for file, obj in (("sources", sources), ("claims", claims), ("metadata", metadata), ("i18n.zh-CN", translations)):
            dump(DATA / (file + ".json"), obj)
    elif metadata_changed:
        dump(DATA / "metadata.json", metadata)
    for f in sorted(changed):
        dump(DATA / (SEEP_LEDGERS[f] + "_reviews.json"), seep_reviews[f])
        dump(DATA / (SEEP_LEDGERS[f] + "_metadata.json"), seep_metadata[f])
    print(f"{added} newly materialized papers; {len(sources)} atlas sources and {len(claims)} claims.")


def review_status(record, holds):
    if record.get("source_id"):
        return "atlas_profile"
    if record["doi"] in holds:
        return holds[record["doi"]]["decision"]
    if record["publication_stage"] == "preprint":
        return "preprint_version_review"
    if record.get("type") != "journal-article":
        return "other_type_review"
    return "awaiting_full_text_review"


def report(library, packets, holds):
    sources = {s["doi"]: s for s in load_data("sources.json", [])}
    metadata = load_data("metadata.json", {})["records"]
    verified = {d: r for d, r in packets.items() if d in sources}
    require(set(verified) == set(packets), "Materialize all reviewed packets before generating their report")
    fields = {f["id"]: f for f in library["fields"]}
    records = {r["doi"]: r for r in library["records"]}
    claims = {c["id"]: c for c in load_data("claims.json", [])}
    taxonomy = json.loads((ROOT / "config/collections.json").read_text())
    labels = {kind: {entry["id"]: entry["label"] + " / " + entry["zh"] for entry in taxonomy[kind]}
              for kind in ("compartments", "topics", "sites")}
    for doi, row in verified.items():
        source = sources[doi]
        require(source["id"] == records[doi]["source_id"] == "src:fl-" + row["slug"]
                and set(records[doi]["fields"]) == set(row["fields"])
                and source["curation"]["access_level"] == row["access"] in FULL_TEXT, "Field review join differs: " + doi)
        for f in row["findings"]:
            claim = claims["claim:fl-" + row["slug"] + "-" + f["id"]]
            require(claim["source_id"] == source["id"] and claim["statement"] == f["statement"][0]
                    and claim["locator"] == f["locator"][0] and claim["evidence_type"] == f["evidence"], "Claim differs from packet: " + claim["id"])
    totals = Counter(review_status(r, holds) for r in records.values())
    latest = max((row["reviewed_at"] for row in verified.values()), default="—")
    lines = ["# Field full-text review / 领域全文核查", "",
             f"Discovery cutoff: {library['as_of']}; latest field review: {latest}. "
             f"{len(records):,} unique DOI records including later editorial supplements; {len(sources):,} atlas profiles. "
             f"{len(verified)} papers received full-text profiles through this workflow, supporting {sum(len(row['findings']) for row in verified.values())} located claims. "
             "An older atlas profile is not necessarily full-text reviewed.", "",
             "提取以实际核查的期刊原文段落为依据。每个 DOI 只计一次；一篇论文可属于多个经核实领域。"
             "旧档案不会因关联检索记录而自动升级；候选记录及已获取全文均不自动算作已核查。", "",
             "| DOI disposition / DOI 处理状态 | Unique records / 唯一记录 |", "|---|---:|"]
    names = {"atlas_profile": "Linked atlas profile / 已关联图谱档案",
             "preprint_version_review": "Preprint awaiting version review / 预印本待版本核查",
             "other_type_review": "Non-journal record awaiting type/scope review / 非期刊记录待类型或范围核查",
             "awaiting_full_text_review": "Journal record awaiting source review / 期刊记录待原文核查",
             "needs_full_text": "Full text not obtained / 未取得全文",
             "version_check": "Version unresolved / 版本待确认",
             "excluded_scope": "Out of scope / 超出范围"}
    lines.extend(f"| {names[k]} | {v:,} |" for k, v in sorted(totals.items()))
    lines.extend(["", "| Field / 领域 | Verified in this workflow / 本流程已核查 |",
                  "|---|---:|"])
    for fid, f in fields.items():
        lines.append(f"| {f['label']} / {f['zh']} | {sum(fid in row['fields'] for row in verified.values())} |")
    lines.extend(["", "## Evidence profiles / 证据档案", ""])
    for doi, row in sorted(verified.items(), key=lambda kv: (kv[1]["fields"][0], -sources[kv[0]]["year"], kv[0])):
        s = sources[doi]
        lines.extend(["### " + s["title"], "", row["title_zh"], "", reference(s, metadata[doi])[0], "",
                      f"[Atlas profile / 图谱档案](../index.html?source={s['id']}) · [Inspected text / 原文]({row['evidence_url']}) · {row['reviewed_at']}", "",
                      "**Verified classification / 核实归属**: " + "; ".join(f"{fields[f]['label']} / {fields[f]['zh']}" for f in row["fields"]), ""])
        if omitted := records[doi].get("unconfirmed_discovery_fields", {}):
            lines.extend(["Discovery tags not retained / 未沿用的检索标签: " + "; ".join(fields[f]["label"] for f in omitted if f in fields), ""])
        if correction := row.get("correction"):
            lines.extend([f"[Publisher correction / 出版社勘误](https://doi.org/{correction['doi']}) "
                          f"({correction['published']}): {correction['note'][0]} {correction['note'][1]}", ""])
        for kind, label in (("compartments", "Sample compartments / 样品介质"), ("topics", "Topics / 主题"), ("sites", "Sites / 站点")):
            if row.get(kind):
                lines.extend([f"**{label}**: " + "; ".join(labels[kind][v] for v in row[kind]), ""])
        for label, key in (("Scope / 范围", "scope"), ("Sampling / 采样", "time"), ("Methods / 方法", "design"),
                           ("Cite for / 引用用途", "use"), ("Limits / 局限", "limit")):
            lines.extend([f"**{label}**: {row[key][0]}", "", row[key][1], ""])
        for f in row["findings"]:
            lines.extend([f"- **{f['evidence']}**: {f['statement'][0]} ({f['locator'][0]})",
                          f"  {f['statement'][1]}（{f['locator'][1]}）"])
        lines.append("")
        if row.get("accessions"):
            lines.extend(["Data / 数据: " + ", ".join(row["accessions"]), ""])
    if holds:
        lines.extend(["## Deferred or excluded / 暂缓或排除", ""])
        for doi, row in sorted(holds.items()):
            title = records.get(doi, {}).get("title") or row.get("title") or doi
            lines.extend([f"- [{title}](https://doi.org/{doi}) — {names[row['decision']]}; {row['reason'][0]} {row['reason'][1]} "
                          f"[Checked material / 核查材料]({row['evidence_url']})"])
        lines.append("")
    (ROOT / "dist/field-full-text-review.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    refs = sorted(reference(sources[d], metadata[d]) for d in verified)
    (ROOT / "references/field-full-text-apa7.md").write_text("# Full-text curated field papers: APA 7 / 经全文核查的领域文献\n\n" +
        "\n\n".join(r[0] for r in refs) + "\n", encoding="utf-8")
    print("Field-review dispositions:", dict(totals))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--materialize", action="store_true")
    parser.add_argument("--queue", metavar="FIELD")
    parser.add_argument("--limit", type=int, default=25)
    args = parser.parse_args()
    library = json.loads(OUTPUT.read_text())
    packets, holds = load_batches()
    if args.queue:
        require(args.queue in {f["id"] for f in library["fields"]}, "Unknown field")
        rows = [r for r in library["records"] if args.queue in r["fields"] and r.get("type") == "journal-article"
                and review_status(r, holds) == "awaiting_full_text_review" and r["doi"] not in packets]
        rows.sort(key=lambda r: (r["fields"][args.queue]["tier"] == "recent", bool(r.get("pmcid")), r["publication_date"], r["doi"]), reverse=True)
        print(f"{len(rows)} pending journal DOI records in {args.queue}; PMCID is an access lead, not a review.")
        for r in rows[:max(0, args.limit)]:
            print(r["doi"], r.get("pmcid") or "-", r["publication_date"], r["title"], sep="\t")
        return
    if args.materialize:
        materialize(library, packets)
        library = curate_memberships(library)
        write_inventory(OUTPUT, library)
    report(library, packets, holds)


if __name__ == "__main__":
    main()
