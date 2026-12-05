#!/usr/bin/env python3
"""Field-scoped literature library: recent works and highly cited classics.

Discovery runs per field in two tiers. The recent tier keeps every screened
record first published inside the field's rolling window. The classic tier
keeps screened records first published before that window that rank among the
most cited results of at least one field query and meet the field's citation
floor. Curated sources are always listed in their fields.

Records are review candidates only: none becomes a claim or a graph edge.
Provider responses, which can contain publisher abstracts, stay in the ignored
.research-cache. The committed inventory (data/field_library.json) is
abstract-free; `--report-only` regenerates every export from it offline.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from export_cold_seep_references import author_text, one, reference, sentence_case
from update_cold_seep_candidates import plain_text
from update_global_cold_seep_candidates import REGIONS as SEEP_REGIONS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CONFIG = ROOT / "config" / "field_literature.json"
OUTPUT = DATA / "field_library.json"
CACHE_ROOT = ROOT / ".research-cache" / "field-library"
USER_AGENT = "EarthOceanEvidenceAtlas/2.5 (+https://github.com/skate-debug/polar-evidence-atlas)"
EPMC_API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
CROSSREF_API = "https://api.crossref.org/works"
CROSSREF_SELECT = ",".join([
    "DOI", "title", "author", "container-title", "issued", "published", "published-online", "published-print",
    "type", "is-referenced-by-count", "abstract", "volume", "issue", "page", "article-number", "relation", "update-to",
])
PREPRINT_PREFIXES = (
    "10.1101/", "10.21203/", "10.2139/", "10.20944/", "10.64898/", "10.22541/", "10.32942/", "10.31223/",
    "10.5194/egusphere", "10.1002/essoar", "10.7287/peerj.preprints", "10.36227/techrxiv", "10.31219/osf.io",
)
EPMC_NOTICE_TYPES = {"published erratum", "erratum", "retraction of publication", "retraction notice", "comment",
                     "editorial", "news", "expression of concern", "corrected and republished article"}
TIERS = ("recent", "classic", "foundation", "baseline")
AUTHOR_LIMIT = 20  # APA 7 lists 20 names; the stored last author covers longer lists.


# ----------------------------------------------------------------------------
# Dates


def years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def date_string(parts) -> str:
    parts = [int(part) for part in (parts or []) if part not in (None, "")][:3]
    if not parts:
        return ""
    return "-".join(str(value) if index == 0 else str(value).zfill(2) for index, value in enumerate(parts))


def interval(value: str):
    try:
        parts = [int(part) for part in str(value).split("-")]
        if len(parts) >= 3:
            start = end = date(parts[0], parts[1], parts[2])
        elif len(parts) == 2:
            start = date(parts[0], parts[1], 1)
            end = date(parts[0], parts[1], calendar.monthrange(parts[0], parts[1])[1])
        else:
            start, end = date(parts[0], 1, 1), date(parts[0], 12, 31)
        return start, end
    except (ValueError, TypeError, IndexError):
        return None


def first_date(values) -> str:
    """Earliest consistent first-publication date; precise dates win ties."""
    spans = [(interval(value), value) for value in values if value]
    spans = [(span, value) for span, value in spans if span]
    if not spans:
        return ""
    return min(spans, key=lambda item: (item[0][1], item[0][0]))[1]


def precision(value: str) -> str:
    return {3: "day", 2: "month", 1: "year"}.get(len(str(value).split("-")), "unknown") if value else "unknown"


def date_class(value: str, since: date, until: date) -> str:
    span = interval(value)
    if not span:
        return "undated"
    start, end = span
    if start >= since and end <= until:
        return "recent"
    if end < since:
        return "pre-window"
    if start > until:
        return "future"
    return "boundary"


# ----------------------------------------------------------------------------
# Network and cache


class Client:
    def __init__(self, cache_dir: Path, refresh: bool, offline: bool):
        self.cache_dir = cache_dir
        self.refresh = refresh
        self.offline = offline
        self.last_call: dict[str, float] = {}
        self.calls = Counter()
        self.retrieved: set[str] = set()  # UTC dates of every provider response used
        cache_dir.mkdir(parents=True, exist_ok=True)

    def get(self, url: str, gap: float):
        host = urllib.parse.urlparse(url).netloc
        for attempt in range(7):
            wait = gap - (time.monotonic() - self.last_call.get(host, 0.0))
            if wait > 0:
                time.sleep(wait)
            self.last_call[host] = time.monotonic()
            try:
                request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                with urllib.request.urlopen(request, timeout=240) as response:
                    payload = json.load(response)
                self.calls[host] += 1
                return payload
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 6:
                    raise
                retry = exc.headers.get("Retry-After", "")
                time.sleep(float(retry) if retry.isdigit() else min(6 * 2 ** attempt, 180))
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
                if attempt == 6:
                    raise
                time.sleep(min(6 * 2 ** attempt, 180))
        raise RuntimeError("unreachable")

    def path(self, key: str) -> Path:
        return self.cache_dir / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:24] + ".json.gz")

    def cached(self, key: str, fetch):
        path = self.path(key)
        if path.exists() and not self.refresh:
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                wrapper = json.load(handle)
            self.retrieved.add(wrapper["retrieved_at"][:10])
            return wrapper["payload"]
        if self.offline:
            raise SystemExit(f"Offline run is missing a cached provider response: {key}")
        payload = fetch()
        retrieved_at = datetime.now(timezone.utc).isoformat()
        temporary = path.with_suffix(".tmp")
        with gzip.open(temporary, "wt", encoding="utf-8") as handle:
            json.dump({"key": key, "retrieved_at": retrieved_at, "payload": payload}, handle, ensure_ascii=False)
        temporary.replace(path)
        self.retrieved.add(retrieved_at[:10])
        return payload


def slim_epmc(record: dict) -> dict:
    info = record.get("journalInfo", {})
    authors = []
    for author in record.get("authorList", {}).get("author", []):
        if author.get("lastName"):
            authors.append([author["lastName"], author.get("firstName") or author.get("initials", "")])
        elif author.get("collectiveName") or author.get("fullName"):
            authors.append(["", author.get("collectiveName") or author.get("fullName")])
    return {
        "doi": (record.get("doi") or "").strip().lower(),
        "title": plain_text(record.get("title", "")),
        "abstract": plain_text(record.get("abstractText", "")),
        "first_date": record.get("firstPublicationDate") or record.get("electronicPublicationDate") or "",
        "year": record.get("pubYear") or info.get("yearOfPublication") or "",
        "journal": plain_text(info.get("journal", {}).get("title", "") or record.get("journalTitle", "")),
        "volume": info.get("volume", ""), "issue": info.get("issue", ""), "pages": record.get("pageInfo", ""),
        "authors": authors[:AUTHOR_LIMIT] + (authors[-1:] if len(authors) > AUTHOR_LIMIT else []),
        "author_count": len(authors),
        "source": record.get("source", ""),
        "pub_types": [value.lower() for value in record.get("pubTypeList", {}).get("pubType", [])],
        "cited": record.get("citedByCount"),
        "pmid": record.get("pmid", ""), "pmcid": record.get("pmcid", ""),
    }


def slim_crossref(record: dict) -> dict:
    keep = {key: record[key] for key in CROSSREF_SELECT.split(",") if key in record and key != "author"}
    authors = record.get("author", [])
    names = [[author.get("family", ""), author.get("given", "") if author.get("family") else author.get("name") or author.get("literal", "")] for author in authors]
    keep["author"] = names[:AUTHOR_LIMIT] + (names[-1:] if len(names) > AUTHOR_LIMIT else [])
    keep["author_count"] = len(authors)
    keep["abstract"] = plain_text(record.get("abstract", ""))
    return keep


def epmc_search(client: Client, query: str, sort: str, cap: int, page_size: int) -> dict:
    def fetch():
        results, cursor, total = [], "*", 0
        while len(results) < cap:
            params = urllib.parse.urlencode({
                "query": query, "format": "json", "resultType": "core", "pageSize": min(page_size, cap - len(results)),
                "cursorMark": cursor, "sort": sort,
            })
            payload = client.get(f"{EPMC_API}?{params}", gap=0.6)
            total = payload.get("hitCount", 0)
            page = payload.get("resultList", {}).get("result", [])
            results.extend(slim_epmc(item) for item in page)
            following = payload.get("nextCursorMark")
            if not page or not following or following == cursor or len(results) >= total:
                break
            cursor = following
        return {"hits": total, "results": results[:cap]}
    return client.cached(f"epmc|{query}|{sort}|{cap}", fetch)


def crossref_search(client: Client, phrase: str, date_filter: str, rows: int, types: list[str]) -> dict:
    def fetch():
        params = urllib.parse.urlencode({
            "query.bibliographic": phrase,
            "filter": ",".join([date_filter] + [f"type:{value}" for value in types]),
            "rows": rows, "select": CROSSREF_SELECT,
        })
        message = client.get(f"{CROSSREF_API}?{params}", gap=1.1)["message"]
        return {"hits": message.get("total-results", 0), "results": [slim_crossref(item) for item in message.get("items", [])]}
    return client.cached(f"crossref|{phrase}|{date_filter}|{rows}|{','.join(types)}", fetch)


def crossref_batches(client: Client, dois: list[str], store_path: Path, select: str, transform, label: str) -> dict:
    """Fetch Crossref works in DOI-filter batches into a persistent gzip store.

    DOIs Crossref cannot resolve are stored as null. The store keeps each DOI's
    UTC retrieval date under a reserved key so a rebuild reports when its
    citation counts and reference lists were actually read.
    """
    store = {}
    if store_path.exists():
        with gzip.open(store_path, "rt", encoding="utf-8") as handle:
            store = json.load(handle)
    dates = store.pop("__retrieved__", {})
    pending = sorted({doi for doi in dois if doi and doi not in store})
    if pending and client.offline:
        raise SystemExit(f"Offline run is missing Crossref {label} for {len(pending)} DOI(s)")

    def save():
        temporary = store_path.with_suffix(".tmp")
        with gzip.open(temporary, "wt", encoding="utf-8") as handle:
            json.dump({**store, "__retrieved__": dates}, handle, ensure_ascii=False)
        temporary.replace(store_path)

    for start in range(0, len(pending), 40):
        batch = [doi for doi in pending[start:start + 40] if "," not in doi]
        found = {}
        try:
            params = urllib.parse.urlencode({"filter": ",".join("doi:" + doi for doi in batch), "rows": len(batch), "select": select})
            for item in client.get(f"{CROSSREF_API}?{params}", gap=1.1)["message"]["items"]:
                found[item["DOI"].lower()] = transform(item)
        except urllib.error.HTTPError:
            for doi in batch:
                try:
                    item = client.get(f"{CROSSREF_API}/{urllib.parse.quote(doi, safe='')}", gap=1.1)["message"]
                    found[item["DOI"].lower()] = transform(item)
                except urllib.error.HTTPError:
                    continue
        today = datetime.now(timezone.utc).date().isoformat()
        for doi in pending[start:start + 40]:
            store[doi] = found.get(doi)
            dates[doi] = today
        if (start // 40) % 10 == 9:
            save()
            print(f"  Crossref {label}: {min(start + 40, len(pending))}/{len(pending)}", flush=True)
    if pending:
        save()
    missing = sorted(doi for doi in dois if doi in store and doi not in dates)
    if missing:
        raise SystemExit(f"Crossref {label} store lacks retrieval dates for {len(missing)} record(s), e.g. {missing[0]}")
    client.retrieved.update(dates[doi] for doi in dois if doi in store)
    return store


def crossref_lookup(client: Client, dois: list[str], store_path: Path) -> dict:
    return crossref_batches(client, dois, store_path, CROSSREF_SELECT, slim_crossref, "DOI records")


def cited_dois(item: dict) -> list[str] | None:
    cited = sorted({reference["DOI"].strip().lower() for reference in item.get("reference", []) if reference.get("DOI")})
    return cited or None


def crossref_references(client: Client, dois: list[str], store_path: Path) -> dict:
    """DOIs cited by each work, from Crossref's open reference lists (null when none are deposited)."""
    return crossref_batches(client, dois, store_path, "DOI,reference", cited_dois, "reference lists")


