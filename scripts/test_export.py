"""Test the static export in Chromium after npm run build. Requires Python Playwright."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from playwright.sync_api import expect, sync_playwright

from verify_published_evidence import PROJECTS, front_matter, list_value, value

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


def check_library(page, origin):
    taxonomy = json.loads((ROOT / "src/lib/project-taxonomy.json").read_text(encoding="utf-8"))
    metadata = {}
    for file in PROJECTS.glob("*.md"):
        info = front_matter(file.read_text(encoding="utf-8"))
        if value(info, "published") == "true":
            metadata[f"/projects/{file.stem}/"] = info
    order = sorted(metadata, key=lambda path: int(value(metadata[path], "displayOrder")))
    caps = {path: list_value(info, "capabilities") for path, info in metadata.items()}
    domains = {path: list_value(info, "domains") for path, info in metadata.items()}
    url = origin + "/projects/"
    page.goto(url, wait_until="networkidle")
    cap_control = page.get_by_role("combobox", name="Technical capability")
    domain_control = page.get_by_role("combobox", name="Business domain")
    reset = page.get_by_role("button", name="Reset filters")
    status = page.get_by_role("status")
    cards = page.locator(".project-card")

    def choices(control):
        return control.locator("option").evaluate_all("items => items.map(item => item.value)")

    cap_ids, domain_ids = choices(cap_control), choices(domain_control)
    assert cap_ids == [""] + [k for k in taxonomy["capabilities"] if any(k in ids for ids in caps.values())]
    assert domain_ids == [""] + [k for k in taxonomy["domains"] if any(k in ids for ids in domains.values())]
    for cap in cap_ids:
        cap_control.select_option(cap)
        for domain in domain_ids:
            domain_control.select_option(domain)
            matching = [path for path in order if (not cap or cap in caps[path]) and (not domain or domain in domains[path])]
            expected = [[path, taxonomy["capabilities"][cap or caps[path][0]], taxonomy["domains"][domain or domains[path][0]]]
                        for path in matching]
            expect(status).to_have_text(f"{len(matching)} project" + ("" if len(matching) == 1 else "s"))
            actual = cards.evaluate_all("""rows => rows.map(card => [
                card.querySelector("a").getAttribute("href"),
                card.querySelector(".section-kicker").textContent,
                card.querySelector(".card-domain").textContent
            ])""")
            assert actual == expected, (cap, domain, actual, expected)
            assert page.locator(".empty-results").is_visible() == (not matching)
            for control, keys, labels, other_keys, other in [
                (cap_control, cap_ids, caps, domains, domain), (domain_control, domain_ids, domains, caps, cap)
            ]:
                counts = [sum((not key or key in labels[path]) and (not other or other in other_keys[path])
                              for path in order) for key in keys]
                assert [int(text.rsplit("(", 1)[1][:-1]) for text in control.locator("option").all_text_contents()] == counts
    reset.click()
    page.wait_for_url(url)
    expect(cards).to_have_count(len(order))
    cap_control.press("ArrowDown")
    page.wait_for_url(url + "?capability=data-engineering")
    domain_control.select_option("finance-commercial")
    page.wait_for_url(url + "?capability=data-engineering&domain=finance-commercial")
    page.reload(wait_until="networkidle")
    expect(cards).to_have_count(1)
    expect(cards.first).to_contain_text("Preventing triple-counted revenue")
    page.go_back()
    expect(domain_control).to_have_value("")
    page.go_forward()
    expect(domain_control).to_have_value("finance-commercial")
    cards.first.locator("a").click()
    page.wait_for_url("**/projects/2026-09-05-financial-metrics/")
    page.locator('.case-topics a[href$="domain=finance-commercial"]').click()
    page.wait_for_url(url + "?domain=finance-commercial")
    expect(cards).to_have_count(2)
    page.goto(url + "?capability=unknown&domain=risk-fraud", wait_until="networkidle")
    expect(cap_control).to_have_value("")
    expect(domain_control).to_have_value("risk-fraud")
    expect(cards).to_have_count(2)
    cap_control.select_option("data-science")
    expect(cards).to_have_count(1)
    expect(cards.first).to_contain_text("fake job posts")
    print(len(cap_ids)*len(domain_ids), "library states, contextual counts, matched labels, reset, deep links and history passed.")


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
        check_library(page, origin)
        page.locator(".project-card a").first.click()
        page.locator("#finding").wait_for()
        page.go_back()
        expect(page.get_by_role("combobox", name="Technical capability")).to_have_value("data-science")
        expect(page.locator(".project-card")).to_have_count(1)
        page.locator(".wordmark").click()
        page.wait_for_url(origin + "/")
        page.locator(".chart-source a").click()
        page.wait_for_url("**/projects/2026-08-15-online-retail-customer-growth/")
        page.locator(".primary-nav a[href='/about/']").click()
        page.wait_for_url(origin + "/about/")
        assert page.locator("a[href='mailto:hadi.budhy@gmail.com']").count() >= 2
    print("Keyboard, navigation, filters and all 36 monthly values passed at both widths.")


def seller_funnel(page, origin):
    data = json.loads((OUT / "data/olist-revops-metrics.json").read_text())["channels"]
    for width in WIDTHS:
        page.set_viewport_size({"width":width,"height":900})
        page.goto(origin + "/projects/?domain=sales-revops", wait_until="networkidle")
        expect(page.locator(".project-card")).to_have_count(2)
        expect(page.locator(".project-card a").nth(0)).to_have_attribute("href", "/projects/2026-12-25-bank-telemarketing-targeting/")
        page.locator(".project-card a[href='/projects/2026-12-21-olist-revops/']").click()
        page.wait_for_url(origin + "/projects/2026-12-21-olist-revops/")
        page.locator('a[href="#seller-window"]').click()
        toggle = page.get_by_role("checkbox", name="Use the same monthly lead mix for every channel")
        for days in (14,30,60):
            button = page.get_by_role("button", name=f"{days} days", exact=True)
            button.press("Enter")
            expect(button).to_have_attribute("aria-pressed","true")
            key = f"d{days}"
            for adjusted in [False,True]:
                for i,channel in enumerate(data.values()):
                    rate = channel["adjusted"][key] if adjusted else channel[key]["active"]/channel["leads"]
                    row = page.locator(".coverage-method").nth(i)
                    expect(row).to_contain_text(f"{rate:.2%}")
                    expect(row).to_contain_text(f"{channel[key]['active']} linked sellers")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                toggle.press("Space")
    print("Sales & revenue operations, six seller funnel scenarios at five widths passed.")


def healthcare(page, origin):
    for width in WIDTHS:
        page.set_viewport_size({"width":width, "height":900})
        page.goto(origin + "/projects/?domain=healthcare", wait_until="networkidle")
        expect(page.locator(".project-card")).to_have_count(2)
        page.locator(".project-card a[href='/projects/2026-12-20-emergency-care/']").click()
        page.wait_for_url(origin+"/projects/2026-12-20-emergency-care/")
        page.locator("a[href='#wait-drivers']").click()
        for hour,total,share in [(4,"52,226","73.0%"),(8,"32,134","83.9%"),(12,"16,589","86.4%")]:
            button = page.get_by_role("button",name=f"Over {hour}h",exact=True)
            button.press("Enter")
            expect(button).to_have_attribute("aria-pressed","true")
            expect(page.locator(".wait-tool")).to_contain_text(total)
            expect(page.locator(".wait-tool")).to_contain_text(share)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("Healthcare filter and all three thresholds passed at five widths.")


def fresh_review(page, origin):
    final = json.loads((OUT / "data/fresh-retail-metrics.json").read_text())["final"]
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 850})
        page.goto(origin + "/", wait_until="networkidle")
        page.locator('.lead-project a[href*="fresh-retail"]').click()
        page.wait_for_url(origin + "/projects/2026-12-19-fresh-retail-stockouts/")
        page.locator('a[href="#review-capacity"]').click()
        local = page.get_by_role("checkbox", name="Allocate reviews by store assortment size")
        expect(local).to_be_checked()
        for size in (2500,5000,10000):
            button = page.get_by_role("button", name=f"{size:,}", exact=True)
            button.press("Enter")
            expect(button).to_have_attribute("aria-pressed", "true")
            for names in [("quota","localModel"),("partial28","model")]:
                for index, key in enumerate(names):
                    expected = final["capacities"][str(size)][key]
                    method = page.locator(".coverage-method").nth(index)
                    expect(method).to_contain_text(f"{expected['hours']:,} flagged hours")
                    expect(method).to_contain_text(f"{expected['hours'] / final['targetHours']:.2%}")
                    expect(method).to_contain_text(f"{expected['stores']} stores")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                local.press("Space")
        page.goto(origin + "/projects/?domain=supply-chain", wait_until="networkidle")
        expect(page.locator(".project-card")).to_have_count(1)
        expect(page.locator(".project-card a")).to_have_attribute("href", "/projects/2026-12-19-fresh-retail-stockouts/")
        page.goto(origin + "/projects/?domain=people-hr", wait_until="networkidle")
        expect(page.locator(".project-card")).to_have_count(1)
        expect(page.locator(".project-card a")).to_have_attribute("href", "/projects/2026-12-22-nhs-workforce-turnover/")
        page.goto(origin + "/projects/?domain=pricing-monetization", wait_until="networkidle")
        expect(page.locator(".project-card")).to_have_count(2)
        expect(page.locator(".project-card a").nth(0)).to_have_attribute("href", "/projects/2026-12-25-hotel-booking-cancellations/")
        expect(page.locator(".project-card a").nth(1)).to_have_attribute("href", "/projects/2026-12-23-zambia-pricing-experiment/")
    print("FreshRetailNet flagship, supply-chain filter and six review scenarios passed at five widths.")


def hiring_paths(page, origin):
    comparison = json.loads((OUT / "data/retail-account-comparison.json").read_text())
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 890})
        page.goto(origin + "/", wait_until="networkidle")
        assert page.locator(".project-card .section-kicker").all_text_contents() == [
            "Data analytics", "Data engineering", "Data science", "Data science", "Data science", "Data analytics", "Business intelligence", "Data analytics",
            "Data science", "Data engineering", "Data science", "Business intelligence", "Data analytics"
        ]
        assert "From data engineering to data science." == " ".join(page.locator("h1").inner_text().split())
        assert page.locator('meta[property="og:title"]').get_attribute("content") == page.title()
        assert "Data Engineering, Analytics & Data Science" in page.title()
        assert page.locator(".chart-explanation").inner_text() == "Orders up 37.7% · Sales per order down 18.8%"
        assert "subject=Interview" in page.locator(".contact-link").get_attribute("href")
        page.locator(".hero-links a[href='/about/']").click()
        page.wait_for_url(origin + "/about/")
        assert page.locator("#experience, .education").count() == 0
        assert page.locator(".independent .project-example a[href*='fake_job_ml_v2.py#L']").count() == 4
        page.locator(".independent a[href^='/projects/']").click()
        page.wait_for_url("**/projects/2026-05-10-fake-job-detection/")
        assert "LightGBM" in page.locator("#finding").inner_text()
        page.go_back()
        page.locator("a[href*='online-retail-customer-growth']").click()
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
    page.locator('.case-topics a[href$="capability=business-intelligence"]').tap()
    page.wait_for_url(origin + "/projects/?capability=business-intelligence")
    expect(page.get_by_role("combobox", name="Technical capability")).to_have_value("business-intelligence")
    page.get_by_role("button", name="Reset filters").tap()
    page.wait_for_url(origin + "/projects/")
    page.goto(origin + "/projects/2026-12-19-fresh-retail-stockouts/", wait_until="networkidle")
    page.get_by_role("button", name="10,000", exact=True).tap()
    page.locator(".quota-toggle").tap()
    expect(page.locator(".coverage-method").first).to_contain_text("220,960 flagged hours")
    page.goto(origin+"/projects/2026-12-21-olist-revops/",wait_until="networkidle")
    page.get_by_role("button",name="60 days").tap()
    page.locator(".quota-toggle").tap()
    expect(page.locator(".coverage-method").nth(1)).to_contain_text("4.03%")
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
            static = browser.new_page(java_script_enabled=False)
            static.goto(origin + "/projects/")
            assert static.locator(".project-card").count() == sum(
                value(front_matter(p.read_text(encoding="utf-8")), "published") == "true"
                for p in PROJECTS.glob("*.md")
            )
            static.close()
            check_routes(page, origin, errors)
            interact(page, origin)
            hiring_paths(page, origin)
            fresh_review(page, origin)
            healthcare(page, origin)
            seller_funnel(page, origin)
            touch(browser, origin)
        finally:
            browser.close()
            server.shutdown()
            for error in errors:
                print(error)
    assert not errors, f"{len(errors)} browser failures"


if __name__ == "__main__":
    main()
