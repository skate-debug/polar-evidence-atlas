#!/usr/bin/env python3
"""Optional browser QA using Playwright and an installed Chrome executable."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def choose_theme(page, mode):
    """Pick a theme through whichever control the viewport shows: the button itself,
    or on narrow screens the single icon that steps through the themes."""
    target = page.locator(f".site-header [data-theme-choice={mode}]")
    for _ in range(3):
        if page.locator("html").get_attribute("data-theme") == mode:
            return
        (target if target.is_visible() else page.locator(".site-header .theme-button[aria-pressed=true]")).click()
    assert page.locator("html").get_attribute("data-theme") == mode, mode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8674/")
    parser.add_argument("--chrome", default="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    args = parser.parse_args()
    inventory_path = ROOT / "data" / "cold_seep_candidates.json"
    if not inventory_path.exists():
        inventory_path = ROOT / "data/public/cold_seep_candidates.json"
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    sources = json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8"))
    field_library = json.loads((ROOT / "data/field_library.json").read_text(encoding="utf-8"))
    seep_count = sum(source.get("collection") == "scs-cold-seeps" for source in sources)
    review_counts = {}
    for item in json.loads((ROOT / "data/cold_seep_reviews.json").read_text(encoding="utf-8"))["reviews"]:
        review_counts[item["status"]] = review_counts.get(item["status"], 0) + 1
    microbial_count = sum(item["priority"] == "microbial" for item in inventory["candidates"])
    global_path = ROOT / "data/global_cold_seep_candidates.json"
    if not global_path.exists():
        global_path = ROOT / "data/public/global_cold_seep_candidates.json"
    global_inventory = json.loads(global_path.read_text())
    global_reviews = json.loads((ROOT / "data/global_cold_seep_reviews.json").read_text())["reviews"]
    global_count = sum(item["status"] == "curated" for item in global_reviews)
    active_global_dois = {item['doi'] for item in global_inventory['candidates']}
    global_active_count = sum(item["status"] == "curated" and item['doi'] in active_global_dois for item in global_reviews)
    with sync_playwright() as playwright:
        local = urlparse(args.url).hostname in {"localhost", "127.0.0.1", "::1"}
        browser = playwright.chromium.launch(executable_path=args.chrome, headless=True, args=["--no-proxy-server"] if local else [])
        page = browser.new_page(viewport={"width": 1600, "height": 1050}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        shots = ROOT / ".research-cache" / "qa"
        shots.mkdir(parents=True, exist_ok=True)
        page.goto(args.url + "?lang=en#intro", wait_until="networkidle")
        assert "From polar ice" in page.locator("#atlasTitle").inner_text()
        assert page.locator("#statSources").inner_text() == f"{len(sources):,}"
        assert page.locator("#statCandidates").inner_text() == f"{len(field_library['records']):,}"
        canvas = page.locator("#atlasGlobeCanvas")
        earth = canvas.evaluate("node => node.toDataURL()")
        assert len(earth) > 10_000
        page.screenshot(path=str(shots / "intro-desktop.png"))
        page.locator("[data-atlas-region='antarctic']").focus()
        page.keyboard.press("Enter")
        assert page.locator("[data-atlas-region='antarctic']").get_attribute("aria-pressed") == "true"
        assert canvas.evaluate("node => node.toDataURL()") != earth
        assert page.locator("#globeOpen").get_attribute("href").endswith("#explorer")
        page.click("#globeOpen")
        assert page.input_value("#poleFilter") == "Antarctic"
        assert page.locator("#sourceList .source-card").count() > 0
        assert "pole=Antarctic" in page.url
        assert page.locator("#statSources").inner_text() == f"{len(sources):,}"
        node = page.locator("#graphSvg .graph-node.domain").first
        node.focus()
        assert page.locator("#graphSvg.has-focus .graph-edge.is-related").count() > 0
        page.keyboard.press("Enter")
        assert page.input_value("#domainFilter")
        assert page.locator(".graph-wrap").evaluate("el => document.activeElement === el")
        page.goto(args.url + "?lang=zh-CN#intro", wait_until="networkidle")
        assert "从极地冰层" in page.locator("#atlasTitle").inner_text()
        page.click("[data-atlas-region='scs']")
        assert page.locator("#globeRegionName").inner_text() == "南海"
        assert str(seep_count) in page.locator("#globeRegionCaption").inner_text()
        page.click("#globeOpen")
        assert page.input_value("#collectionFilter") == "scs-cold-seeps"
        assert page.locator("#sourceList .source-card").count() == seep_count

        page.goto(args.url + "?collection=scs-cold-seeps", wait_until="networkidle")
        page.wait_for_selector("#sourceList .source-card")
        assert page.title() == "Earth & Ocean Evidence Atlas"
        assert page.locator("#sourceList .source-card").count() == seep_count
        assert page.locator("#libraryRows tr").count() == len(inventory["candidates"])
        page.select_option("#compartmentFilter", "water-column")
        assert page.locator("#sourceList .source-card").count() > 0
        page.locator("#sourceList .source-card").first.click()
        assert page.locator(".detail-title").count() == 1
        page.click("[data-language-choice='zh-CN']")
        assert page.title() == "地球与海洋证据图谱"
        assert re.search(r"[\u4e00-\u9fff]", page.locator(".detail-title").inner_text())
        page.select_option("#libraryPriority", "microbial")
        assert page.locator("#libraryRows tr").count() == microbial_count
        page.fill("#librarySearch", "水体")
        assert 0 < page.locator("#libraryRows tr").count() < microbial_count
        page.fill("#librarySearch", "impossible-no-record-xxxxx")
        assert "没有符合" in page.locator("#libraryRows").inner_text()
        page.fill("#librarySearch", "")
        page.select_option("#libraryPriority", "")
        page.select_option("#libraryReview", "curated")
        assert page.locator("#libraryRows tr").count() == seep_count
        page.select_option("#libraryReview", "awaiting_source_text")
        assert page.locator("#libraryRows tr").count() == review_counts["awaiting_source_text"]
        assert page.locator("#libraryRows [data-library-source]").count() == 0
        page.select_option("#libraryReview", "linked_notice")
        assert page.locator("#libraryRows tr").count() == review_counts["linked_notice"]
        page.select_option("#libraryReview", "")
        page.click("#resetFilters")
        page.select_option("#collectionFilter", "global-cold-seeps")
        assert page.locator("#sourceList .source-card").count() == global_count
        assert page.input_value("#libraryCollection") == "global-cold-seeps"
        assert page.locator("#libraryRows tr").count() == len(global_inventory["candidates"])
        page.select_option("#libraryReview", "curated")
        assert page.locator("#libraryRows [data-library-source]").count() == global_active_count
        assert "global-cold-seep-curated-apa7.md" in page.locator("#libraryRefs").get_attribute("href")
        page.select_option("#libraryReview", "version_check")
        assert page.locator("#libraryRows [data-library-source]").count() == 0
        page.select_option("#libraryReview", "awaiting_source_review")
        assert page.locator("#libraryRows [data-library-source]").count() == 0
        page.select_option("#libraryReview", "")
        page.select_option("#siteFilter", "gulf-mexico")
        assert 0 < page.locator("#sourceList .source-card").count() < global_count
        page.locator("#sourceList .source-card").first.click()
        assert "讨论部分的引用用途" in page.locator("#detailBody").inner_text()
        page.select_option("#libraryCollection", "scs-cold-seeps")
        assert page.locator("#libraryRows tr").count() == len(inventory["candidates"])
        page.click("#resetFilters")
        assert page.locator("#sourceList .source-card").count() == len(sources)
        for doi, expected, expeditions in [
            ("10.1128/spectrum.00517-25", "CHINARE-9", ["第 9 次北极科考"]),
            ("10.1016/j.marenvres.2026.107959", "ARAON", []),
            ("10.1128/spectrum.01291-25", "AO2022", ["AO2022"]),
            ("10.1038/s41467-025-61000-z", "CHINARE-13", ["第 13 次北极科考"]),
            ("10.1038/s41597-024-04177-0", "ARA07C", ["ARA07C", "ARA10C"]),
            ("10.1371/journal.pbio.3003783", "87 个", ["Teisten"]),
            ("10.3389/fmicb.2025.1720187", "GS23", ["第 248 航次"]),
            ("10.1186/s40168-020-00826-9", "PRJNA588686", []),
        ]:
            page.fill("#searchInput", doi)
            assert page.locator("#sourceList .source-card").count() == 1
            page.locator("#sourceList .source-card").first.click()
            assert expected in page.locator("#detailBody").inner_text(), (doi, expected)
            assert re.search(r"[\u4e00-\u9fff]", page.locator(".detail-title").inner_text())
            for expedition in expeditions:
                assert page.locator(f"#graphSvg [aria-label*='{expedition}']").count() == 1, (doi, expedition)
            if doi == "10.1186/s40168-020-00826-9":
                assert page.locator("#detailBody .claim-box").count() == 4
                assert page.get_by_role("link", name="已关联勘误").get_attribute("href") == "https://doi.org/10.1186/s40168-020-00871-4"
        page.click("#resetFilters")
        page.click("#openCommand")
        page.fill("#commandInput", "aed8728")
        assert page.locator(".command-result").count() == 1
        page.keyboard.press("Enter")
        assert "硫化物" in page.locator(".detail-title").inner_text()
        page.locator(".detail").scroll_into_view_if_needed()
        page.screenshot(path=str(shots / "desktop-source.png"), full_page=False)
        page.click("#resetFilters")
        page.locator(".site-nav a[href='#explorer']").click()
        page.screenshot(path=str(shots / "desktop.png"), full_page=False)
        source_id = quote(sources[0]["id"], safe="")
        page.goto(urljoin(page.url, "polar-knowledge-graph.html") + f"?source={source_id}&lang=en", wait_until="networkidle")
        assert "earth-ocean-evidence-atlas.html" in page.url and f"source={source_id}" in page.url
        assert page.locator(".detail-title").inner_text() == sources[0]["title"]
        expect(page.locator(".detail-title")).to_be_in_viewport()
        page.goto(args.url + "?field=arctic-viruses&lang=en", wait_until="networkidle")
        assert page.input_value("#fieldLibraryField") == "arctic-viruses"
        assert page.locator("#fieldLibraryPanel").evaluate("el => el.getBoundingClientRect().top < innerHeight")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(args.url + "?lang=zh-CN#intro", wait_until="networkidle")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        page.screenshot(path=str(shots / "intro-mobile.png"))
        page.goto(args.url + "?collection=scs-cold-seeps&lang=zh-CN", wait_until="networkidle")
        assert page.locator("#sourceList .source-card").count() == seep_count
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert page.locator("#graphScrollHint").is_visible()
        choose_theme(page, "light")
        assert page.locator("html").get_attribute("data-scheme") == "light"
        page.screenshot(path=str(shots / "mobile.png"), full_page=False)
        page.goto(args.url + "?collection=global-cold-seeps&lang=en", wait_until="networkidle")
        assert page.locator("#sourceList .source-card").count() == global_count
        assert page.input_value("#libraryCollection") == "global-cold-seeps"
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        page.set_viewport_size({"width": 320, "height": 760})
        page.goto(args.url + "?lang=en#intro", wait_until="networkidle")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert page.locator(".site-nav a").last.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        assert not errors, errors
        print(json.dumps({"desktop_and_mobile": "passed", "bilingual": "passed", "globe_and_graph_navigation": "passed", "legacy_and_deep_links": "passed", "collection_compartment_filters": "passed", "international_collection_and_shared_dois": "passed", "arctic_voyage_profiles": "passed", "library_search": "passed", "command_search": "passed", "javascript_errors": errors}, ensure_ascii=False))
        browser.close()


if __name__ == "__main__":
    main()