# ----------------------------------------------------------------------------
# Screening


class Patterns:
    def __init__(self, config: dict):
        self.raw = config["patterns"]
        self.cache: dict[str, re.Pattern] = {}

    def expand(self, value: str) -> str:
        return re.sub(r"@([a-z_]+)", lambda match: "(?:" + self.raw[match.group(1)] + ")", value)

    def get(self, value: str | None):
        if not value:
            return None
        if value not in self.cache:
            self.cache[value] = re.compile(self.expand(value), re.I)
        return self.cache[value]


def relation_dois(item: dict | None, kind: str) -> list[str]:
    values = []
    for relation in ((item or {}).get("relation") or {}).get(kind, []):
        if relation.get("id-type") == "doi" and relation.get("id"):
            values.append(re.sub(r"^https?://(?:dx\.)?doi\.org/", "", relation["id"].strip(), flags=re.I).lower())
    return values


def is_preprint(doi: str, crossref: dict | None, epmc: dict | None) -> bool:
    return bool(doi.startswith(PREPRINT_PREFIXES) or (crossref or {}).get("type") == "posted-content" or (epmc or {}).get("source") == "PPR")


def is_notice(title: str, crossref: dict | None, epmc: dict | None, patterns: Patterns) -> bool:
    if patterns.get("@notice_title").search(title.strip()):
        return True
    if (crossref or {}).get("update-to"):
        return True
    return bool(set((epmc or {}).get("pub_types", [])) & EPMC_NOTICE_TYPES)


def screen(field: dict, title: str, abstract: str, patterns: Patterns) -> str | None:
    """Return the scope basis, or None when the record is out of field scope."""
    if patterns.get("@exclude_title").search(title):
        return None
    if field.get("exclude") and patterns.get(field["exclude"]).search(title):
        return None
    topic = patterns.get(field.get("topic"))
    geography = patterns.get(field.get("geography"))
    context = patterns.get(field.get("context"))
    topic_title = bool(topic.search(title))
    # A topic absent from the title needs repeated abstract mentions, not one aside.
    topic_abstract = len(topic.findall(abstract)) >= 2 if abstract else False
    if geography:
        geography_title = bool(geography.search(title))
        geography_mentions = len(geography.findall(abstract)) if abstract else 0
        if geography_title and topic_title:
            basis = "title"
        elif geography_title and topic_abstract:
            basis = "title+abstract"
        elif topic_title and geography_mentions >= 2:
            basis = "title+abstract"
        else:
            return None
    elif topic_title:
        basis = "title"
    elif abstract and len(topic.findall(abstract)) >= 2:
        basis = "abstract"
    else:
        return None
    if context and not (context.search(title) or (abstract and context.search(abstract))):
        return None
    if field.get("exclude_scs_only") and scs_only(title + " " + abstract, patterns):
        return None
    return basis


def scs_only(text: str, patterns: Patterns) -> bool:
    return bool(patterns.get("@scs").search(text)) and not any(re.search(rule, text, re.I) for rule in SEEP_REGIONS.values())


def non_research(doi: str, patterns: Patterns) -> bool:
    """Meeting abstracts, magazine news and proceedings series that are not research literature."""
    return bool(patterns.get("@exclude_doi").search(doi))


def foundation_screen(field: dict, title: str, patterns: Patterns) -> str | None:
    """Scope rule for older works the field's recent papers cite repeatedly.

    Their citing papers establish the field connection, so the field topic in the
    title is enough; region names are not required. Software, database and
    method titles are excluded because they are cited across every field.
    """
    if patterns.get("@exclude_title").search(title) or patterns.get("@methods_title").search(title):
        return None
    if field.get("exclude") and patterns.get(field["exclude"]).search(title):
        return None
    if not patterns.get(field.get("foundation_topic") or field.get("topic")).search(title):
        return None
    context = patterns.get(field.get("context"))
    if context and not context.search(title):
        return None
    if field.get("exclude_scs_only") and scs_only(title, patterns):
        return None
    return "field citations"


def facets(field: dict, text: str, config: dict, patterns: Patterns) -> list[str]:
    return [facet for facet in field.get("facets", []) if patterns.get(config["facets"][facet]["pattern"]).search(text)]


