
import os
import requests
from datetime import datetime, date
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

# 監視対象日（現在はテスト用）
TARGET = date(2026, 12, 31)

BASE_URL = "https://reserve.489ban.net/client/ougatou/0"

URL = BASE_URL + "/plan/availability/daily#content"

TARGET_ISO = TARGET.strftime("%Y-%m-%d")
TARGET_ENCODED = TARGET.strftime("%Y%%2F%m%%2F%d")
TARGET_LABEL = f"{TARGET.year}年{TARGET.month}月{TARGET.day}日"

BOOKING_URL = (
    BASE_URL + "/plan/search?date="
    + TARGET_ENCODED + "&roomCount=1"
)

TOPIC = os.environ["NTFY_TOPIC"]


def notify(message):
    response = requests.post(
        f"https://ntfy.sh/{TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": "Ougatou Hotel Alert",
            "Priority": "5",
            "Click": BOOKING_URL,
            "Tags": "hotel,bell"
        },
        timeout=20
    )
    response.raise_for_status()


def check_availability():
    now = datetime.now(ZoneInfo("Asia/Tokyo"))

    print("チェック日時:", now.isoformat())
    print("監視対象:", TARGET_LABEL)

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

        cell = page.locator(
            f'p[class~="{TARGET_ISO}"]'
        )

        cell.wait_for(
            state="attached",
            timeout=30000
        )

        if cell.count() != 1:
            raise RuntimeError(
                "対象日付を一意に特定できません"
            )

        cell.locator("i").first.wait_for(
            state="attached",
            timeout=30000
        )

        print("取得したHTML:", cell.inner_html())

        if cell.locator(".fa-xmark").count() > 0:
            print("満室：監視継続")

        elif cell.locator(".fa-minus").count() > 0:
            print("予約受付対象外：監視継続")

        elif cell.locator(
            f'a[href*="date={TARGET_ENCODED}"]'
        ).count() > 0:

            if cell.locator(
                ".fa-triangle-exclamation"
            ).count() > 0:
                status = "残りわずか"
            else:
                status = "空室あり"

            print(status)

            notify(
                f"王ヶ頭ホテル {TARGET_LABEL}\n"
                f"{status}！\n"
                "予約サイトを確認してください。\n"
                + BOOKING_URL
            )

            print("スマホへの通知送信完了")

        else:
            raise RuntimeError(
                "空室状態を判定できません"
            )

        browser.close()

    print("チェック正常終了")


if __name__ == "__main__":
    today = datetime.now(
        ZoneInfo("Asia/Tokyo")
    ).date()

    if today <= TARGET:
        check_availability()
    else:
        print("監視期間終了")
