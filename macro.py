import io
import os
from PIL import Image
from playwright.sync_api import sync_playwright
import requests

LOGIN_URL = "https://sabarimalaonline.org"
DARSHAN_URL = "https://sabarimalaonline.org"

USERNAME = os.environ["SITE_USERNAME"]
PASSWORD = os.environ["SITE_PASSWORD"]
NTFY_TOPIC = os.environ["NTFY_TOPIC"]


def send_alert(message: str):
  requests.post(
      f"https://ntfy.sh{NTFY_TOPIC}",
      data=message.encode("utf-8"),
      headers={
          "Title": "Sabarimala Virtual-Q Slot Green!",
          "Priority": "urgent",
          "Tags": "rotating_light,white_check_mark",
      },
      timeout=15,
  )


def has_green_date(page) -> bool:
  # Check Angular Material / calendar date cells for green background or available classes
  css_green = page.evaluate("""() => {
        const cells = document.querySelectorAll('td, button, .mat-calendar-body-cell, .mat-calendar-body-cell-content');
        for (const el of cells) {
            const style = window.getComputedStyle(el);
            const cls = (el.className || '').toString().toLowerCase();
            if (cls.includes('green') || cls.includes('available')) return true;
            const match = style.backgroundColor.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/);
            if (match) {
                const [_, r, g, b] = match.map(Number);
                if (g > 110 && g > r * 1.3 && g > b * 1.3) return true;
            }
        }
        return false;
    }""")
  if css_green:
    return True

  # Pixel fallback: scan the calendar popup area for green date boxes
  screenshot = page.screenshot()
  img = Image.open(io.BytesIO(screenshot)).convert("RGB")
  green_pixels = sum(
      1
      for (r, g, b) in img.getdata()
      if g > 110 and g > r * 1.3 and g > b * 1.3
  )
  return green_pixels > 80


def run():
  with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()

    # 1. Open login page and sign in
    page.goto(LOGIN_URL, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(2000)

    # Fill username/email/mobile and password fields
    inputs = page.locator("input:visible")
    inputs.nth(0).fill(USERNAME)
    inputs.nth(1).fill(PASSWORD)

    # Click Login / Sign In button
    page.locator(
        "button:has-text('Login'), button:has-text('Sign In'),"
        " button[type='submit']"
    ).first.click()
    page.wait_for_timeout(4000)

    # 2. Go to Virtual-Q Darshan page
    if "darshan" not in page.url.lower():
      page.goto(DARSHAN_URL, wait_until="networkidle", timeout=60000)
      page.wait_for_timeout(2000)

    # 3. Click the calendar icon next to "Select Date"
    calendar_btn = page.locator(
        "button[aria-label*='calendar' i], mat-datepicker-toggle button,"
        " .mat-datepicker-toggle button"
    ).first
    if calendar_btn.is_visible():
      calendar_btn.click()
    else:
      # Fallback: click the input box next to Select Date
      page.locator("input[readonly], input[placeholder*='Date' i]").first.click()

    page.wait_for_timeout(1500)

    # 4. Check current month (December) for any green date box
    if has_green_date(page):
      print("GREEN DATE FOUND!")
      send_alert(
          "Green slot detected on Sabarimala Virtual-Q calendar! Open"
          " sabarimalaonline.org immediately."
      )
    else:
      print("All dates still red/unavailable.")

    browser.close()


if __name__ == "__main__":
  run()
