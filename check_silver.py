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

def get_us_comex_silver():
    try:
        # وەرگرتنی نرخی گرێبەستی ئۆنسەی زیوی ئەمریکا (COMEX SI=F)
        host = "query1.finance." + "yahoo.com"
        api = f"https://{host}/v8/finance/chart/SI=F?interval=1m&range=1d"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(api, headers=headers, timeout=10).json()
        price = r["chart"]["result"][0]["meta"]["regularMarketPrice"]
        if price:
            return f"${float(price):.2f}"
    except Exception:
        pass
    return None

def fetch_prices():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(URL, timeout=60000)
        page.wait_for_timeout(5000)
        text = page.inner_text("body")
        browser.close()
        
        shanghai_match = re.search(r"Shanghai(?:\s+Spot)?\s+(\$\d+\.\d+)", text)
        western_match = re.search(r"Western(?:\s+Spot)?\s+(\$\d+\.\d+)", text)
        premium_match = re.search(r"Premium\s+([+-]\$\d+\.\d+)", text)
        
        shanghai = shanghai_match.group(1) if shanghai_match else None
        western = western_match.group(1) if western_match else None
        premium = premium_match.group(1) if premium_match else None
        
        return shanghai, western, premium

last_state = ""
if os.path.exists(PRICE_FILE):
    with open(PRICE_FILE, "r") as f:
        last_state = f.read().strip()

shanghai, western, premium = fetch_prices()
us_price = get_us_comex_silver()

current_state = f"{shanghai}|{western}|{us_price}"

if shanghai and current_state != last_state:
    msg = (
        f"⚪️ <b>تازەترین نرخەکانی زیو (Silver)</b>\n\n"
        f"🇨🇳 <b>زیوی شەنگەهای (Shanghai):</b> <code>{shanghai}</code>\n"
        f"🇬🇧 <b>زیوی لەندەن (London Spot):</b> <code>{western or 'داخراوە'}</code>\n"
        f"🇺🇸 <b>زیوی ئەمریکا (COMEX):</b> <code>{us_price or 'داخراوە'}</code>\n"
        f"📊 <b>جیاوازی شەنگەهای (Premium):</b> <code>{premium or '-'}</code>\n\n"
        f"⏱ <i>نوێکرایەوە لەگەڵ گۆڕانی نرخ</i>"
    )
    send_to_telegram(msg)
    with open(PRICE_FILE, "w") as f:
        f.write(current_state)
    print(f"نێردرا: {current_state}")
else:
    print(f"هیچ گۆڕانکارییەک نییە: {current_state}")
