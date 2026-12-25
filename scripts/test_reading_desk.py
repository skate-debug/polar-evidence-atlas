"""Browser regression tests for a locally built atlas (optional Playwright dependency).

Serve the checkout with make serve, then run this module with its local URL.
No publisher access or real browser profile is required.
"""
import argparse
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright


def check_print(page, panel, content):
    page.emulate_media(media="print")
    assert page.locator(panel).is_visible() and page.locator(content).first.is_visible()
    assert not any(page.locator(s).is_visible() for s in
                   (".site-header", "#intro", "#updates", "#coverage", ".catalog-rail", "#discovery", "#project"))
    assert not page.locator(f"{panel} [data-desk-action=print]").is_visible()
    page.emulate_media(media="screen")


def choose_theme(page, mode):
    """Pick a theme through whichever control the viewport shows: the button itself,
    or on narrow screens the single icon that steps through the themes."""
    target = page.locator(f".site-header [data-theme-choice={mode}]")
    for _ in range(3):
        if page.locator("html").get_attribute("data-theme") == mode:
            return
        (target if target.is_visible() else page.locator(".site-header .theme-button[aria-pressed=true]")).click()
    assert page.locator("html").get_attribute("data-theme") == mode, mode


def check_guide(browser, url, captures):
    """Test the built page, not copies of the HTML or a mocked atlas payload."""
    context = browser.new_context(viewport={"width": 1440, "height": 960},
                                  color_scheme="light", reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url + "?lang=en#intro")
    assert page.locator("html").get_attribute("data-scheme") == "light"
    assert page.locator("meta[name=atlas-interface]").get_attribute("content") == "field-guide"
    assert page.locator("#fieldPlate svg .plate-target").count() == 3
    if captures:
        page.screenshot(path=captures / "desktop-en.png")
    page.locator("[data-habitat-hotspot=seafloor]").click()
    assert page.locator("[data-habitat-choice=seafloor]").get_attribute("aria-pressed") == "true"
    habitats = {"ice": "fl-utqiagvik-bottom-ice-filter-time-series",
                "water": "fl-mirai-western-arctic-freshwater-microplankton",
                "seafloor": "fl-jiaolong-f3-vertical-methane-cycling"}
    for key, slug in habitats.items():
        button = page.locator(f"[data-habitat-choice={key}]")
        button.focus()
        button.press("Space")
        assert page.locator("#fieldPlate").get_attribute("data-habitat") == key
        assert page.locator("[data-habitat-choice][aria-pressed=true]").count() == 1
        assert button.get_attribute("aria-pressed") == "true"
        link = page.locator("#plateStudyLink")
        assert parse_qs(urlparse(link.get_attribute("href")).query)["source"] == ["src:" + slug]
        link.click()
        page.locator(".paper-heading h2").wait_for(timeout=10000)
        assert "Full" in page.locator(".paper-nav .paper-access").inner_text()
        page.wait_for_function("""() => {
          const y = document.querySelector('#paperPanel').getBoundingClientRect().top;
          const h = document.querySelector('.site-header').clientHeight;
          return y >= h-2 && y <= h+75;
        }""", timeout=5000)
        assert page.locator(".claim-locator").first.is_visible()
        assert "doi.org/" in page.locator(".paper-heading .citation").inner_text()
        details = page.locator(".claim-meta")
        assert details.count() and not details.first.evaluate("n => n.open")
        page.evaluate("dispatchEvent(new Event('beforeprint'))")
        assert page.locator(".claim-meta[open]").count() == details.count()
        check_print(page, "#paperPanel", ".paper-main .claim-locator")
        page.evaluate("dispatchEvent(new Event('afterprint'))")
        assert not details.first.evaluate("n => n.open")
        page.go_back()
    for key in ("arctic", "antarctic", "scs", "global"):
        page.locator(f"[data-atlas-region={key}]").click()
        row = page.locator(f".register-row[data-coverage={key}]")
        assert "in-map" in row.get_attribute("class")
        total, reviewed = (int(x.replace(",", "")) for x in row.locator(".register-value").all_inner_texts())
        share = float(row.locator(".register-bar i").evaluate("e => e.style.getPropertyValue('--share')"))
        assert 0 <= reviewed <= total and abs(share - reviewed / total) < .00001
    if captures:
        page.locator("#coverage").screenshot(path=captures / "regions.png")
    page.locator(".workspace-links [href='#seepLibraryPanel']").click()
    assert page.locator("#seepLibraryPanel").is_visible() and not page.locator("#fieldLibraryPanel").is_visible()
    page.reload()
    assert page.locator("[data-index=seepLibraryPanel]").get_attribute("aria-pressed") == "true"
    page.locator("[data-index=fieldLibraryPanel]").click()
    assert page.url.endswith("#fieldLibraryPanel") and page.locator("#fieldLibraryPanel").is_visible()
    assert page.locator("#fieldLibraryRows tr").count() and not page.locator("#seepLibraryPanel").is_visible()
    for language in ("en", "zh-CN"):
        page.locator(f"[data-language-choice='{language}']").click()
        assert page.locator("#fieldLibraryPanel").is_visible()
        for width in (320, 375, 768, 820, 1024, 1101, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            for selector in (".site-header-inner > *", ".field-plate", "#atlasTitle", ".register-row", ".folio-facts button",
                             ".desk-modes", ".index-choices", ".panel:not([hidden])"):
                assert page.locator(selector).evaluate_all(
                    "ns => ns.every(n => {const r=n.getBoundingClientRect();return r.left >= -1 && r.right <= innerWidth+1})"
                ), (language, width, selector)
            assert page.locator(".site-header-inner > *").evaluate_all("""ns => {
                const boxes = ns.map(n => n.getBoundingClientRect()).filter(b => b.width && b.height);
                return boxes.every((a, i) => boxes.slice(i+1).every(b =>
                    a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom));
            }"""), (language, width, "header overlap")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (language, width)
    page.set_viewport_size({"width": 375, "height": 812})
    choose_theme(page, "dark")
    page.locator(".brand").click()
    assert page.locator("html").get_attribute("data-scheme") == "dark"
    assert "冷泉" in page.locator("#atlasTitle").inner_text()
    page.locator("[data-habitat-choice=water]").click()
    assert "微型浮游生物" in page.locator("#plateStudyLink").inner_text()
    assert "lang=zh-CN" in page.locator("#plateStudyLink").get_attribute("href")
    if captures:
        page.locator(".brand").click()
        page.screenshot(path=captures / "mobile-zh-dark.png")
    page.goto(url + "?source=src:fl-utqiagvik-bottom-ice-filter-time-series#explorer")
    page.wait_for_function("""() => {
      const y = document.querySelector('#paperPanel').getBoundingClientRect().top;
      const h = document.querySelector('.site-header').clientHeight;
      return location.hash === '#paperPanel' && y >= h-2 && y <= h+75;
    }""", timeout=5000)
    assert not errors, errors
    context.close()
    print("Field guide passed: keyboard habitat links, review scope, print, regional shares, index routes, themes and seven widths in both languages.")


def check_review_releases(browser, url, captures):
    context = browser.new_context(viewport={"width": 1440, "height": 960},
                                  color_scheme="light", reduced_motion="reduce", accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{window.testCopy=s}}})")
    page.goto(url + "?lang=en#updates")
    payload = page.evaluate("window.POLAR_KG_DATA.review_releases")
    assert len(payload) >= 2
    first = payload[0]
    prior = next(release for release in payload[1:] if release["upgraded"])
    assert page.locator("#reviewReleaseSelect").input_value() == first["version"]
    assert list(map(int, page.locator("#reviewReleaseCounts dd").all_inner_texts())) == [len(first["new"]), len(first["upgraded"])]
    assert page.locator("#reviewReleaseList .release-paper").count() >= 1
    latest_ids = first["new"] + first["upgraded"]
    latest_dois = page.evaluate("""ids => window.POLAR_KG_DATA.sources
        .filter(p => ids.includes(p.id)).map(p => p.doi.toLowerCase())""", latest_ids)
    assert len(set(latest_dois)) == len(latest_ids)
    with page.expect_download() as info:
        page.locator("#exportReviewRelease").click()
    latest_apa = info.value.path().read_text(encoding="utf-8").lower()
    assert latest_apa.count("https://doi.org/") == len(latest_dois)
    assert all("https://doi.org/" + doi in latest_apa for doi in latest_dois)
    if captures:
        page.locator("#updates").screenshot(path=captures / "review-releases-en.png")
    page.locator("#reviewReleaseSelect").select_option(prior["version"])
    upgraded = page.locator('[data-review-kind="upgraded"]')
    upgraded.focus()
    upgraded.press("Space")
    assert upgraded.get_attribute("aria-pressed") == "true"
    assert page.locator('#reviewReleaseList .release-badge:not([data-change="upgraded"])').count() == 0
    assert str(len(prior["upgraded"])) in page.locator("#browseReviewRelease").inner_text()
    expected_dois = set(page.evaluate("""ids => window.POLAR_KG_DATA.sources
        .filter(p => ids.includes(p.id)).map(p => p.doi.toLowerCase())""", prior["upgraded"]))
    with page.expect_download() as info:
        page.locator("#exportReviewRelease").click()
    download = info.value
    assert download.suggested_filename == f'atlas-{prior["version"]}-upgraded-apa7.md'
    citations = download.path().read_text(encoding="utf-8").lower()
    assert citations.count("https://doi.org/") == len(expected_dois)
    assert all("https://doi.org/" + doi in citations for doi in expected_dois)
    page.locator("#shareReviewRelease").click()
    shared = page.evaluate("window.testCopy")
    params = parse_qs(urlparse(shared).query)
    assert params["batch"] == [prior["version"]] and params["change"] == ["upgraded"]
    assert urlparse(shared).fragment == "explorer"
    page.locator("#browseReviewRelease").click()
    assert page.locator("#sourceList [data-source-id]").count() == len(expected_dois)
    page.goto(shared)
    assert page.locator("#sourceList [data-source-id]").count() == len(expected_dois)
    page.locator("#searchInput").fill(next(iter(expected_dois)))
    assert page.locator("#sourceList [data-source-id]").count() == 1
    page.locator("[data-filter-kind=release]").click()
    assert "batch" not in parse_qs(urlparse(page.url).query)
    page.locator("[data-language-choice='zh-CN']").click()
    page.locator("[data-theme-choice=dark]").click()
    page.set_viewport_size({"width": 375, "height": 850})
    page.locator(".site-nav a[href='#updates']").click()
    assert "近期文献核查" in page.locator("#updatesTitle").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator('#reviewReleaseList .release-badge').count() == min(3, len(prior["upgraded"]))
    if captures:
        page.locator("#updates").screenshot(path=captures / "review-releases-zh-dark.png")
    assert not errors, errors
    context.close()
    print("Review releases passed: dated editions, keyboard filters, shared URLs, exact APA exports and bilingual responsive layout.")


