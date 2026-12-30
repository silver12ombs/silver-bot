import os
import re
import requests
from playwright.sync_api import sync_playwright

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_ID = "@silver1240"
URL = "https://" + "metalcharts.org/silver-price"
PRICE_FILE = "last_price.txt"

def format_prices(price_float):
    if price_float is None:
        return "Closed", "Closed"
    oz_str = f"${price_float:,.2f}"
    # هاوکێشەکەی خۆت: ئۆنسە دابەشی 31.1 جارانی 999 (بەبێ ژمارەی دوای خاڵ)
    kilo_val = (price_float / 31.1) * 999
    kg_str = f"${kilo_val:,.0f}"
    return oz_str, kg_str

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
    london_val = None
    us_val = None
    headers = {"User-Agent": "Mozilla/5.0"}
    
    # ١. وەرگرتنی نرخی زیوی لەندەن (Spot XAG/USD)
    try:
        d1 = "api.gold-api" + ".com"
        api_spot = f"https://{d1}/price/XAG"
        r_spot = requests.get(api_spot, timeout=10).json()
        if r_spot.get("price"):
            london_val = float(r_spot["price"])
    except Exception:
        pass

    # ٢. وەرگرتنی نرخی زیوی ئەمریکا (COMEX SI=F)
    try:
        d2 = "query1.finance.yahoo" + ".com"
        api_us = f"https://{d2}/v8/finance/chart/SI=F?interval=1m&range=1d"
        r_us = requests.get(api_us, headers=headers, timeout=10).json()
        price_us = r_us["chart"]["result"][0]["meta"]["regularMarketPrice"]
        if price_us:
            us_val = float(price_us)
    except Exception:
        pass
        
    return london_val, us_val

def fetch_shanghai():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(URL, timeout=60000)
        page.wait_for_timeout(5000)
        text = page.inner_text("body")
        browser.close()
        
        shanghai_match = re.search(r"Shanghai[\s\S]{0,30}?\$(\d+\.\d+)", text)
        western_match = re.search(r"Western[\s\S]{0,30}?\$(\d+\.\d+)", text)
        
        shanghai_val = float(shanghai_match.group(1)) if shanghai_match else None
        western_val = float(western_match.group(1)) if western_match else None
        
        return shanghai_val, western_val

last_state = ""
if os.path.exists(PRICE_FILE):
    with open(PRICE_FILE, "r") as f:
        last_state = f.read().strip()

shanghai_val, western_val = fetch_shanghai()
london_val, us_val = get_global_silver()

final_london_val = london_val if london_val is not None else western_val

sh_oz, sh_kg = format_prices(shanghai_val)
ln_oz, ln_kg = format_prices(final_london_val)
us_oz, us_kg = format_prices(us_val)

current_state = f"{sh_oz}|{ln_oz}|{us_oz}"

if shanghai_val and current_state != last_state:
    msg = (
        f"🇨🇳  <b>SILVER SHANGHAI:</b> <code>{sh_oz}</code>\n"
        f"🇨🇳  <b>KILO SILVER:</b> <code>{sh_kg}</code>\n\n"
        f"🇬🇧  <b>SILVER LONDON:</b> <code>{ln_oz}</code>\n"
        f"🇬🇧  <b>KILO SILVER:</b> <code>{ln_kg}</code>\n\n"
        f"🇺🇸  <b>SILVER COMEX:</b> <code>{us_oz}</code>\n"
        f"🇺🇸  <b>KILO SILVER:</b> <code>{us_kg}</code>\n\n"
        f"@silver1240"
    )
    send_to_telegram(msg)
    with open(PRICE_FILE, "w") as f:
        f.write(current_state)
    print(f"نێردرا: {current_state}")
else:
    print(f"هیچ گۆڕانکارییەک نییە: {current_state}")
