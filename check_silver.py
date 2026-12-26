import os
import re
import requests
from playwright.sync_api import sync_playwright

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_ID = "@silver1240"
URL = "https://" + "metalcharts.org/silver-price"
PRICE_FILE = "last_price.txt"

def send_to_telegram(message):
    base = "https://" + "api.telegram.org/bot"
    api_url = f"{base}{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    requests.post(api_url, data=payload)

def fetch_prices():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(URL, timeout=60000)
        page.wait_for_timeout(5000)
        text = page.inner_text("body")
        browser.close()
        
        shanghai_match = re.search(r"Shanghai Spot\s+(\$\d+\.\d+)", text)
        western_match = re.search(r"Western Spot\s+(\$\d+\.\d+)", text)
        premium_match = re.search(r"Premium\s+([+-]\$\d+\.\d+)", text)
        
        shanghai = shanghai_match.group(1) if shanghai_match else None
        western = western_match.group(1) if western_match else "نەزانراو"
        premium = premium_match.group(1) if premium_match else "نەزانراو"
        
        return shanghai, western, premium

last_price = ""
if os.path.exists(PRICE_FILE):
    with open(PRICE_FILE, "r") as f:
        last_price = f.read().strip()

shanghai, western, premium = fetch_prices()

if shanghai and shanghai != last_price:
    msg = (
        f"⚪️ <b>تازەترین نرخی زیو (Silver)</b>\n\n"
        f"🇨🇳 <b>زیوی شەنگەهای (Shanghai Spot):</b> <code>{shanghai}</code>\n"
        f"🌎 <b>نرخی جیهانی (Western Spot):</b> <code>{western}</code>\n"
        f"📊 <b>جیاوازی نرخ (Premium):</b> <code>{premium}</code>\n\n"
        f"⏱ <i>نوێکرایەوە لەگەڵ گۆڕانی نرخ</i>"
    )
    send_to_telegram(msg)
    with open(PRICE_FILE, "w") as f:
        f.write(shanghai)
    print(f"نرخی نوێ نێردرا: {shanghai}")
else:
    print(f"هیچ گۆڕانکارییەک نییە: {shanghai}")
