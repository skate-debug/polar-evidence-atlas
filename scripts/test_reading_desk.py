"""Browser regression tests for a locally built atlas (optional Playwright dependency).

Serve the checkout with make serve, then run this module with its local URL.
No publisher access or real browser profile is required.
"""
import argparse
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright


def run(browser, url):
    context = browser.new_context(viewport={"width": 1440, "height": 960}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: {writeText: async s => {window.testCopy = s}}})")
    page.goto(url, wait_until="domcontentloaded")
    page.locator("#coverageGrid button").first.wait_for()
    assert page.locator("#coverageGrid button").count() == 4
    page.locator("#startFullText").click()
    expected = page.locator("#statReviewed").inner_text()
    assert expected in page.locator("#sourceCount").inner_text()
    assert page.locator("#sourceList .review-badge:not(.is-reviewed)").count() == 0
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
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.executable)
        try:
            run(browser, args.local_url)
        finally:
            browser.close()
