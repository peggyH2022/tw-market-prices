#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抓取台灣上市（TWSE）與上櫃（TPEx）全市場最新公開收盤價，
輸出精簡版 prices.json。不含任何個人持股、策略或敏感資料。
"""

import json
import os
import time
import urllib.request

OUT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prices.json")


def fetch_json(url, timeout=20):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; TWMarketPrices/1.0)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def main():
    quotes = {}
    twse_count = 0
    tpex_count = 0
    market_date = ""

    # 1) TWSE 上市（含大多數台股 ETF）
    try:
        rows = fetch_json("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL")
        for r in rows:
            code = str(r.get("Code", "")).strip().upper()
            close_str = str(r.get("ClosingPrice", "")).replace(",", "").strip()
            name = str(r.get("Name", "")).strip()
            if not market_date and r.get("Date"):
                market_date = str(r.get("Date")).strip()
            if code and close_str and close_str not in ("-", "--", ""):
                try:
                    price = float(close_str)
                    if price > 0:
                        quotes[code] = {"p": round(price, 4), "n": name}
                        twse_count += 1
                except ValueError:
                    pass
    except Exception as e:
        print("TWSE fetch warning:", e)

    # 2) TPEx 上櫃（含上櫃股票與債券 ETF）
    try:
        rows = fetch_json("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes")
        for r in rows:
            code = str(r.get("SecuritiesCompanyCode", "")).strip().upper()
            close_str = str(r.get("Close", "")).replace(",", "").strip()
            name = str(r.get("CompanyName", "")).strip()
            if code and code not in quotes and close_str and close_str not in ("-", "--", "----", ""):
                try:
                    price = float(close_str)
                    if price > 0:
                        quotes[code] = {"p": round(price, 4), "n": name}
                        tpex_count += 1
                except ValueError:
                    pass
    except Exception as e:
        print("TPEx fetch warning:", e)

    if not quotes:
        raise SystemExit("無法取得任何收盤價資料，略過寫入。")

    payload = {
        "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S +0800", time.gmtime(time.time() + 8 * 3600)),
        "marketDate": market_date,
        "count": len(quotes),
        "quotes": quotes,
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print(f"OK: TWSE={twse_count}, TPEx={tpex_count}, total={len(quotes)} -> {OUT_PATH}")


if __name__ == "__main__":
    main()
