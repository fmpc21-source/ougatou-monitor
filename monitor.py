
from playwright.sync_api import sync_playwright

URL = (
    "https://reserve.489ban.net/client/"
    "ougatou/0/plan/availability/daily#content"
)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    page = browser.new_page(
        locale="ja-JP",
        timezone_id="Asia/Tokyo"
    )

    page.goto(
        URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_timeout(10000)

    print("===== PAGE TITLE =====")
    print(page.title())

    print("===== PAGE TEXT =====")
    print(page.locator("body").inner_text())

    print("===== TABLE COUNT =====")
    print(page.locator("table").count())

    print("===== DECEMBER HTML =====")

    elements = page.get_by_text(
        "2026年12月", exact=False
    )

    for i in range(min(elements.count(), 10)):
        element = elements.nth(i)
        html = element.evaluate(
            """el => {
                let node = el;
                for (let i = 0; i < 3; i++) {
                    if (node.parentElement) {
                        node = node.parentElement;
                    }
                }
                return node.outerHTML;
            }"""
        )
        print(html[:30000])

    print("===== DAY 31 HTML =====")

    days = page.get_by_text("31", exact=True)

    for i in range(min(days.count(), 20)):
        html = days.nth(i).evaluate(
            """el => el.parentElement.parentElement.outerHTML"""
        )
        print(html[:10000])

    print("===== DEBUG COMPLETE =====")

    browser.close()
