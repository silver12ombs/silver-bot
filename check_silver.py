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

def get_global_silver():
    london_spot = None
    us_comex = None
    headers = {"User-Agent": "Mozilla/5.0"}
    
    # ١. وەرگرتنی نرخی زیوی لەندەن (Spot XAG/USD)
    try:
        d1 = "api.gold-api" + ".com"
        api_spot = f"https://{d1}/price/XAG"
        r_spot = requests.get(api_spot, timeout=10).json()
        if r_spot.get("price"):
            london_spot = f"${float(r_spot['price']):.2f}"
    except Exception:
        pass

    # ٢. وەرگرتنی نرخی زیوی ئەمریکا (COMEX SI=F)
    try:
        d2 = "query1.finance.yahoo" + ".com"
        api_us = f"https://{d2}/v8/finance/chart/SI=F?interval=1m&range=1d"
        r_us = requests.get(api_us, headers=headers, timeout=10).json()
        price_us = r_us["chart"]["result"][0]["meta"]["regularMarketPrice"]
        if price_us:
            us_comex = f"${float(price_us):.2f}"
    except Exception:
        pass
        
    return london_spot, us_comex

def fetch_shanghai():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(URL, timeout=60000)
        page.wait_for_timeout(5000)
        text = page.inner_text("body")
        browser.close()
        
        shanghai_match = re.search(r"Shanghai[\s\S]{0,30}?(\$\d+\.\d+)", text)
        western_match = re.search(r"Western[\s\S]{0,30}?(\$\d+\.\d+)", text)
        premium_match = re.search(r"Premium[\s\S]{0,30}?([+-]\$\d+\.\d+)", text)
        
        shanghai = shanghai_match.group(1) if shanghai_match else None
        western_site = western_match.group(1) if western_match else None
        premium = premium_match.group(1) if premium_match else None
        
        return shanghai, western_site, premium

last_state = ""
if os.path.exists(PRICE_FILE):
    with open(PRICE_FILE, "r") as f:
        last_state = f.read().strip()

shanghai, western_site, premium = fetch_shanghai()
london_spot, us_comex = get_global_silver()

final_london = london_spot or western_site

current_state = f"{shanghai}|{final_london}|{us_comex}"

if shanghai and current_state != last_state:
    msg = (
        f"⚪️ <b>تازەترین نرخەکانی زیو (Silver)</b>\n\n"
        f"🇨🇳 <b>زیوی شەنگەهای (Shanghai):</b> <code>{shanghai}</code>\n"
        f"🇬🇧 <b>زیوی لەندەن (London Spot):</b> <code>{final_london or 'داخراوە'}</code>\n"
        f"🇺🇸 <b>زیوی ئەمریکا (COMEX):</b> <code>{us_comex or 'داخراوە'}</code>\n"
        f"📊 <b>جیاوازی شەنگەهای (Premium):</b> <code>{premium or '-'}</code>\n\n"
        f"⏱ <i>نوێکرایەوە لەگەڵ گۆڕانی نرخ</i>"
    )
    send_to_telegram(msg)
    with open(PRICE_FILE, "w") as f:
        f.write(current_state)
    print(f"نێردرا: {current_state}")
else:
    print(f"هیچ گۆڕانکارییەک نییە: {current_state}")