def discovery_files(requests):
    return sorted({urlparse(url).path.rsplit("/", 1)[-1] for url in requests if "/discovery-" in url})


def check_results_and_discovery(browser, url, captures):
    """Results take the main column and dock beside an open paper. Discovery indexes
    load only when their panel opens; the offline copy carries them inline."""
    context = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(url + "?lang=en#explorer")
    assert page.locator("#appShell").get_attribute("data-results") == "main"
    assert page.locator("#resultsPanel #sourceList [data-source-id]").count() and page.locator("#paperPanel").is_hidden()
    assert not discovery_files(requests), requests
    page.locator("#searchInput").fill("sea ice")
    card = page.locator("#sourceList [data-source-id]").nth(20)
    picked = card.get_attribute("data-source-id")
    assert parse_qs(urlparse(card.get_attribute("href")).query)["source"] == [picked]
    card.click()
    assert page.locator("#appShell").get_attribute("data-results") == "docked"
    assert page.locator("#paperPanel").is_visible() and page.locator("#resultsPanel").is_hidden()
    current = page.locator("#resultsDock [aria-current=true]")
    assert current.get_attribute("data-source-id") == picked
    assert current.evaluate("""card => { const list = card.closest('.source-list').getBoundingClientRect();
        const box = card.getBoundingClientRect(); return box.top >= list.top - 1 && box.bottom <= list.bottom + 1; }""")
    if captures:
        page.screenshot(path=captures / "results-docked.png")
    page.locator("[data-desk-action=overview]").click()
    assert page.locator("#appShell").get_attribute("data-results") == "main"
    assert page.evaluate("document.activeElement.dataset.sourceId") == picked
    page.keyboard.press("Enter")
    assert page.locator("#paperPanel").is_visible()
    assert page.locator("#resultsDock [aria-current=true]").get_attribute("data-source-id") == picked
    page.locator("[data-desk-action=overview]").click()
    page.locator(".workspace-links [href='#fieldLibraryPanel']").click()
    page.locator("#fieldLibraryRows a[href*='doi.org']").first.wait_for()
    assert discovery_files(requests) == ["discovery-fields.js"], requests
    page.locator("[data-index=seepLibraryPanel]").click()
    page.locator("#libraryRows a[href*='doi']").first.wait_for()
    assert discovery_files(requests) == ["discovery-fields.js", "discovery-seeps.js"], requests
    offline = page.url.split("#")[0].split("?")[0].rsplit("/", 1)[0] + "/earth-ocean-evidence-atlas-offline.html"
    requests.clear()
    page.goto(offline + "?lang=en#fieldLibraryPanel")
    page.locator("#fieldLibraryRows a[href*='doi.org']").first.wait_for()
    page.locator("[data-index=seepLibraryPanel]").click()
    page.locator("#libraryRows a[href*='doi']").first.wait_for()
    assert not discovery_files(requests), requests
    assert not errors, errors
    context.close()
    print("Results and discovery passed: results in the main column, docking beside a paper, on-demand indexes and the offline copy.")


