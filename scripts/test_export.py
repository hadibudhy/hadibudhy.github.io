"""Test the static export in Chromium after npm run build. Requires Python Playwright."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
WIDTHS = (320, 390, 768, 1024, 1440)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_routes(page, origin, errors):
    for name in ("hadi-budhy-profile.pdf", "hadi-budhy-resume.pdf", "resume/index.html"):
        assert not (OUT / name).exists(), name
    locations = ET.parse(OUT / "sitemap.xml").findall(".//{*}loc")
    paths = [urlsplit(node.text).path.rstrip("/") + "/" for node in locations]
    published = {f"/projects/{p.stem}/" for p in (ROOT / "src/content/projects").glob("*.md")
                 if "published: true" in p.read_text(encoding="utf-8").split("---")[1]}
    assert len(paths) == len(set(paths))
    assert set(paths) == published | {"/", "/about/", "/projects/", "/privacy/", "/terms/"}
    figures = 0
    checked = set()
    for path in paths + ["/404/"]:
        print("Checking", path)
        assert page.goto(origin + path).ok
        page.evaluate("document.fonts.ready")
        assert page.locator("h1").count() == 1
        assert page.locator('a[href*="hadi-budhy-profile.pdf"], a[href*="hadi-budhy-resume.pdf"], a[href^="/resume"]').count() == 0
        assert page.locator("main#main-content").count() == 1
        if path.startswith("/projects/") and path != "/projects/":
            page.locator("summary").click()
            assert page.locator("details[open]").count() == 1
            assert page.locator("#decision").count() == 1
            page.locator("a[href='#decision']").click()
            assert page.url.endswith("#decision")
            assert page.locator("#decision").bounding_box()["y"] >= 64
            assert page.locator("figure").count() >= 3
            figures += page.locator("figure").count()
            assert page.locator("figure").count() == page.locator("figure figcaption a").count()
        page.evaluate("""async () => Promise.all([...document.images].map(img => {
          img.loading = "eager";
          return img.decode();
        }))""")
        for href in page.locator("a").evaluate_all("links => links.map(link => link.getAttribute('href'))"):
            assert href, path
            url = urlsplit(href)
            if url.scheme:
                assert url.scheme in ("https", "mailto"), href
                if url.netloc == "github.com" and "/hadibudhy.github.io/" in url.path and "/master/" in url.path:
                    assert (ROOT / url.path.split("/master/")[1]).exists(), href
            elif url.path:
                target = OUT / url.path.lstrip("/")
                assert target.is_file() or (target / "index.html").is_file(), href
                checked.add(url.path)
            elif url.fragment:
                assert page.locator(f'[id="{url.fragment}"]').count() == 1, href
        page.add_script_tag(path=str(ROOT / "node_modules/axe-core/axe.min.js"))
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 850})
            excess = page.evaluate("document.documentElement.scrollWidth - innerWidth")
            if excess > 0:
                errors.append((path, width, "overflow", excess))
            if width in (390, 1440):
                issues = page.evaluate("""async () => (await axe.run(document, {
                    runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}
                })).violations.map(v => [v.id,v.nodes.map(n => n.target)])""")
                if issues:
                    errors.append((path, width, issues))
    print(f"{len(paths) + 1} pages, {len(checked)} internal targets, {figures} charts, {len(WIDTHS)} widths")
    redirects = list((ROOT / "public/projects").glob("*/index.html"))
    for file in redirects:
        page.goto(origin + "/projects/" + file.parent.name + "/")
        canonical = file.read_text(encoding="utf-8").split('rel="canonical" href="')[1].split('"')[0]
        page.wait_for_url(origin + canonical.rstrip("/") + "/")
    print(len(redirects), "legacy redirects")


def interact(page, origin):
    data = json.loads((OUT / "data/retail-monthly.json").read_text())
    for width in (390, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(origin + "/")
        page.keyboard.press("Tab")
        assert page.locator(".skip-link").evaluate("e => document.activeElement === e")
        page.keyboard.press("Enter")
        assert page.url.endswith("#main-content")
        slider = page.get_by_role("slider")
        for metric in ("Sales", "Orders", "Customers"):
            page.get_by_role("button", name=metric, exact=True).click()
            slider.press("Home")
            for i, row in enumerate(data):
                if i:
                    slider.press("ArrowRight")
                expected = ("£" if metric == "Sales" else "") + f"{row[metric.lower()]:,.0f}"
                assert page.locator(".chart-value strong").inner_text() == expected, (metric, row)
        page.locator("a[href='#proof']").click()
        page.wait_for_url(origin + "/#proof")
        page.locator("#proof .text-link").click()
        page.wait_for_url(origin + "/projects/")
        filters = page.locator(".filters button")
        assert filters.count() == 5
        for i in [1, 2, 3, 4, 0]:
            button = filters.nth(i)
            button.click()
            assert button.get_attribute("aria-pressed") == "true"
            assert page.locator(".project-card").count() == int(button.locator("span").inner_text())
        page.locator(".project-card a").first.click()
        page.locator("#finding").wait_for()
        page.locator(".wordmark").click()
        page.wait_for_url(origin + "/")
        page.locator(".chart-source a").click()
        page.wait_for_url("**/projects/2026-08-15-online-retail-customer-growth/")
        page.locator(".primary-nav a[href='/about/']").click()
        page.wait_for_url(origin + "/about/")
        assert page.locator("a[href='mailto:hadi.budhy@gmail.com']").count() >= 2
    print("Keyboard, navigation, filters and all 36 monthly values passed at both widths.")


def hiring_paths(page, origin):
    comparison = json.loads((OUT / "data/retail-account-comparison.json").read_text())
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 890})
        page.goto(origin + "/", wait_until="networkidle")
        assert page.locator(".project-card").count() == 4
        assert page.locator(".chart-explanation").inner_text() == "Orders up 37.7% · Sales per order down 18.8%"
        assert "subject=Interview" in page.locator(".contact-link").get_attribute("href")
        page.locator(".hero-links a[href='/about/']").click()
        page.wait_for_url(origin + "/about/")
        assert page.locator("#experience, .education").count() == 0
        page.locator(".independent .project-example a").first.click()
        page.wait_for_url("**/projects/2026-08-15-online-retail-customer-growth/")
        page.locator("a[href='#comparison-title']").click()
        for i, check in enumerate(comparison["comparisons"]):
            page.locator(".capacity button").nth(i).click()
            rows = page.locator(".comparison-row:not(.comparison-heading)")
            for index, key in enumerate(["spend", "orders", "recency"]):
                expected = check["scores"][key]
                text = rows.nth(index).inner_text()
                assert f"{expected['returned']} / {check['size']}" in text
                assert f"{expected['sales'] / comparison['laterSales']:.1%}" in text
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(origin + "/projects/campaign-incrementality/", wait_until="networkidle")
        page.locator("a[href='#scenario-title']").click()
        inputs = page.locator(".scenario-inputs input")
        result = page.locator(".scenario-result")
        inputs.nth(0).fill("-5")
        assert "positive contribution" in result.inner_text()
        inputs.nth(0).fill("50")
        assert "5,759.37" in result.inner_text() and "5,422.52" in result.inner_text() and "6,096.21" in result.inner_text()
        for spend, message in [("0", "lower lift"), ("5800", "-40.63"), ("7000", "falls short"), ("-1", "nonnegative")]:
            inputs.nth(1).fill(spend)
            assert message in result.inner_text()
        inputs.nth(0).fill("")
        assert "positive contribution" in result.inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("About page, interview links, selection rules, cost scenarios and input validation passed.")


def touch(browser, origin):
    page = browser.new_page(viewport={"width": 390, "height": 856}, is_mobile=True, has_touch=True)
    page.goto(origin + "/", wait_until="networkidle")
    page.get_by_role("button", name="Customers").tap()
    box = page.get_by_role("slider").bounding_box()
    page.touchscreen.tap(box["x"] + box["width"] * 3 / 11, box["y"] + 30)
    assert page.locator(".chart-value strong").inner_text() == "974"
    page.locator(".chart-source a").tap()
    page.wait_for_url("**/projects/2026-08-15-online-retail-customer-growth/")
    page.close()
    print("Touch selection and navigation passed.")


def main():
    errors = []
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=OUT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch()
        page = browser.new_page(reduced_motion="reduce")
        page.set_default_timeout(6000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)
        origin = f"http://127.0.0.1:{server.server_port}"
        try:
            check_routes(page, origin, errors)
            interact(page, origin)
            hiring_paths(page, origin)
            touch(browser, origin)
        finally:
            browser.close()
            server.shutdown()
            for error in errors:
                print(error)
    assert not errors, f"{len(errors)} browser failures"


if __name__ == "__main__":
    main()
