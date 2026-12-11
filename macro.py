import io
import os
from PIL import Image
from playwright.sync_api import sync_playwright
import requests

LOGIN_URL = "https://sabarimalaonline.org"
DARSHAN_URL = "https://sabarimalaonline.org"

USERNAME = os.environ["SITE_USERNAME"]
PASSWORD = os.environ["SITE_PASSWORD"]
NTFY_TOPIC = os.environ["NTFY_TOPIC"].strip()

def send_alert(message: str):
  url = f"https://ntfy.sh{NTFY_TOPIC}"
  response = requests.post(
      url,
      data=message.encode("utf-8"),
      headers={
          "Title": "TEST ALERT: Sabarimala Checker Works!",
          "Priority": "urgent",
          "Tags": "white_check_mark",
      },
      timeout=15,
  )
  print("ntfy response status:", response.status_code)

def has_red_date(page) -> bool:
  css_red = page.evaluate("""() => {
        const cells = document.querySelectorAll('td, button, .mat-calendar-body-cell, .mat-calendar-body-cell-content');
        for (const el of cells) {
            const style = window.getComputedStyle(el);
            const match = style.backgroundColor.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/);
            if (match) {
                const [_, r, g, b] = match.map(Number);
                if (r > 150 && r > g * 1.5 && r > b * 1.5) return true;
            }
        }
        return false;
    }""")
  if css_red:
    return True

  screenshot = page.screenshot()
  img = Image.open(io.BytesIO(screenshot)).convert("RGB")
  red_pixels = sum(
      1
      for (r, g, b) in img.getdata()
      if r > 150 and r > g * 1.5 and r > b * 1.5
  )
  print("Red pixels counted:", red_pixels)
  return red_pixels > 80

def run():
  with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()

    # 1. Open login page
    print("Opening login page...")
    page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)

    inputs = page.locator("input:visible")
    print("Visible inputs found:", inputs.count())
    inputs.nth(0).fill(USERNAME)
    inputs.nth(1).fill(PASSWORD)

    page.locator(
        "button:has-text('Login'), button:has-text('Sign In'),"
        " button[type='submit']"
    ).first.click()
    page.wait_for_timeout(5000)
    print("URL after login:", page.url)

    # 2. Go to Virtual-Q Darshan page
    if "darshan" not in page.url.lower():
      page.goto(DARSHAN_URL, wait_until="domcontentloaded", timeout=60000)
      page.wait_for_timeout(3000)
    print("URL on darshan page:", page.url)

    # 3. Click the calendar icon next to "Select Date"
    calendar_btn = page.locator(
        "button[aria-label*='calendar' i], mat-datepicker-toggle button,"
        " .mat-datepicker-toggle button"
    ).first
    if calendar_btn.is_visible():
      calendar_btn.click()
    else:
      page.locator("input[readonly], input[placeholder*='Date' i]").first.click()

    page.wait_for_timeout(2000)

    # 4. TEST: Check for RED dates
    if has_red_date(page):
      print("RED DATE DETECTED (TEST SUCCESS)!")
      send_alert(
          "Test passed! Red dates detected on Sabarimala calendar. Ready to"
          " switch to GREEN."
      )
    else:
      print("No red color found.")

    browser.close()

if __name__ == "__main__":
  run()
