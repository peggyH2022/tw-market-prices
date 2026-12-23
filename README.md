# tw-market-prices（純公開台股收盤價表）

這個公開 repo 只用來每天自動抓取證交所（TWSE）與櫃買中心（TPEx）的全市場收盤價，產生一份 `prices.json`。
**不含任何個人持股、策略邏輯、成本或金額資訊。**

## 設定步驟（只要做一次）

1. 在 GitHub 建立一個 **Public** 的新 repo（建議名稱：`tw-market-prices`）。
2. 把本資料夾裡的 `.github/`、`scripts/` 與 `README.md` 上傳到該 repo 的根目錄（保留資料夾結構）。
3. 到 repo 的 **Actions** 分頁 → 點選 `Export Public TW Market Prices` → 按 **Run workflow** 手動跑第一次。
4. 跑完後 repo 根目錄會出現 `prices.json`，你的公開網址就是：
   ```
   https://raw.githubusercontent.com/<你的GitHub帳號>/tw-market-prices/main/prices.json
   ```
5. 把這串網址貼到資產管家「再平衡與備份 → 公開 `prices.json` 網址」欄位並儲存，手機出門電腦關機時就能直接用 4G/5G 更新收盤價！
