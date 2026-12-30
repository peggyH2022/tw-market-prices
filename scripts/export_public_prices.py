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


def fetch_json(url, timeout=20, retries=2):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; TWMarketPrices/1.0)",
                    "Accept": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except Exception as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(2)
    raise last_err


def load_existing_prices():
    if not os.path.exists(OUT_PATH):
        return {}, ""
    try:
        with open(OUT_PATH, "r", encoding="utf-8") as f:
            old = json.load(f)
        return dict(old.get("quotes") or {}), str(old.get("marketDate") or "")
    except Exception:
        return {}, ""


def iso_date_from_any(s):
    s = str(s or "").strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) == 7 and s.isdigit():
        return f"{int(s[:3]) + 1911:04d}-{s[3:5]}-{s[5:7]}"
    return s


def fetch_twse_mi_index():
    """優先抓取證交所正式盤後行情 MI_INDEX（當日 15:00 前即更新，不再慢一天）。"""
    j = fetch_json("https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?type=ALLBUT0999&response=json")
    if j.get("stat") != "OK":
        raise RuntimeError(f"MI_INDEX stat={j.get('stat')}")
    mdate = iso_date_from_any(j.get("date", ""))
    out = {}
    for tbl in j.get("tables", []):
        fields = tbl.get("fields") or []
        data = tbl.get("data") or []
        if "證券代號" in fields and "證券名稱" in fields and "收盤價" in fields and data:
            ic = fields.index("證券代號")
            inm = fields.index("證券名稱")
            ip = fields.index("收盤價")
            for row in data:
                if len(row) <= max(ic, inm, ip):
                    continue
                code = str(row[ic]).strip().upper()
                name = str(row[inm]).strip()
                close_str = str(row[ip]).replace(",", "").strip()
                if code and close_str and close_str not in ("-", "--", ""):
                    try:
                        price = float(close_str)
                        if price > 0:
                            out[code] = {"p": round(price, 4), "n": name}
                    except ValueError:
                        pass
    return out, mdate


def main():
    old_quotes, old_market_date = load_existing_prices()
    quotes = dict(old_quotes)  # 保留既有報價，避免單邊 API 逾時洗掉另一邊市場
    twse_count = 0
    tpex_count = 0
    market_date = ""

    # 1) TWSE 上市（優先抓正式盤後 MI_INDEX，失敗才 fallback OpenAPI STOCK_DAY_ALL）
    twse_codes = set()
    try:
        mi_quotes, mi_date = fetch_twse_mi_index()
        if mi_quotes:
            quotes.update(mi_quotes)
            twse_codes.update(mi_quotes.keys())
            twse_count = len(mi_quotes)
            market_date = mi_date
            print(f"TWSE MI_INDEX OK: {twse_count} ({market_date})")
    except Exception as e:
        print("TWSE MI_INDEX warning (fallback to OpenAPI):", e)

    if twse_count == 0:
        try:
            rows = fetch_json("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL")
            for r in rows:
                code = str(r.get("Code", "")).strip().upper()
                close_str = str(r.get("ClosingPrice", "")).replace(",", "").strip()
                name = str(r.get("Name", "")).strip()
                if not market_date and r.get("Date"):
                    market_date = iso_date_from_any(r.get("Date"))
                if code and close_str and close_str not in ("-", "--", ""):
                    try:
                        price = float(close_str)
                        if price > 0:
                            quotes[code] = {"p": round(price, 4), "n": name}
                            twse_codes.add(code)
                            twse_count += 1
                    except ValueError:
                        pass
        except Exception as e:
            print("TWSE OpenAPI fetch warning:", e)

    # 2) TPEx 上櫃（含上櫃股票與債券 ETF）
    try:
        rows = fetch_json("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes")
        for r in rows:
            code = str(r.get("SecuritiesCompanyCode", "")).strip().upper()
            close_str = str(r.get("Close", "")).replace(",", "").strip()
            name = str(r.get("CompanyName", "")).strip()
            if code and close_str and close_str not in ("-", "--", "----", ""):
                try:
                    price = float(close_str)
                    if price > 0:
                        if code not in twse_codes:
                            quotes[code] = {"p": round(price, 4), "n": name}
                            tpex_count += 1
                except ValueError:
                    pass
    except Exception as e:
        print("TPEx fetch warning:", e)

    if twse_count == 0 and tpex_count == 0:
        raise SystemExit("無法取得任何新收盤價資料，略過寫入。")

    payload = {
        "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S +0800", time.gmtime(time.time() + 8 * 3600)),
        "marketDate": market_date or old_market_date,
        "count": len(quotes),
        "quotes": quotes,
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print(f"OK: TWSE={twse_count}, TPEx={tpex_count}, total={len(quotes)} -> {OUT_PATH}")


if __name__ == "__main__":
    main()