def repair_text(value: str) -> str:
    """Undo UTF-8 text that a publisher deposited after decoding it as Windows-1252 ("LÃ³pez")."""
    if not value or not any(marker in value for marker in ("Ã", "â€", "Â")):
        return value
    for codec in ("cp1252", "latin-1"):
        try:
            return value.encode(codec).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return value


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def normalized_title(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


# ----------------------------------------------------------------------------
# Joins


def load_data(name: str, fallback):
    path = DATA / name
    if not path.exists():
        path = DATA / "public" / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else fallback


def ledgers() -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = defaultdict(dict)
    for review in load_data("candidate_reviews.json", {"reviews": []})["reviews"]:
        doi = (review.get("resolved_doi") or review.get("doi") or "").lower()
        if doi:
            result[doi]["polar"] = review.get("decision", "")
    for name, key in (("cold_seep_reviews.json", "scs"), ("global_cold_seep_reviews.json", "global")):
        for review in load_data(name, {"reviews": []})["reviews"]:
            result[review["doi"].lower()][key] = review.get("status", "")
    for name in ("arctic_voyage_candidates.json", "arctic_voyage_archive.json"):
        for item in load_data(name, {"candidates": []})["candidates"]:
            result[item["doi"].lower()].setdefault("arctic_voyage", item.get("status", ""))
    return result


def curated_by_field(fields: list[dict], sources: list[dict]) -> dict[str, list[dict]]:
    global_curated = {item["doi"].lower() for item in load_data("global_cold_seep_reviews.json", {"reviews": []})["reviews"] if item.get("status") == "curated"}
    result = defaultdict(list)
    for field in fields:
        for source in sources:
            collection = source.get("collection") or "polar"
            if field.get("curated_domains") and collection == "polar" and set(source["domains"]) & set(field["curated_domains"]):
                result[field["id"]].append(source)
            elif collection in field.get("curated_collections", []):
                result[field["id"]].append(source)
            elif "global-cold-seeps" in field.get("curated_collections", []) and source["doi"].lower() in global_curated:
                result[field["id"]].append(source)
    return result


# ----------------------------------------------------------------------------
# Discovery


def discover(config: dict, client: Client, selected: set[str] | None) -> dict:
    as_of = date.fromisoformat(config["as_of"])
    patterns = Patterns(config)
    provider = config["providers"]
    fields = [field for field in config["fields"] if not selected or field["id"] in selected]
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    source_by_doi = {source["doi"].lower(): source for source in sources}
    curated = curated_by_field(fields, sources)
    windows = {}
    for field in fields:
        since = years_before(as_of, field["recent_years"])
        windows[field["id"]] = (since, as_of)

    # Pass 1: Europe PMC (title/abstract boolean queries with abstracts for screening).
    epmc: dict[str, dict] = {}
    retrieved: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))  # field -> doi -> query keys
    logs: dict[str, list] = defaultdict(list)
    screening = {field["id"]: Counter() for field in fields}
    for field in fields:
        since, until = windows[field["id"]]
        classic_before = (since - timedelta(days=1)).isoformat()
        for query in field.get("europe_pmc", []):
            key = "epmc:" + query["id"]
            for mode, expression, sort, cap in (
                ("classic", f"({query['query']}) AND FIRST_PDATE:[1800-01-01 TO {classic_before}]", "CITED desc", provider["europe_pmc"]["classic_depth"]),
                ("recent", f"({query['query']}) AND FIRST_PDATE:[{since.isoformat()} TO {until.isoformat()}]", "P_PDATE_D desc", provider["europe_pmc"]["recent_cap"]),
            ):
                result = epmc_search(client, expression, sort, cap, provider["europe_pmc"]["page_size"])
                with_doi = 0
                for record in result["results"]:
                    if not record["doi"]:
                        screening[field["id"]]["no_doi"] += 1
                        continue
                    with_doi += 1
                    previous = epmc.get(record["doi"])
                    if not previous or len(record.get("abstract", "")) > len(previous.get("abstract", "")):
                        epmc[record["doi"]] = record
                    retrieved[field["id"]][record["doi"]].add(key)
                logs[field["id"]].append({"key": key, "provider": "Europe PMC", "mode": mode, "query": query["query"], "sort": sort,
                                          "hits": result["hits"], "retrieved": len(result["results"]), "with_doi": with_doi})
                print(f"{field['id']} {key} {mode}: {result['hits']} hits, {len(result['results'])} retrieved", flush=True)

    # Pass 2: Crossref relevance retrieval. Items are kept only when they pass the
    # field screen, using any Europe PMC abstract for the same DOI.
    crossref: dict[str, dict] = {}
    types = provider["crossref"]["types"]
    excluded_series: dict[str, set] = defaultdict(set)
    for field in fields:
        since, until = windows[field["id"]]
        classic_before = (since - timedelta(days=1)).isoformat()
        for phrase in field.get("crossref", []):
            key = "crossref:" + slug(phrase)
            for mode, date_filter in (
                ("classic", f"until-pub-date:{classic_before}"),
                ("recent", f"from-pub-date:{since.isoformat()},until-pub-date:{until.isoformat()}"),
            ):
                result = crossref_search(client, phrase, date_filter, provider["crossref"]["rows"], types)
                kept = 0
                for item in result["results"]:
                    doi = item.get("DOI", "").lower()
                    if not doi:
                        continue
                    title = one(item.get("title"))
                    abstract = max(item.get("abstract", ""), epmc.get(doi, {}).get("abstract", ""), key=len)
                    if not screen(field, title, abstract, patterns):
                        continue
                    if non_research(doi, patterns):
                        excluded_series[field["id"]].add(doi)
                        continue
                    kept += 1
                    crossref[doi] = item
                    retrieved[field["id"]][doi].add(key)
                logs[field["id"]].append({"key": key, "provider": "Crossref", "mode": mode, "query": phrase, "sort": "relevance",
                                          "hits": result["hits"], "retrieved": len(result["results"]), "screened_in": kept})
                print(f"{field['id']} {key} {mode}: {len(result['results'])} retrieved, {kept} screened in", flush=True)

    # Pass 3: resolve Crossref records (citation counts, version-of-record metadata).
    # Europe PMC hits are pre-screened so off-scope records cost no lookups.
    store = client.cache_dir / "crossref-doi-records.json.gz"
    imported: dict[str, list[dict]] = {}
    for field in fields:
        if field.get("import_inventory"):
            imported[field["id"]] = [item for item in load_data(field["import_inventory"], {"candidates": []})["candidates"] if item.get("doi")]
    supplements = {field["id"]: [doi.lower() for doi in field.get("supplement_dois", [])] for field in fields}
    needed = {doi for field in fields for doi in retrieved[field["id"]]
              if doi in epmc and not non_research(doi, patterns) and screen(field, epmc[doi]["title"], epmc[doi]["abstract"], patterns)}
    needed |= {source["doi"].lower() for items in curated.values() for source in items}
    needed |= {item["doi"].lower() for items in imported.values() for item in items}
    needed |= {doi for items in supplements.values() for doi in items}

    def resolve(dois) -> set[str]:
        """Add Crossref records for these DOIs; returns the DOIs that gained one."""
        lookup = crossref_lookup(client, sorted(set(dois) - set(crossref)), store)
        added = set()
        for doi in dois:
            if lookup.get(doi) and doi not in crossref:
                crossref[doi] = lookup[doi]
                added.add(doi)
        return added

    resolve(needed)
    # A retrieved preprint brings in its version of record, which inherits the
    # preprint's query matches; the preprint later collapses into it.
    via_version: dict[str, dict[str, str]] = defaultdict(dict)  # field -> version of record -> preprint
    for field in fields:
        for doi in list(retrieved[field["id"]]):
            item = crossref.get(doi)
            if item and is_preprint(doi, item, epmc.get(doi)):
                for target in relation_dois(item, "is-preprint-of"):
                    via_version[field["id"]].setdefault(target, doi)
    resolve({target for items in via_version.values() for target in items})
    for fid, items in via_version.items():
        for target, preprint in items.items():
            if target in crossref:
                retrieved[fid][target] |= retrieved[fid][preprint]
    metadata = load_data("metadata.json", {"records": {}})["records"]
    inventory_by_doi = {item["doi"].lower(): item for items in imported.values() for item in items}
    anomalies = {item["doi"].lower(): item["reason"] for item in config.get("citation_anomalies", [])}

    # Pass 4: assemble records and field memberships.
    records: dict[str, dict] = {}
    memberships: dict[str, dict[str, dict]] = defaultdict(dict)  # doi -> field -> entry
    pre_window: dict[str, dict[str, dict]] = defaultdict(dict)  # field -> doi -> data for ranking

    def base_record(doi: str) -> dict:
        if doi in records:
            return records[doi]
        cr, ep = crossref.get(doi), epmc.get(doi)
        source = source_by_doi.get(doi)
        meta = metadata.get(doi, {})
        inventory = inventory_by_doi.get(doi, {})
        title = one((cr or {}).get("title")) or (ep or {}).get("title") or (source or {}).get("title") or one(meta.get("title")) or plain_text(inventory.get("title", ""))
        dates = [(ep or {}).get("first_date", ""), inventory.get("publication_date", "")]
        for key in ("published-online", "published-print", "published", "issued"):
            dates.append(date_string(((cr or {}).get(key) or {}).get("date-parts", [[]])[0]))
        if not cr and meta:
            dates.append(date_string(meta.get("issued", {}).get("date-parts", [[]])[0]))
        published = first_date(dates) or str((source or {}).get("year") or inventory.get("year") or "")
        issued = date_string(((cr or {}).get("issued") or {}).get("date-parts", [[]])[0]) or date_string(meta.get("issued", {}).get("date-parts", [[]])[0])
        year_match = re.search(r"\d{4}", " ".join(str(value) for value in (issued, (ep or {}).get("year"), published, (source or {}).get("year"), inventory.get("year")) if value))
        year = int(year_match.group(0)) if year_match else None
        authors = (cr or {}).get("author") or (ep or {}).get("authors") or []
        if not authors and meta.get("author"):
            authors = [[author.get("family", ""), author.get("given", "") if author.get("family") else author.get("literal") or author.get("name", "")] for author in meta["author"]]
            authors = authors[:AUTHOR_LIMIT] + (authors[-1:] if len(authors) > AUTHOR_LIMIT else [])
        if not authors and inventory.get("authors"):
            authors = [["", name] for name in inventory["authors"][:AUTHOR_LIMIT]]
        title = repair_text(title)
        authors = [[repair_text(family), repair_text(given)] for family, given in authors]
        record = {
            "doi": doi, "title": title, "year": year,
            "publication_date": published, "publication_date_precision": precision(published),
            "type": (cr or {}).get("type") or ("posted-content" if (ep or {}).get("source") == "PPR" else "journal-article"),
            "publication_stage": "preprint" if is_preprint(doi, cr, ep) else "journal_record",
            "authors": authors, "author_count": (cr or {}).get("author_count") or (ep or {}).get("author_count") or len(authors),
            "journal": repair_text(one((cr or {}).get("container-title")) or (ep or {}).get("journal") or one(meta.get("container-title")) or inventory.get("journal", "")),
            "volume": str((cr or {}).get("volume") or (ep or {}).get("volume") or meta.get("volume") or ""),
            "issue": str((cr or {}).get("issue") or (ep or {}).get("issue") or meta.get("issue") or ""),
            "pages": str((cr or {}).get("page") or (ep or {}).get("pages") or meta.get("page") or ""),
            "article_number": str((cr or {}).get("article-number") or ""),
            "citations": {"crossref": (cr or {}).get("is-referenced-by-count"), "europe_pmc": (ep or {}).get("cited")},
            "pmid": (ep or {}).get("pmid", ""), "pmcid": (ep or {}).get("pmcid", ""),
            "crossref_resolved": bool(cr),
            "preprint_of": relation_dois(cr, "is-preprint-of"),
            "notice": is_notice(title, cr, ep, patterns) if title else False,
        }
        if doi in anomalies:
            record["citation_anomaly"] = anomalies[doi]
        records[doi] = record
        return record

    def citation_value(record: dict) -> int:
        """Citation count used by the classic rules; documented matching artifacts count as zero."""
        if record.get("citation_anomaly"):
            return 0
        values = record["citations"]
        return values["crossref"] if values["crossref"] is not None else (values["europe_pmc"] or 0)

    def abstract_of(doi: str) -> str:
        return max((crossref.get(doi) or {}).get("abstract", ""), (epmc.get(doi) or {}).get("abstract", ""), key=len)

    # Pass 4a: screen and date the records each field's queries retrieved.
    for field in fields:
        fid = field["id"]
        since, until = windows[fid]
        stats = screening[fid]
        stats["non_research_series"] += len(excluded_series[fid] - set(retrieved[fid]))
        for doi, keys in retrieved[fid].items():
            stats["retrieved"] += 1
            if non_research(doi, patterns):
                stats["non_research_series"] += 1
                continue
            record = base_record(doi)
            if not record["title"]:
                stats["untitled"] += 1
                continue
            if record["notice"]:
                stats["notices"] += 1
                continue
            abstract = abstract_of(doi)
            basis = screen(field, record["title"], abstract, patterns)
            provenance = ["field query"]
            if doi in via_version.get(fid, {}):
                provenance.append("version of record of a retrieved preprint")
                basis = basis or "version of record"
            if not basis:
                stats["out_of_scope"] += 1
                continue
            klass = date_class(record["publication_date"], since, until)
            entry = {"basis": basis, "queries": sorted(keys), "provenance": provenance,
                     "facets": facets(field, record["title"] + " " + abstract, config, patterns)}
            if klass == "recent":
                entry["tier"] = "recent"
                memberships[doi][fid] = entry
            elif klass == "pre-window":
                if record["publication_stage"] == "preprint":
                    stats["older_preprints"] += 1
                    continue
                pre_window[fid][doi] = entry
            else:
                stats[f"{klass}_dates"] += 1

    # Pass 4b: local citations. The reference lists of each field's recent journal
    # records show which works the field builds on, including classics whose titles
    # lack the field's terms or that the bounded searches rank too low.
    def additions_for(field: dict) -> list[tuple[str, str]]:
        fid = field["id"]
        items = [(source["doi"].lower(), "curated source") for source in curated.get(fid, [])]
        items += [(doi, "explicit supplement") for doi in supplements.get(fid, [])]
        items += [(item["doi"].lower(), "collection inventory") for item in imported.get(fid, [])]
        return items

    citing = {}
    for field in fields:
        fid = field["id"]
        dois = {doi for doi in memberships if memberships[doi].get(fid, {}).get("tier") == "recent"}
        dois |= {doi for doi, _ in additions_for(field)
                 if base_record(doi)["title"] and date_class(records[doi]["publication_date"], *windows[fid]) == "recent"}
        citing[fid] = sorted(doi for doi in dois if records[doi]["publication_stage"] != "preprint" and not non_research(doi, patterns))
    references = crossref_references(client, sorted({doi for dois in citing.values() for doi in dois}),
                                     client.cache_dir / "crossref-references.json.gz")
    local: dict[str, Counter] = {}
    for field in fields:
        counts, with_lists = Counter(), 0
        for doi in citing[field["id"]]:
            if references.get(doi):
                with_lists += 1
                counts.update(set(references[doi]) - {doi})
        local[field["id"]] = counts
        field["_local"] = {"citing_recent_works": len(citing[field["id"]]), "with_reference_lists": with_lists}
    gained = resolve({doi for field in fields for doi, count in local[field["id"]].items()
                      if count >= min(field["classic_min_local_citations"], field["recent_min_local_citations"]) and not non_research(doi, patterns)})
    # Records first assembled from Europe PMC alone are rebuilt with their new Crossref metadata.
    for doi in sorted(gained & set(records)):
        del records[doi]
        base_record(doi)

    # Pass 4c: classic rules, editorial additions, version collapse and ranks.
    for field in fields:
        fid = field["id"]
        since, until = windows[fid]
        stats = screening[fid]
        floor, threshold, recent_threshold = field["classic_min_citations"], field["classic_min_local_citations"], field["recent_min_local_citations"]
        # Query rule: rank among the screened pre-window records of at least one query.
        by_query = defaultdict(list)
        for doi, entry in pre_window[fid].items():
            for key in entry["queries"]:
                by_query[key].append(doi)
        best_rank = {}
        for key, dois in by_query.items():
            for rank, doi in enumerate(sorted(dois, key=lambda value: (-citation_value(records[value]), value)), 1):
                best_rank[doi] = min(rank, best_rank.get(doi, rank))
        for doi, entry in pre_window[fid].items():
            if citation_value(records[doi]) < floor:
                stats["older_below_classic_rule"] += 1
                continue
            if best_rank[doi] <= field["classic_top_per_query"]:
                entry["query_rank"] = best_rank[doi]
            elif local[fid].get(doi, 0) >= threshold:
                entry["provenance"].append("cited by recent field papers")
            else:
                stats["older_below_classic_rule"] += 1
                continue
            entry["tier"] = "classic"
            memberships[doi][fid] = entry
        # Local-citation rule for works the queries did not admit: older works become
        # classics under the foundation screen; in-window works must pass the field
        # screen, so a lower count admits them to the recent tier.
        for doi, count in local[fid].items():
            if (count < min(threshold, recent_threshold) or doi in pre_window[fid] or fid in memberships.get(doi, {})
                    or doi not in crossref or non_research(doi, patterns)):
                continue
            record = base_record(doi)
            if not record["title"] or record["notice"] or record["publication_stage"] == "preprint":
                continue
            klass = date_class(record["publication_date"], since, until)
            abstract = abstract_of(doi)
            basis = screen(field, record["title"], abstract, patterns)
            if klass == "pre-window" and count >= threshold:
                if citation_value(record) < floor:
                    continue
                if basis:
                    tier = "classic"
                else:
                    # Region-free foundations the field relies on form their own tier.
                    basis = foundation_screen(field, record["title"], patterns)
                    if not basis:
                        continue
                    tier = "foundation"
            elif klass == "recent" and basis and count >= recent_threshold:
                tier = "recent"
            else:
                continue
            memberships[doi][fid] = {"tier": tier, "basis": basis, "queries": [], "provenance": ["cited by recent field papers"],
                                     "facets": facets(field, record["title"] + " " + abstract, config, patterns)}
            stats[f"local_citation_{tier}"] += 1

        # Curated sources, explicit supplements and imported collection inventories.
        for doi, origin in additions_for(field):
            if origin == "collection inventory" and non_research(doi, patterns):
                stats["non_research_series"] += 1
                continue
            record = base_record(doi)
            if not record["title"]:
                screening[fid]["unresolved_additions"] += 1
                continue
            entry = memberships[doi].get(fid)
            if entry:
                if origin not in entry["provenance"]:
                    entry["provenance"].append(origin)
                continue
            klass = date_class(record["publication_date"], since, until)
            if origin == "collection inventory" and klass != "recent":
                screening[fid]["inventory_outside_window"] += 1
                continue
            if origin != "collection inventory" and klass in ("boundary", "future", "undated"):
                klass = "recent" if record["year"] and record["year"] >= since.year else "pre-window"
            tier = "recent" if klass == "recent" else ("classic" if citation_value(record) >= field["classic_min_citations"] else "baseline")
            memberships[doi][fid] = {"tier": tier, "basis": "editorial" if origin != "collection inventory" else "collection screen",
                                     "queries": [], "provenance": [origin], "facets": facets(field, record["title"], config, patterns)}

        # Collapse preprints whose version of record is listed in the same field,
        # then identical titles (prefer the journal record, then citations).
        members = [doi for doi in memberships if fid in memberships[doi]]
        listed = set(members)
        collapsed = []
        for doi in members:
            successor = next((value for value in records[doi]["preprint_of"] if value in listed), None)
            if successor:
                collapsed.append({"field": fid, "doi": doi, "kept_doi": successor, "basis": "Crossref is-preprint-of relation"})
                memberships[doi].pop(fid)
        groups = defaultdict(list)
        for doi in members:
            if fid in memberships[doi]:
                groups[normalized_title(records[doi]["title"])].append(doi)
        for dois in groups.values():
            if len(dois) < 2:
                continue
            keep = max(dois, key=lambda value: (records[value]["publication_stage"] != "preprint", value in source_by_doi, citation_value(records[value]), value))
            for doi in dois:
                if doi != keep:
                    collapsed.append({"field": fid, "doi": doi, "kept_doi": keep, "basis": "identical normalized title"})
                    memberships[doi].pop(fid)
        screening[fid]["collapsed_versions"] += len(collapsed)
        field["_collapsed"] = collapsed

        for doi, count in local[fid].items():
            entry = memberships.get(doi, {}).get(fid)
            if entry:
                entry["local_citations"] = count
        # Field-level ranks: classics by citations, foundations by how many recent
        # field papers cite them; then what each query contributed.
        classics = sorted((doi for doi in memberships if memberships[doi].get(fid, {}).get("tier") == "classic"), key=lambda value: (-citation_value(records[value]), value))
        for rank, doi in enumerate(classics, 1):
            memberships[doi][fid]["rank"] = rank
        foundations = sorted((doi for doi in memberships if memberships[doi].get(fid, {}).get("tier") == "foundation"),
                             key=lambda value: (-local[fid].get(value, 0), -citation_value(records[value]), value))
        for rank, doi in enumerate(foundations, 1):
            memberships[doi][fid]["rank"] = rank
        listed = Counter((key, memberships[doi][fid]["tier"]) for doi in memberships if fid in memberships[doi] for key in memberships[doi][fid]["queries"])
        for log in logs[fid]:
            log["listed"] = listed.get((log["key"], "classic" if log["mode"] == "classic" else "recent"), 0)

    # Pass 5: status joins.
    joins = ledgers()
    output_records = []
    for doi, fields_for_record in memberships.items():
        if not fields_for_record:
            continue
        record = {key: value for key, value in records[doi].items() if key not in {"preprint_of", "notice"}}
        if records[doi]["publication_stage"] == "preprint" and records[doi]["preprint_of"]:
            record["version_of_record"] = records[doi]["preprint_of"]
        record["fields"] = {fid: {key: entry[key] for key in ("tier", "rank", "query_rank", "local_citations", "basis", "facets", "queries", "provenance") if key in entry}
                            for fid, entry in sorted(fields_for_record.items())}
        source = source_by_doi.get(doi)
        ledger = {key: value for key, value in joins.get(doi, {}).items() if value}
        record["status"] = "curated" if source else ("screened" if any(value not in ("awaiting_source_review", "unreviewed", "") for value in ledger.values()) else "awaiting_screening")
        record["source_id"] = source["id"] if source else None
        record["ledgers"] = ledger
        output_records.append(record)
    output_records.sort(key=lambda item: item["doi"])
    field_meta = []
    for field in fields:
        fid = field["id"]
        since, until = windows[fid]
        tiers = Counter(record["fields"][fid]["tier"] for record in output_records if fid in record["fields"])
        field_meta.append({
            "id": fid, "label": field["label"], "zh": field["zh"], "collection": field["collection"],
            "since": since.isoformat(), "until": until.isoformat(), "classic_before": since.isoformat(),
            "classic_min_citations": field["classic_min_citations"], "classic_top_per_query": field["classic_top_per_query"],
            "classic_min_local_citations": field["classic_min_local_citations"], "recent_min_local_citations": field["recent_min_local_citations"],
            "local_citations": field.pop("_local", {}),
            "counts": {tier: tiers.get(tier, 0) for tier in TIERS},
            "curated": sum(1 for record in output_records if fid in record["fields"] and record["status"] == "curated"),
            "screening": dict(sorted(screening[fid].items())),
            "queries": logs[fid],
        })
    retrieved = {"from": min(client.retrieved), "to": max(client.retrieved)} if client.retrieved else None
    span = f"{retrieved['from']} to {retrieved['to']}" if retrieved and retrieved["from"] != retrieved["to"] else (retrieved or {}).get("from", config["as_of"])
    return {
        "schema_version": "1.0",
        "as_of": config["as_of"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "retrieved": retrieved,
        "policy": config["policy"],
        "classic_rule": config["classic_rule"],
        "citation_metric": f"Crossref is-referenced-by-count as retrieved ({span}, UTC); Europe PMC citedByCount is retained where available. Counts differ between indexes and are not field-normalized.",
        "fields": field_meta,
        "records": output_records,
        "collapsed_versions": [item for field in fields for item in field.pop("_collapsed", [])],
        "citation_anomalies": [{"doi": doi, "title": record["title"], "citations": record["citations"], "reason": record["citation_anomaly"]}
                               for doi, record in sorted(records.items()) if record.get("citation_anomaly")],
        "provider_calls": dict(client.calls),
    }


def write_inventory(path: Path, payload: dict) -> None:
    """Indented metadata with one compact record per line: valid JSON that stays small and diffs per record."""
    head = json.dumps({key: value for key, value in payload.items() if key != "records"}, ensure_ascii=False, indent=2)
    rows = ",\n".join("    " + json.dumps(record, ensure_ascii=False, separators=(",", ":")) for record in payload["records"])
    text = head[:-2] + ',\n  "records": [' + ("\n" + rows + "\n  " if rows else "") + "]\n}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def carry_forward(payload: dict, previous: dict) -> dict:
    """Keep earlier discovery dates; retain records a bounded search no longer ranks."""
    as_of = date.fromisoformat(payload["as_of"])
    old = {item["doi"]: item for item in previous.get("records", [])}
    current = {item["doi"]: item for item in payload["records"]}
    windows = {field["id"]: (date.fromisoformat(field["since"]), as_of) for field in payload["fields"]}
    for doi, item in current.items():
        prior = old.get(doi, {})
        item["first_discovered_at"] = prior.get("first_discovered_at", payload["as_of"])
        item["last_seen_at"] = payload["as_of"]
        if prior.get("unconfirmed_discovery_fields"):
            item["unconfirmed_discovery_fields"] = prior["unconfirmed_discovery_fields"]
    for doi, prior in old.items():
        for fid, entry in prior.get("fields", {}).items():
            if fid not in windows or (doi in current and fid in current[doi]["fields"]):
                continue
            klass = date_class(prior.get("publication_date", ""), *windows[fid])
            reviewed_after_cutoff = klass == "future" and "verified after discovery cutoff" in entry.get("provenance", [])
            if (entry["tier"] == "recent" and (klass == "recent" or reviewed_after_cutoff)) or entry["tier"] in ("classic", "foundation", "baseline"):
                target = current.setdefault(doi, {**{key: value for key, value in prior.items() if key != "fields"}, "fields": {}})
                target["fields"][fid] = {**entry, "retained_from": prior.get("last_seen_at")}
    payload["records"] = sorted(current.values(), key=lambda item: item["doi"])
    for field in payload["fields"]:
        tiers = Counter(record["fields"][field["id"]]["tier"] for record in payload["records"] if field["id"] in record["fields"])
        field["counts"] = {tier: tiers.get(tier, 0) for tier in TIERS}
        field["curated"] = sum(1 for record in payload["records"] if field["id"] in record["fields"] and record["status"] == "curated")
    return payload


# ----------------------------------------------------------------------------
# Reports


def curate_memberships(payload: dict) -> dict:
    """Join source IDs and apply only explicit, source-reviewed field placements."""
    sources = {item["doi"]: item for item in load_data("sources.json", [])}
    fields = {f["id"]: f for f in payload["fields"]}
    joins = ledgers()
    for row in payload["records"]:
        doi = row["doi"]
        source = sources.get(doi)
        if not source:
            continue
        row.update(status="curated", source_id=source["id"], ledgers=joins.get(doi, {}))
        reviewed = source["curation"].get("verified_fields")
        if not reviewed:
            continue
        approved = set(reviewed) & set(fields)
        # A field-limited discovery export may not contain a reviewed field.
        if not approved:
            continue
        if first_day := source["curation"].get("first_publication_date"):
            row.update(publication_date=first_day, publication_date_precision="day")
        prior = dict(row.get("unconfirmed_discovery_fields", {}))
        for fid in sorted(set(row["fields"]) - approved):
            prior.setdefault(fid, row["fields"].pop(fid))
        if prior:
            row["unconfirmed_discovery_fields"] = prior
        for fid in sorted(approved):
            field = fields[fid]
            if fid not in row["fields"]:
                when = date_class(row["publication_date"], date.fromisoformat(field["since"]), date.fromisoformat(field["until"]))
                row["fields"][fid] = {"tier": "baseline" if when == "pre-window" else "recent",
                                      "basis": "editorial", "queries": [], "facets": [], "provenance": ["curated source"]}
            entry = row["fields"][fid]
            if "curated source" not in entry["provenance"]:
                entry["provenance"].append("curated source")
            entry["scope_review"] = "verified_full_text"
        row["fields"] = dict(sorted(row["fields"].items()))
    for fid, field in fields.items():
        members = [r for r in payload["records"] if fid in r["fields"]]
        counts = Counter(r["fields"][fid]["tier"] for r in members)
        field["counts"] = {tier: counts.get(tier, 0) for tier in TIERS}
        field["curated"] = sum(r["status"] == "curated" for r in members)
    return payload


def citations(record: dict):
    value = record["citations"].get("crossref")
    return value if value is not None else record["citations"].get("europe_pmc")


def shown(value) -> str:
    return "—" if value is None else str(value)


def per_year(record: dict, as_of: date):
    value = citations(record)
    if value is None or not record.get("year"):
        return ""
    return round(value / max(1, as_of.year - int(record["year"]) + 1), 1)


def first_author(record: dict) -> str:
    if not record["authors"]:
        return ""
    family, given = record["authors"][0]
    return family or given


POLAR_PROPER_NOUNS = [
    "Antarctic Circumpolar Current", "Antarctic Bottom Water", "Antarctic Intermediate Water", "Circumpolar Deep Water", "Antarctic Peninsula",
    "West Antarctic Ice Sheet", "East Antarctic Ice Sheet", "Antarctic Ice Sheet", "Greenland Ice Sheet", "Southern Annular Mode", "Arctic Oscillation",
    "North Atlantic Oscillation", "Atlantic Meridional Overturning Circulation", "Southern Hemisphere", "Northern Hemisphere", "East Antarctica",
    "West Antarctica", "Antarctica", "Lake Vostok", "Vostok", "McMurdo Dry Valleys", "McMurdo Sound", "McMurdo Ice Shelf", "McMurdo", "Dry Valleys",
    "Ross Ice Shelf", "Ross Island", "Ross Sea", "Weddell Sea", "Amundsen Sea", "Bellingshausen Sea", "Drake Passage", "Scotia Sea", "Prydz Bay",
    "Kerguelen", "South Georgia", "South Shetland Islands", "King George Island", "Signy Island", "Adélie", "Adelie", "Pine Island", "Thwaites",
    "Totten", "Larsen", "Filchner", "Ronne", "Wilkes Land", "Vestfold Hills", "Ace Lake", "Organic Lake", "Dome C", "Dome Fuji", "Macquarie Island",
    "Marion Island", "Lake Whillans", "East Siberian Arctic Shelf", "East Siberian Sea", "Siberia", "Siberian", "Alaska", "Alaskan", "Canada Basin",
    "Canadian Arctic Archipelago", "Canadian", "Canada", "Russia", "Russian", "Iceland", "Nordic Seas", "Kara Sea", "Lomonosov Ridge", "Amerasia Basin",
    "Eurasian Basin", "Eurasia Basin", "Makarov Basin", "Yermak Plateau", "Hudson Bay", "Disko Bay", "Ny-Ålesund", "Toolik Lake", "Beaufort Gyre",
    "Transpolar Drift", "Atlantic Water", "Pacific Water", "North Atlantic", "North Pacific", "Labrador Sea", "Greenland Sea", "Norwegian Sea",
    "Bering Strait", "Isfjorden", "Eocene", "Oligocene", "Pliocene", "Last Glacial Maximum", "Mars", "Tara Oceans", "Polarstern",
]
POLAR_GENERA = [
    "Phaeocystis", "Fragilariopsis", "Micromonas", "Euphausia", "Calanus", "Pseudomonas", "Polaribacter", "Psychrobacter", "Colwellia", "Shewanella",
    "Nitrosopumilus", "Chaetoceros", "Thalassiosira", "Emiliania", "Synechococcus", "Prochlorococcus", "Pelagibacter", "Halomonas", "Flavobacterium",
    "Methanococcoides", "Halorubrum", "Pygoscelis", "Aptenodytes", "Arctocephalus", "Mirounga", "Leptonychotes", "Salvelinus", "Boreogadus",
    "Chionodraco", "Notothenia", "Dissostichus", "Nitzschia", "Navicula", "Chlamydomonas", "Sanguina", "Ancylonema", "Cryomyces", "Rhodotorula",
    "Mrakia", "Pithovirus", "Mollivirus", "Aspergillus", "Penicillium", "Staphylococcus", "Bathymodiolus", "Calyptogena", "Lamellibrachia",
    "Riftia", "Beggiatoa", "Thiomargarita", "Methanosarcina", "Methanoperedens", "Desulfosarcina", "Desulfococcus", "Methylococcus", "Methylobacter",
    "Branchinecta",
]
NOT_EPITHETS = {"and", "or", "in", "of", "from", "with", "virus", "viruses", "sp", "spp", "strain", "strains", "isolates", "species", "genome",
                "genomes", "populations", "communities", "bloom", "blooms", "cells", "limpet", "the", "to", "at", "on", "by", "for", "as", "is", "are"}


def apa_title(title: str) -> str:
    """APA sentence case that respects polar proper nouns and binomials."""
    words = re.findall(r"[A-Za-zÀ-ÿ][\wÀ-ÿ'’-]*", title)
    after_first = [word for index, word in enumerate(words) if index and not (len(word) > 1 and word.isupper())]
    capitalized = sum(word[0].isupper() for word in after_first)
    if title.upper() == title or (after_first and capitalized / len(after_first) > 0.35):
        result = sentence_case(title.lower() if title.upper() == title else title)
        for term in sorted(POLAR_PROPER_NOUNS, key=len, reverse=True):
            result = re.sub(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", term, result, flags=re.I)
        for genus in POLAR_GENERA:
            result = re.sub(r"(?<![A-Za-z*])" + genus + r"(?![A-Za-z*])", genus, result, flags=re.I)
    else:
        result = one(title)
        result = result[:1].upper() + result[1:]
        result = re.sub(r"(:\s+)([a-z])", lambda match: match.group(1) + match.group(2).upper(), result)
    for genus in POLAR_GENERA:
        def italic(match):
            epithet = match.group(2)
            if epithet and epithet.strip().rstrip(".").lower() not in NOT_EPITHETS and epithet.strip()[0].islower():
                return f"*{match.group(1)}{epithet}*"
            return f"*{match.group(1)}*" + (epithet or "")
        result = re.sub(r"(?<![A-Za-z*])(" + genus + r")(\s+[a-z][a-z-]{2,}\.?)?(?![A-Za-z*])", italic, result)
    return result


def apa(record: dict) -> str:
    metadata = {
        "author": [{"family": family, "given": given} if family else {"name": given} for family, given in record["authors"]],
        "title": record["title"], "container-title": record["journal"], "volume": record["volume"], "issue": record["issue"],
        "page": record["pages"], "article-number": record["article_number"], "issued": {"date-parts": [[record["year"]]]},
    }
    item = {key: record.get(key, "") for key in ("title", "year", "doi", "publication_stage", "journal", "volume", "issue", "pages")}
    entry = reference(item, metadata)[0]
    # Swap the shared helper's title for the polar-aware sentence case.
    generic = sentence_case(record["title"]).rstrip(".")
    return entry.replace(generic, apa_title(record["title"]).rstrip("."), 1) if generic else entry


def md_link(record: dict) -> str:
    title = record["title"].replace("[", "\\[").replace("]", "\\]").replace("|", "\\|")
    return f"[{title}](https://doi.org/{record['doi']})"


def route(entry: dict) -> tuple[str, str]:
    """How a classic qualified: editorial addition, query rank, or citations by recent field papers."""
    if entry.get("basis") == "editorial":
        return "editorial", "编辑补充"
    if "query_rank" in entry:
        return "query", "检索排名"
    return "field citations", "领域引用"


STATUS_LABELS = {"curated": ("curated profile", "已建档"), "screened": ("screened in a review ledger", "已筛查"), "awaiting_screening": ("awaiting screening", "待筛查")}


def report(payload: dict) -> None:
    as_of = date.fromisoformat(payload["as_of"])
    records = payload["records"]
    fields = payload["fields"]
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    columns = ["field", "field_label", "tier", "tier_rank", "classic_route", "crossref_citations", "europe_pmc_citations", "citations_per_year",
               "cited_by_recent_field_papers", "citation_note", "publication_date", "year", "title", "first_author", "author_count", "journal",
               "doi", "url", "publication_stage", "version_of_record", "status", "source_id", "ledgers", "facets", "scope_basis", "provenance",
               "matched_queries", "first_discovered_at", "last_seen_at"]
    labels = {field["id"]: field["label"] for field in fields}
    rows = []
    for record in records:
        for fid, entry in record["fields"].items():
            rows.append({
                "field": fid, "field_label": labels.get(fid, fid), "tier": entry["tier"], "tier_rank": entry.get("rank", ""),
                "classic_route": route(entry)[0] if entry["tier"] == "classic" else "",
                "cited_by_recent_field_papers": entry.get("local_citations", ""), "citation_note": record.get("citation_anomaly", ""),
                "version_of_record": " | ".join(record.get("version_of_record", [])),
                "crossref_citations": "" if record["citations"]["crossref"] is None else record["citations"]["crossref"],
                "europe_pmc_citations": "" if record["citations"]["europe_pmc"] is None else record["citations"]["europe_pmc"],
                "citations_per_year": per_year(record, as_of), "publication_date": record["publication_date"], "year": record["year"],
                "title": record["title"], "first_author": first_author(record), "author_count": record["author_count"],
                "journal": record["journal"], "doi": record["doi"], "url": f"https://doi.org/{record['doi']}",
                "publication_stage": record["publication_stage"], "status": record["status"], "source_id": record["source_id"] or "",
                "ledgers": " | ".join(f"{key}:{value}" for key, value in sorted(record["ledgers"].items())),
                "facets": " | ".join(entry.get("facets", [])), "scope_basis": entry["basis"], "provenance": " | ".join(entry["provenance"]),
                "matched_queries": " | ".join(entry.get("queries", [])),
                "first_discovered_at": record.get("first_discovered_at", ""), "last_seen_at": record.get("last_seen_at", ""),
            })
    # Per field: classics by citation rank, then baselines, then recent works newest first.
    ordered = []
    for field in fields:
        mine = [row for row in rows if row["field"] == field["id"]]
        ordered += sorted((row for row in mine if row["tier"] == "classic"), key=lambda row: row["tier_rank"])
        ordered += sorted((row for row in mine if row["tier"] == "foundation"), key=lambda row: row["tier_rank"])
        ordered += sorted((row for row in mine if row["tier"] == "baseline"), key=lambda row: (-(row["crossref_citations"] or 0), row["doi"]))
        ordered += sorted((row for row in mine if row["tier"] == "recent"), key=lambda row: (row["publication_date"], row["doi"]), reverse=True)
    with (dist / "field-literature.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)

    unique = len(records)
    curated_total = sum(record["status"] == "curated" for record in records)
    span = payload.get("retrieved") or {"from": payload["as_of"], "to": payload["as_of"]}
    retrieval = span["from"] if span["from"] == span["to"] else f"{span['from']} – {span['to']}"
    lines = [
        "# Field literature library: recent works and highly cited classics",
        "# 领域文献库：近期文献与高被引经典文献",
        "",
        f"As of / 截至：**{payload['as_of']}**. {unique} unique DOI records across {len(fields)} fields; {curated_total} already have curated evidence profiles. "
        "Records can belong to several fields, so field rows are not additive.",
        "",
        f"共 {unique} 条唯一 DOI 记录，覆盖 {len(fields)} 个领域，其中 {curated_total} 条已有精选证据档案。同一文献可属于多个领域，各领域条目数不可直接相加。",
        "",
        "> Discovery inventory, not a systematic review and not evidence. Every record awaits source review unless it links to a curated profile. "
        f"Citation counts come from Crossref as retrieved ({retrieval}, UTC) and are lower than Scopus or Google Scholar counts; they rank works within a field and are not quality scores.",
        ">",
        f"> 本目录为有边界的文献发现清单，不是系统综述，也不构成证据。除已链接精选档案的文献外，所有记录均待核查原文。引用次数取自检索时（{retrieval}，UTC）的 Crossref 数据，通常低于 Scopus 或 Google Scholar，仅用于领域内排序，不代表研究质量。",
        "",
        "## Overview / 概览",
        "",
        "| Field / 领域 | Recent window / 近期窗口 | Recent / 近期 | Classic / 经典 | Foundation / 基础 | Baseline / 基线 | Curated / 已建档 | Citation floor / 被引下限 | Top per query / 每检索式前 | Cited by recent field papers / 近期领域文献引用 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for field in fields:
        counts = field["counts"]
        lines.append(f"| {field['label']} / {field['zh']} | {field['since']} → {field['until']} | {counts['recent']} | {counts['classic']} | {counts['foundation']} | {counts['baseline']} | "
                     f"{field['curated']} | ≥{field['classic_min_citations']} | {field['classic_top_per_query']} | ≥{field['classic_min_local_citations']} |")
    lines += [
        "",
        "## Method / 方法",
        "",
        "- **Post-cutoff supplements / 截止后补充**: individually verified publisher records are identified in their membership provenance and do not advance the bulk-search date. / 个别经出版方核查的补充文献注明收录来源，不改变批量检索日期。",
        "- **Recent tier / 近期层**: every record that passes the field scope screen and was first published inside the rolling window, including works that at least recent_min_local_citations recent field papers cite. Imprecise dates count only when their whole interval is inside. / 首次发表日期完全落在滚动窗口内并通过领域范围筛选的全部记录，包括被足够多篇近期领域文献引用的文献。",
        "- **Classic and foundation tiers / 经典层与基础层**: " + payload["classic_rule"] + " / 经典文献须早于领域近期窗口首次发表、通过领域范围筛选、Crossref 被引次数不低于领域下限，"
        "并在至少一个领域检索式的窗口前结果中位列前若干名，或被足够多篇近期领域期刊文献引用（依据 Crossref 开放参考文献）。基础文献同样早于窗口并达到引用下限、被足够多篇近期领域文献引用，"
        "但标题只含领域主题词、不含地理词，代表领域依赖的通用基础研究；软件、数据库与方法类标题不计入。早于窗口的已建档来源及明确补充文献达到下限即列为经典，否则列为基线。已记录的引用匹配异常不计入引用下限。",
        "- **Cited by recent field papers / 近期领域文献引用**: how many of the field's recent journal records cite the work in their Crossref reference lists. It is a local citation count: it shows what the field builds on, including works that do not name the field's region, and depends on publishers depositing references. / 指该领域近期期刊记录中，在 Crossref 参考文献列表里引用该文献的篇数，反映领域实际依赖的基础文献，覆盖范围取决于出版方是否提交参考文献。",
        "- **Exclusions / 排除项**: meeting abstracts (for example EGU General Assembly abstracts), magazine news (Eos, Physics Today, Nature news), proceedings series and supplementary-material records are not research literature. Preprints are kept, and collapse into their version of record when Crossref links one, which is then looked up and listed. / 会议摘要（如 EGU 大会摘要）、科普新闻（Eos、Physics Today、Nature 新闻）、会议论文集系列与补充材料记录不属于研究文献，不予收录；预印本予以保留，若 Crossref 关联了正式发表版本，则检索并收录正式版本、合并预印本。",
        "- **Baseline / 基线**: curated sources or explicit supplements older than the window that do not meet the citation floor. / 早于窗口、未达引用下限的已建档来源或明确补充文献。",
        "- **Providers / 数据源**: Europe PMC title/abstract boolean queries (citation-sorted for classics, date-paged for recent works) and Crossref bibliographic relevance queries (top rows re-ranked locally by citations). Each listed DOI takes its Crossref count from a search response or a DOI lookup; Europe PMC counts are used only where Crossref has no record. / Europe PMC 标题与摘要布尔检索，以及 Crossref 相关性检索后按引用次数本地重排；Crossref 无记录时才使用 Europe PMC 引用次数。",
        "- **Scope screen / 范围筛选**: the field geography and topic must both occur in the title, or one in the title and the other in the abstract (geography at least twice). Abstracts are read transiently and never stored. Clinical, policy, catalysis and notice titles are excluded. / 地理与主题词须同时出现在标题中，或一个在标题、另一个在摘要中；摘要仅临时用于筛选，不予存储。",
        "- **Limits / 局限**: Europe PMC under-indexes geoscience journals; Crossref relevance ranking may miss classics whose titles lack the field terms, and lexical screens admit some false positives. Local citations only see deposited reference lists, so fields whose recent papers lack them are under-counted. OpenAlex and Semantic Scholar were not used because they require API keys from this network. / 关键词筛选存在漏检与误检；领域内引用仅能统计已提交的参考文献列表；OpenAlex 与 Semantic Scholar 需要 API 密钥，本次未使用。",
    ]
    if payload.get("citation_anomalies"):
        lines.append("- **Citation artifacts / 引用匹配异常**: these counts are inflated by mis-matched references and do not count towards any citation floor. / 以下文献的引用次数因参考文献误匹配而虚高，不计入引用下限。")
        lines += [f"  - {md_link(item)} — Crossref {shown(item['citations'].get('crossref'))}, Europe PMC {shown(item['citations'].get('europe_pmc'))}. {item['reason']}"
                  for item in payload["citation_anomalies"]]
    lines.append("")
    by_field = defaultdict(list)
    for record in records:
        for fid in record["fields"]:
            by_field[fid].append(record)
    for field in fields:
        fid = field["id"]
        members = by_field.get(fid, [])
        classics = sorted((record for record in members if record["fields"][fid]["tier"] == "classic"), key=lambda record: record["fields"][fid]["rank"])
        foundations = sorted((record for record in members if record["fields"][fid]["tier"] == "foundation"), key=lambda record: record["fields"][fid]["rank"])
        recent = sorted((record for record in members if record["fields"][fid]["tier"] == "recent"), key=lambda record: (-(citations(record) or 0), record["doi"]))
        counts = field["counts"]
        screening = field["screening"]
        reach = field.get("local_citations", {})
        routes = Counter(route(record["fields"][fid])[0] for record in classics)
        lines += [
            f"## {field['label']} / {field['zh']}",
            "",
            f"Recent window / 近期窗口：{field['since']} → {field['until']} · Recent / 近期 **{counts['recent']}** · Classic / 经典 **{counts['classic']}** · "
            f"Foundation / 基础 **{counts['foundation']}** · Baseline / 基线 **{counts['baseline']}** · Curated / 已建档 **{field['curated']}**",
            "",
            f"Classic routes / 经典入选途径：query rank / 检索排名 {routes.get('query', 0)} · cited by recent field papers / 近期领域文献引用 {routes.get('field citations', 0)} · "
            f"editorial / 编辑补充 {routes.get('editorial', 0)}. Reference lists / 参考文献列表：{reach.get('with_reference_lists', 0)} of {reach.get('citing_recent_works', 0)} recent journal records / 篇近期期刊记录。",
            "",
            "Screening / 筛选：" + ", ".join(f"{key.replace('_', ' ')} {value}" for key, value in screening.items()),
            "",
            f"### Most cited classics / 高被引经典（前 {min(40, len(classics))} 篇）",
            "",
            "| # | Citations / 被引 | Cited by recent field papers / 近期领域文献引用 | Year / 年份 | Paper / 文献 | First author / 第一作者 | Route / 途径 | Status / 状态 |",
            "|---:|---:|---:|---:|---|---|---|---|",
        ]
        for record in classics[:40]:
            status = STATUS_LABELS[record["status"]]
            entry = record["fields"][fid]
            path_en, path_zh = route(entry)
            lines.append(f"| {entry['rank']} | {citations(record)} | {shown(entry.get('local_citations'))} | {record['year']} | {md_link(record)} | {first_author(record)} | "
                         f"{path_en} / {path_zh} | {status[0]} / {status[1]} |")
        lines += ["", f"### Foundations the field relies on / 领域基础文献（前 {min(25, len(foundations))} 篇）", "",
                  "Older works that the field's recent papers cite repeatedly but whose titles do not name the field's region. / 近期领域文献反复引用、但标题不含领域地理词的早期文献。", "",
                  "| # | Cited by recent field papers / 近期领域文献引用 | Citations / 被引 | Year / 年份 | Paper / 文献 | First author / 第一作者 | Status / 状态 |",
                  "|---:|---:|---:|---:|---|---|---|"]
        for record in foundations[:25]:
            status = STATUS_LABELS[record["status"]]
            entry = record["fields"][fid]
            lines.append(f"| {entry['rank']} | {shown(entry.get('local_citations'))} | {citations(record)} | {record['year']} | {md_link(record)} | {first_author(record)} | {status[0]} / {status[1]} |")
        lines += ["", f"### Most cited recent works / 近期高被引（前 {min(15, len(recent))} 篇）", "",
                  "| Citations / 被引 | First published / 首次发表 | Paper / 文献 | Status / 状态 |", "|---:|---|---|---|"]
        for record in recent[:15]:
            status = STATUS_LABELS[record["status"]]
            lines.append(f"| {shown(citations(record))} | {record['publication_date']} | {md_link(record)} | {status[0]} / {status[1]} |")
        lines += ["", "<details><summary>Query log / 检索记录</summary>", "",
                  "Hits are provider matches; retrieved rows are bounded by depth limits; listed counts records this query contributed to the tier. / 命中为数据源匹配数；获取条目受检索深度限制；收录为该检索式贡献至对应层级的记录数。", "",
                  "| Provider | Mode | Query | Hits | Retrieved | Listed |", "|---|---|---|---:|---:|---:|"]
        for query in field["queries"]:
            text = query["query"].replace("|", "\\|")
            text = text if len(text) < 160 else text[:157] + "…"
            lines.append(f"| {query['provider']} | {query['mode']} | `{text}` | {query['hits']} | {query['retrieved']} | {query.get('listed', '')} |")
        lines += ["", "</details>", ""]
    (dist / "field-literature-summary.md").write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")

    refs = [
        "# Highly cited classics by field: APA 7",
        "# 各领域高被引经典文献（APA 第 7 版）",
        "",
        f"As of {payload['as_of']}. Classics and foundations were first published before each field's recent window and met the field's citation rules; foundations are works the field's recent papers rely on whose titles do not name the field's region. See `dist/field-literature-summary.md` for ranks and citation counts. "
        "Listing here does not mean the paper was reviewed; trace scientific claims to curated profiles or check the original.",
        "",
        f"截至 {payload['as_of']}。经典文献与基础文献均早于各领域近期窗口发表并满足引用规则；基础文献指近期领域文献依赖、但标题不含领域地理词的研究。排名与被引次数见 `dist/field-literature-summary.md`。列入本表不代表已核查原文。",
        "",
    ]
    for field in fields:
        fid = field["id"]
        items = [record for record in by_field.get(fid, []) if record["fields"][fid]["tier"] in ("classic", "foundation", "baseline")]
        if not items:
            continue
        entries = sorted(((apa(record), record) for record in items), key=lambda pair: (pair[0].lower(), pair[1]["doi"]))
        tally = Counter(record["fields"][fid]["tier"] for record in items)
        refs += [f"## {field['label']} / {field['zh']}", "", f"{tally['classic']} classics, {tally['foundation']} foundations and {tally['baseline']} curated baselines.", ""]
        tags = {"classic": "", "foundation": " [Foundation]", "baseline": " [Curated baseline]"}
        refs += [entry + tags[record["fields"][fid]["tier"]] + "\n" for entry, record in entries]
    (ROOT / "references" / "field-classics-apa7.md").write_text("\n".join(refs), encoding="utf-8")
    totals = Counter(entry["tier"] for record in records for entry in record["fields"].values())
    print(f"Field library: {unique} unique DOI records; field memberships " + ", ".join(f"{tier}={totals.get(tier, 0)}" for tier in TIERS) +
          f"; {curated_total} curated.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--report-only", action="store_true", help="regenerate exports from data/field_library.json without network access")
    parser.add_argument("--offline", action="store_true", help="rebuild the inventory from cached provider responses only")
    parser.add_argument("--refresh", action="store_true", help="refetch provider responses for the configured as-of date")
    parser.add_argument("--fields", nargs="*", help="limit discovery to these field IDs (writes to --output)")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.report_only:
        if not args.output.exists():
            raise SystemExit(f"{args.output} is missing; run `make update-field-library` (network) to build it")
        report(json.loads(args.output.read_text(encoding="utf-8")))
        return 0
    if args.fields and args.output == OUTPUT:
        raise SystemExit("--fields writes a partial inventory; pass a separate --output path")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    client = Client(CACHE_ROOT / config["as_of"], refresh=args.refresh, offline=args.offline)
    payload = discover(config, client, set(args.fields) if args.fields else None)
    previous = json.loads(args.output.read_text(encoding="utf-8")) if args.output.exists() else {"records": []}
    payload = curate_memberships(carry_forward(payload, previous))
    write_inventory(args.output, payload)
    if args.output == OUTPUT:
        report(payload)
    print(f"Wrote {args.output.relative_to(ROOT) if args.output.is_relative_to(ROOT) else args.output}; provider calls: {payload['provider_calls']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