def run(browser, url, captures=None):
    context = browser.new_context(viewport={"width": 1440, "height": 960}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: {writeText: async s => {window.testCopy = s}}})")
    page.goto(url, wait_until="domcontentloaded")
    page.locator("#coverageGrid button").first.wait_for()
    assert page.locator("#coverageGrid button").count() == 4
    page.locator("#folioQuery").fill("10.1111/1462-2920.70211")
    page.locator("#folioQuery").press("Enter")
    assert page.locator("#sourceList [data-source-id]").count() == 1
    assert parse_qs(urlparse(page.url).query)["q"] == ["10.1111/1462-2920.70211"]
    page.locator("[data-region-link=scs]").click()
    assert page.locator("#collectionFilter").input_value() == "scs-cold-seeps"
    assert page.locator("#searchInput").input_value() == ""
    page.locator("#startCurated").click()
    assert page.locator("#statSources").inner_text() in page.locator("#sourceCount").inner_text()
    page.locator("#startFullText").click()
    assert page.locator("#statReviewed").inner_text() in page.locator("#sourceCount").inner_text()
    assert page.locator("#fullTextFilter").get_attribute("aria-pressed") == "true"
    assert page.locator("#sourceList .review-note-abstract_only").count() == 0
    assert page.locator("#sourceList .review-note-full_text").count() > 0
    page.locator("[data-more-papers]").click()
    assert page.locator("[data-source-id]").count() > 48
    for i in range(3):
        page.locator("[data-source-id]").nth(i).click()
        assert page.locator(".claim-locator").first.is_visible()
        page.locator("[data-desk-action=pin]").click()
    page.locator("[data-desk-action=apa]").click()
    assert "https://doi.org/" in page.evaluate("window.testCopy")
    page.locator("[data-desk-mode=graph]").click()
    assert page.locator("#graphPanel").is_visible() and page.locator("#graphSvg g").count()
    page.locator("[data-desk-mode=compare]").click()
    assert page.locator(".comparison-table thead th").count() == 4
    assert page.locator(".compare-doi").count() == 3
    assert page.locator(".compare-hint").is_hidden()
    page.set_viewport_size({"width": 375, "height": 812})
    page.locator(".compare-hint").wait_for()
    assert page.locator(".comparison-table-wrap").get_attribute("tabindex") == "0"
    page.set_viewport_size({"width": 1440, "height": 960})
    page.locator(".compare-hint").wait_for(state="hidden")
    check_print(page, "#comparePanel", ".compare-doi")
    if captures:
        page.locator("#comparePanel").evaluate("e => e.scrollIntoView({block:'start', behavior:'instant'})")
        page.wait_for_function("document.querySelector('.site-nav [aria-current]').hash === '#explorer'")
        page.screenshot(path=captures / "comparison.png")
    page.locator("[data-desk-action=compare-apa]").click()
    assert page.evaluate("window.testCopy").count("https://doi.org/") == 3
    page.locator("[data-desk-action=compare-link]").click()
    comparison = page.evaluate("window.testCopy")
    ids = parse_qs(urlparse(comparison).query)["compare"][0].split(",")
    assert len(set(ids)) == 3
    page.goto(comparison)
    assert page.locator("[data-desk-action=remove]").count() == 3
    page.locator("[data-desk-action=remove]").first.click()
    page.goto(url)
    page.locator("[data-desk-mode=compare]").click()
    assert page.locator("[data-desk-action=remove]").count() == 2
    page.locator('[data-language-choice="zh-CN"]').click()
    assert "对比" in page.locator("#compareTitle").inner_text()
    page.set_viewport_size({"width":375,"height":812})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("[data-coverage=scs]").click()
    assert page.locator("#collectionFilter").input_value() == "scs-cold-seeps"
    page.locator("[data-source-id]").first.click()
    page.locator("[data-desk-action=share]").click()
    page.goto(page.evaluate("window.testCopy"))
    assert page.locator(".detail-title").is_visible() and page.locator("#paperPanel").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(url + "?field=arctic-prokaryotes")
    assert page.locator("#fieldLibraryField").input_value() == "arctic-prokaryotes"
    page.goto(url + "?command=1&q=sea")
    assert page.locator("#commandDialog").is_visible()
    page.locator("#commandInput").press("Enter")
    assert page.locator(".detail-title").is_visible()
    assert not errors, errors
    context.close()
    print("Reading desk passed: full-text counts, pagination, profiles, graph, comparison, sharing, APA, mobile, Chinese and legacy routes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("local_url")
    parser.add_argument("--executable")
    parser.add_argument("--captures", type=Path, help="Optional existing directory for local QA screenshots")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.executable)
        try:
            check_guide(browser, args.local_url, args.captures)
            check_review_releases(browser, args.local_url, args.captures)
            check_results_and_discovery(browser, args.local_url, args.captures)
            run(browser, args.local_url, args.captures)
        finally:
            browser.close()
