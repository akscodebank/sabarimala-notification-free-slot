import os
from playwright.sync_api import sync_playwright
import requests

LOGIN_URL = "https://sabarimalaonline.org"
NTFY_TOPIC = os.environ["NTFY_TOPIC"].strip()


def send_alert(title: str, message: str):
  requests.post(
      f"https://ntfy.sh{NTFY_TOPIC}",
      data=message.encode("utf-8"),
      headers={"Title": title, "Priority": "high"},
      timeout=15,
  )


def run():
  with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent=(
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like"
            " Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
    )
    page = context.new_page()

    print("Opening login page...")
    response = page.goto(LOGIN_URL, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(5000)

    status = response.status if response else "No response"
    title = page.title()
    body_snippet = page.locator("body").inner_text()[:300].strip()

    print("HTTP Status:", status)
    print("Page Title:", title)
    print("Page Text:", body_snippet)
    print("Visible inputs:", page.locator("input:visible").count())

    send_alert(
        f"Debug Status {status}",
        f"Title: {title}\nInputs: {page.locator('input:visible').count()}\nText:"
        f" {body_snippet[:150]}",
    )
    browser.close()


if __name__ == "__main__":
  run()
