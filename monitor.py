
import os
import re
import requests
from datetime import datetime, date
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = (
    "https://reserve.489ban.net/client/"
    "ougatou/0/plan/availability/daily#content"
)

TARGET = date(2026, 12, 31)
TOPIC = os.environ["NTFY_TOPIC"]


def notify(message):
    response = requests.post(
        f"https://ntfy.sh/{TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": "Ougatou Hotel Alert",
            "Priority": "5",
            "Click": URL,
            "Tags": "hotel,bell"
        },
        timeout=20
    )
    response.raise_for_status()


def check_availability():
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

        page.get_by_text(
            re.compile(r"2026年\s*12月")
        ).first.wait_for(timeout=30000)

        # 12月のカレンダーを特定
        calendars = page.locator("table").filter(
            has_text=re.compile(r"2026年\s*12月")
        )

        if calendars.count() != 1:
            raise RuntimeError(
                "12月のカレンダーを特定できません"
            )

        calendar = calendars.first

        # 31日のセルを特定
        cells = calendar.locator("td").filter(
            has_text=re.compile(r"^\s*31(?:\s|$)")
        )

        if cells.count() != 1:
            raise RuntimeError(
                "31日のセルを特定できません"
            )

        cell = cells.first
        status = cell.inner_text()
        html = cell.inner_html()

        print("取得した表示:", status)
        print("取得したHTML:", html)

        # 空室判定
        if re.search(r"[▲△○〇◯]", status):
            notify(
                "王ヶ頭ホテル 2026年12月31日"
                "に空室が見つかりました！\n" + URL
            )
            print("空室あり：通知送信")

        elif re.search(r"[×✕✖]", status):
            print("満室：監視継続")

        elif re.search(r"[－―—]", status):
            print("予約受付対象外")

        else:
            raise RuntimeError(
                "空室状態を判定できません"
            )

        browser.close()


if __name__ == "__main__":
    today = datetime.now(
        ZoneInfo("Asia/Tokyo")
    ).date()

    if today <= TARGET:
        check_availability()
    else:
        print("監視期間終了")
