# TASK-Schedule 排程

雲端排程每日報告系統 —— 每天清晨自動產生六份 A4 PDF 戰情報表（搭配 Obsidian 筆記與雲端分派），以 ReportLab 排版、由共用核心驅動，可在本機或 GitHub Actions 雲端排程執行。

> 三份報告共用一套設計系統（依《Daily Report Typography Guide》：墨藍黑 / 科技青 / 暖琥珀 / 活力橘紅 / 抹茶綠品牌色、A4 547pt 網格、雙字型中文/拉丁排版、燈號系統），各報告的分節色皆由同一組品牌色階衍生、部分保留身分。

---

## 六份報告

| 報告 | 內容 | 排程（Asia/Taipei） | 版面風格 |
|---|---|---|---|
| **Financial Intelligence** | 每日投資趨勢：台股全市場融資/融券餘額、美股 VIX、美債殖利率、外匯、商品/加密，含 NFP/CPI 總經頁、進出場訊號與資產配置矩陣；P1 頭版為「今日情報摘要」跨域卡（需 key）＋8 則市場情報動態卡 | `30 7 * * *`（07:30） | Bloomberg 風格量化儀表板（7 頁主題漏斗：情報→總覽→權益→債匯→商品→配置與標的→總經儀表板） |
| **Global Intelligence** | 每日全球情報：6 大領域即時情報速讀（地緣、總經、AI/半導體、生技、硬體/能源、航太與量子科技）——每頁 8 張動態 RSS 小卡（即時語料庫檢索，GIVEN-WHEN-THEN 三欄摘要需 key）＋編輯精選 fallback；P1 趨勢速覽含發燒關鍵字 Top 20 | `30 7 * * *`（07:30） | 智庫級主題卡版面（7 頁：P1 趨勢速覽＋6 領域頁） |
| **Spiritual Intelligence** | 每日靈性覺察：人類圖、西洋占星、紫微斗數、八字、梅花易數，加易經六爻與塔羅，含五維度 AI 導引 | `30 7 * * *`（07:30） | 戰情卡片式編輯排版（7 頁：七術——五術＋易經＋塔羅） |
| **Investigation Intelligence**（台股技術趨勢日報） | 加權指數均線／成交量／KD／MACD 六項投票判定多空，搭配 KD 時機給出買進評估；32 產業類股依產業分組逐類判讀（類股 KD 以市值龍頭股代算）、相對強弱與資金輪動、每日自我回測。純規則、不需 LLM；PDF 上傳 Drive `ScheduleReport/financial_investigation` | 同 CI 排程（06:18） | 技術分析儀表板（7 頁：總覽→大盤技術→電子→傳產→消費/金融→輪動→方法論） |
| **Incarnation Intelligence**（靈魂回溯與生成計劃，**私人但可公開**） | 人類圖完整本命（26 啟動點→類型/權威/定義/人生角色/輪迴交叉）× 每日流日：被放大的空白中心、暫時接通的通道、具身練習、近 7 日回溯（讀私人日記 life/dreams）與未來 7 日生成計劃。規則＋自寫內容庫；PDF（含回溯）只上 Drive `ScheduleReport/spiritual_incarnation`；MD/JSON（無日記文字）依 Library 契約檔名隨 daily-notes artifact 匯入 Obsidian_Library（2026-12-11 起） | 同 CI 排程（06:18） | 覺察手札（7 頁：今日→我的設計→流日×本命→具身→回溯→生成計劃→方法論） |
| **Innovation Intelligence**（全球生態脈動與轉折報告） | 20 個免金鑰地球系統資料源：全球每日氣溫、CO2/CH4、聖嬰、南北極海冰、海溫距平熱力圖、地震／災害警報／野火／火山、地磁；斷點・折返點・轉捩點偵測與 Gymnasium 偵測器回測；人類的回應（再生能源、排放）與台灣在地（天氣、PM2.5、河川洪水）。P1「比昨天多了什麼」；Drive `ScheduleReport/global_innovation` | 同 CI 排程（06:18） | 圖表／地圖優先（7 頁：脈動→自然生態事件→大氣→海洋與冰→轉折偵測→人類×台灣→方法論） |

---

## 架構

```
TASK-Schedule/
├── core/                         # 共用核心（三份報告共同使用）
│   ├── design_tokens.py          #   主色 / 字級 / A4 網格 / 燈號（單一真相來源）
│   ├── fonts.py                  #   可攜字型解析 + 註冊（Windows/Linux/CI 通用）
│   ├── pdf_engine.py             #   雙字型 en()、標準樣式、表頭、頁尾、A4 文件工廠
│   ├── scheduler_base.py         #   BaseReportScheduler：階段化 pipeline + 優雅退回
│   ├── obsidian_writer.py        #   泛用 Markdown 寫檔
│   ├── data/                     #   fetchers（TWSE/RSS/Yahoo/財政部/BLS）＋ divination/astro（七術）
│   ├── retrieval/                #   統一檢索層：ingest→dedup→rank→retrieve（Phase 1 已開發）
│   ├── llm.py                    #   Gemini 敘事增強（缺 key 自動退回樣板）
│   └── dispatch/                 #   Drive 上傳 / Gmail 寄送（介面已定義，待接憑證）
├── Financial_Intelligence/       # 各報告：scheduler + pdf_generator + obsidian_writer
├── Global_Intelligence/          #   （＋ Spiritual 的 systems_data.py 為七術單一資料源）
├── Spiritual_Intelligence/
├── Investigation_Intelligence/         #   台股技術趨勢日報：indicators（純函式指標/判定）＋analysis＋PDF
├── Incarnation_Intelligence/     #   靈魂回溯與生成計劃（私人）：content 內容庫＋journal＋PDF；引擎在 core/data/human_design.py
├── Innovation_Intelligence/ #  全球生態脈動與轉折：detect（轉折）＋sandbox（Gymnasium 回測）＋analysis＋PDF
├── config/                       # 設定（含範本；真實設定已 gitignore）
├── data/                         # 檢索語料庫＋LLM 用量＋macro 快取＋台股價量歷史 twstock/（commit 進 repo 跨 CI run 持久）
├── scripts/fetch_fonts.py        # 下載開源 CJK 字型
├── main.py                       # 統一入口
├── requirements.txt
├── .github/workflows/daily_reports.yml   # GitHub Actions 雲端排程測試
└── fonts/                        # 字型（執行期產生，已 gitignore）
```

**資料流（每份報告一致）：**

```
BaseReportScheduler.run()
  ├─ fetch_data()    → 真實來源（免 key：TWSE / RSS）；失敗或缺 key 自動退回 sample
  ├─ synthesize()    → 計分 / 評級（Financial）/ 資料整理
  ├─ render_pdf()    → 呼叫該報告的 pdf_generator（使用 core.pdf_engine）
  ├─ render_obsidian()→ 寫 Obsidian Markdown（使用 core.obsidian_writer）
  └─ dispatch()      → Drive 上傳 / Gmail（未設憑證時安全略過）
```

每一階段都被 `try/except` 包覆：**任何單一來源失敗都不會讓整條 pipeline 崩潰**——這讓排程在沒有 API key 的 CI 環境也能端到端產出報告。

---

## 快速開始

### 1. 安裝相依套件
```bash
pip install -r requirements.txt
```

### 2. 取得 CJK 字型（繁體中文必要）
```bash
python scripts/fetch_fonts.py        # 下載 Noto Sans TC 到 fonts/
```
> Linux / CI 也可改用系統字型：`sudo apt-get install -y fonts-droid-fallback fonts-liberation`
> 無字型時可檢查：`python main.py --fonts`

### 3. 產生報告
```bash
python main.py                      # 三份全部（今天）
python main.py financial            # 只跑 Financial
python main.py all --date 2026-08-11 --output-dir ./out
python main.py --list               # 看排程時間
python main.py --stats              # 檢索語料庫健康度（各 feed 活躍度 / 領域分布 / 未分類樣本）
python main.py --reclassify         # 以目前關鍵字重新分類語料庫既有項目
```
PDF 與 Obsidian 筆記會輸出到 `output/`。

---

## GitHub Actions 雲端排程測試

`.github/workflows/daily_reports.yml` 提供：

- **排程觸發**：每日 23:30 UTC（= 隔日 07:30 Asia/Taipei；2026-08-27 起，避開 GitHub 尖峰時段跳票）自動跑 `main.py all`。
- **手動 / push 觸發**：`workflow_dispatch` 可在 Actions 頁面手動執行；push 時也會跑一次驗收。
- **步驟**：安裝 reportlab/PyYAML/feedparser → `apt-get install fonts-droid-fallback` → `python main.py all` → 把產出的 PDF 上傳為 artifact（保留 14 天）。

推上 GitHub 後到 **Actions** 分頁即可看到執行結果與下載 PDF。沒有設定任何 Secret 也能跑（自動使用 sample data）。

---

## 設定與 Secrets（選用）

不須任何設定即可離線執行。要接個人設定時，複製範本：

```bash
cp config/spark.yaml.example config/spark.yaml             # 輸出目錄、Drive、RSS、收件 email
cp config/birth-profile.yaml.example config/birth-profile.yaml   # Spiritual 本命資料（含個資，勿提交）
```

| 想啟用的功能 | 設定方式 |
|---|---|
| LLM 摘要/導引（Global GIVEN-WHEN-THEN、Spiritual 導引） | 環境變數 `GEMINI_API_KEY`（CI 用同名 Secret） |
| Google Drive 上傳 | 環境變數 `GOOGLE_APPLICATION_CREDENTIALS`（指向 service-account JSON）＋ `DRIVE_FOLDER_ID`（或 config 的 `drive_folder_id`） |
| Gmail 寄送 | 同上憑證 ＋ `config/spark.yaml` → `spiritual.notify_email` |
| Spiritual 本命資料 | `config/birth-profile.yaml`（已 gitignore） |
| Global RSS 來源 | `config/spark.yaml` → `global.rss_feeds` |

> 🔒 個人資料（本命設定、email、Drive ID、API key）一律走環境變數 / GitHub Secret / config，**不寫在原始碼裡**。

### GitHub Actions Secrets（CI 雲端排程用）
推上 GitHub 後，到 **Settings → Secrets and variables → Actions → New repository secret** 加入：

| Secret 名稱 | 用途 | 何時需要 |
|---|---|---|
| `GEMINI_API_KEY` | 啟用 LLM 摘要與導引 | 想啟用 Global/Spiritual 的 AI 內容時 |
| `BLS_API_KEY` | BLS API 額度 25 → 500 請求/日（[免費註冊](https://data.bls.gov/registration_engine.htm)） | 選用；未設照常以免 key 模式抓 NFP/CPI |
| `GCP_SA_KEY` | GCP service-account JSON **整份內容** | 啟用 Drive 上傳時 |
| `DRIVE_FOLDER_ID` | Drive 目標資料夾 ID | 啟用 Drive 上傳時 |

設好後每日排程自動啟用對應功能；沒設的維持安全略過。詳見 workflow 的 `Provision GCP service-account key` 步驟。

### 如何取得金鑰
**1. Gemini API Key（LLM 用）**
- 到 [Google AI Studio](https://aistudio.google.com/apikey) →「Get API key」→「Create API key」。
- 免費額度足夠每日報告使用；複製 key → 存成 GitHub Secret `GEMINI_API_KEY`（或本機環境變數）。

**2. GCP service account（Drive 上傳用）**
- [Google Cloud Console](https://console.cloud.google.com/) 建專案 → 啟用 **Google Drive API**。
- 「IAM 與管理 → 服務帳戶」建立 service account → 下載 **JSON 金鑰**。
- 在 Google Drive 建資料夾，把 service account email（`xxx@yyy.iam.gserviceaccount.com`）加為**編輯者**；資料夾 URL 中 `folders/` 後面那段即 `DRIVE_FOLDER_ID`。⚠️ service account 沒有儲存配額，一般「我的雲端硬碟」資料夾會被 403 拒絕——請在**共用雲端硬碟（Shared Drive）內**建資料夾（Workspace 帳號；uploader 已帶 `supportsAllDrives`）。
- JSON 金鑰**整份內容**存成 Secret `GCP_SA_KEY`；資料夾 ID 存成 `DRIVE_FOLDER_ID`。

---

## 設計系統

- **品牌色**（依《Daily Report Typography Guide》）：墨藍黑 `#1C2333` / 科技青 `#0E7C86` / 暖琥珀 `#E8A33D` / 活力橘紅 `#EF6F53` / 抹茶綠 `#6B8F71`，暖紙底 `#FAF9F6`，含完整色階 ramp 與狀態色（單一真相來源：`core/design_tokens.py`）。
- **燈號**：🟢 進場 `#2E8B4F` / 🟡 觀望 `#B9791C` / 🔴 減碼 `#D64545`
- **網格**：A4、左右邊距 24pt、可列印寬 **547pt**；標準 4 欄表格 `[65,125,100,257]`
- **字型**：CJK（Noto Sans TC）為主，拉丁/數字可選用 Liberation Sans（`en()` 雙字型切換 + XML 跳脫）
- 各報告的「分節色」（市場/領域/七術）皆由上述同一組品牌色階衍生，部分保留各報告身分（例：Spiritual 保留暖色卡片底、紫微用品牌 plum `#7A4B6B`）。

### 統一頁首規範（2026-08-18 起，三報告所有頁面一致）
每頁頁首由 `core.pdf_engine.make_title_row()` 統一產生，解剖順序：
1. **Eyebrow**：報告系列名（8pt 淡灰），如 `Financial Intelligence`。
2. **主標題列**：章節/頁面名（16pt 墨藍）靠左；**發布日期＋星期**（`2026-08-18（二）`）以 11pt 分節色靠右——日期是標題帶的一部分，不再是頁尾小字。
3. **副標題**：單行淡色**脈絡資訊**（資料來源／範圍），**不得重述內文**（例：`資料：美國財政部・BLS｜殖利率每日、總經月度`）。
4. **分隔線**：全寬 1.5pt 分節色細線，間距全報告一致。
輔助規則：內文小標不顯示開發用色碼（`#hex`）；Global 每頁只有一個標題列（摘要卡與領域 1 共享第 1 頁，領域標記改為色字行）；Spiritual 副標題只放地點與頁次，七術內容留在內文卡片。

---

## 資料來源

每份報告都「能免 key 就接真實資料，缺 key / 失敗就優雅退回 sample」，所以 CI 無 secret 也能端到端跑。

| 報告 | 真實來源 | 免 key？ | 缺來源時 |
|---|---|---|---|
| **Financial** | Yahoo Finance（VIX / DXY / 黃金 / BTC / 原油） | ✅ | 退回 sample |
| **Financial** | 美國財政部每日殖利率曲線 CSV（2Y / 10Y / 利差） | ✅ | 退回 sample |
| **Financial** | Fear & Greed 指數（alternative.me） | ✅ | 退回 sample |
| **Financial** | TWSE 全市場融資/融券餘額（MI_MARGN 加總） | ✅ | 退回 sample |
| **Global** | 18 條跨領域 RSS（含 NASA/SpaceNews/Quantum Insider/Physics World）（含 NASA/SpaceNews/Ars Technica Space/Aviation Week/Reuters 航太源）（BBC/半島/聯合國/CNBC/經濟學人/TechCrunch/TechNews/iThome/ScienceDaily/IEEE Spectrum/Electrek）→ 檢索語料庫＋即時補充 | ✅（需 `feedparser`） | 退回編輯樣板 |
| **Spiritual** | Swiss Ephemeris（`pyswisseph`）算當日太陽/月亮/水星真實位置 | ✅（需 `pyswisseph`） | 退回 sample 七術資料 |
| **Innovation** | ERA5、NOAA GML/CPC/SWPC/OISST（ERDDAP）、NSIDC、USGS、GDACS、NASA EONET、Smithsonian、Coral Reef Watch、Our World in Data、Open-Meteo（天氣／空品／GloFAS） | ✅ | 各來源獨立失敗、對應圖表標「待補」 |
| **Investigation** | TWSE 加權指數 OHLC（MI_5MINS_HIST）＋市場成交（FMTQIK）＋類股指數（MI_INDEX type=IND）＋類股成交（BFIAMU）＋市值龍頭（OpenAPI t187ap03_L × STOCK_DAY_ALL）；Yahoo 龍頭股日 OHLC | ✅ | 沿用 `data/twstock/` 歷史庫；龍頭 KD 標「待補」；無歷史庫時樣本（頁首標示） |

> 三份報告現在 **完全零 key**——沒有任何欄位需要 API key，CI 無 secret 即可跑真實資料。

### 待啟用（程式碼已就緒，待你補 key / 憑證）
- **LLM 敘事增強**：`core/llm.py` 已接 Gemini SDK——設 `GEMINI_API_KEY` 即啟用 Global 的 What/Why/So What（報告級 + 每則主題）與 Spiritual 導引；缺 key 自動退回編輯樣板。
- **Google Drive 上傳 / Gmail**：`core/dispatch/` 已實作，待補 GCP service account 憑證（見下方「Google Drive 上傳」）。

### 尚未開發（路線圖）
- **remote vector store（GCP）**：目前語料以 JSONL commit 回 repo 跨 CI run 持久，remote backend 介面已預留。

---

## 路線圖

| 項目 | 狀態 |
|---|---|
| 統一檢索層 Phase 1（ingest / dedup / BM25 / 持久化 / 補充編輯） | ✅ 已開發（`core/retrieval/`） |
| 統一檢索層 Phase 2 — 來源擴充（18 條跨領域 RSS（含 NASA/SpaceNews/Quantum Insider/Physics World）（含 NASA/SpaceNews/Ars Technica Space/Aviation Week/Reuters 航太源））＋語意分類 | ✅ 已開發（2026-08-21） |
| 統一檢索層 Phase 2 — embedding 混合檢索（cosine 55% + BM25 45%） | ✅ 已開發（2026-08-21，`core/retrieval/embed.py`；批次 256 維、計入每日額度守門、無 key 自動退回 BM25） |
| 統一檢索層 Phase 3（Financial / Spiritual 也消費同一層） | ✅ 已開發（2026-08-26，Spiritual RSS＋Financial Market Intelligence 動態卡共用語料庫） |
| NFP 非農就業接入（BLS） | ✅ 已開發（2026-08-26，P2 總經頁圖表；支援 `BLS_API_KEY` 提升額度） |
| 域分類關鍵字擴充＋語料重分類（未分類 28%→12%） | ✅ 已開發（2026-08-26，`python main.py --reclassify`） |
| 語料庫健康監控 | ✅ 已開發（2026-08-26，`python main.py --stats`：feed 活躍度／領域分布／未分類樣本） |
| PDF metadata（author/subject/keywords） | ✅ 已開發（2026-08-26，`core/pdf_engine.new_doc`） |
| 跨域情報關聯（G）：Financial 訊號 × Global 語料趨勢 →「今日情報摘要」 | ✅ 已開發（2026-08-26，`core/cross_domain.py`；Financial P1 頭版 WHAT/WHY/SO_WHAT 卡＋Obsidian callout，需 `GEMINI_API_KEY`，缺 key 靜默略過） |
| Financial 方案 C「主題歸堆」分頁重整 | ✅ 已開發（2026-08-27：P2 決策總覽收總經 live 表、利差計算表入債匯頁、配置矩陣入標的頁、四張總經圖集中 P7；P2 統一標準頁首+信號色評級卡） |
| Financial P1 新聞卡多樣化＋摘要去重、P5 六商品＋走勢圖 | ✅ 已開發（2026-08-27：`_pick_diverse`＋`_dedup_summary`；白銀/銅/天然氣即時報價＋黃金/BTC 三月走勢圖；徽章墨藍底超連結） |
| 字型靜態化（可變字型 Thin 隱形字修復） | ✅ 已修復（2026-08-27，`fetch_fonts.py` 以 fonttools instancer 產靜態 wght 400/700＋註冊真粗體＋CI 統一用靜態 Noto；小字白字徽章重見天日） |
| Emoji 缺字映射（☒ 消除） | ✅ 已修復（2026-08-27，`core/pdf_engine.en()` 單一通道映射：燈號→信號色 ●、箭頭→▲▼→、勾→✓；fontTools cmap 掃描三份 PDF 零缺字） |
| LLM 空回應根因修復（思考預算） | ✅ 已修復（2026-08-31：flash-lite 強制思考 ≥512 token 且計入 `max_output_tokens`，舊上限 420/600/250+320N 全數低於或貼近下限 → 每次回空、三段式/跨域卡從未真正渲染；改釘 `thinking_budget=512`＋上限 1600/800+320N＋空回應 log.warning 帶 finish_reason） |
| Global 新聞卡改 GIVEN-WHEN-THEN | ✅ 已開發（2026-08-31：每則新聞卡顯示「GIVEN 前提／WHEN 事件／THEN 影響」三行帶標籤欄位（舊版只放 WHAT 且無標籤）；P1 智庫摘要同步改 GIVEN/WHEN/THEN；Financial/Spiritual 呈現不變；每頁解析健康度印在 CI log `GWT[domain] n/6`） |
| remote store（GCP） | ⏸ 暫緩（先用語料 commit-back 機制觀察） |
| Drive 上傳 / Gmail（`core/dispatch/`） | 🔧 已實作，待接 GCP service account 認證 |

---

## 未來評估開發項目（2026-08-27 專案收尾盤點）

### A. 僅需設定即可啟用（程式已就緒，零開發）

| 項目 | 動作 | 效益 |
|---|---|---|
| Drive 自動上傳／Gmail（F） | GitHub Secrets 加 `GCP_SA_KEY`＋`DRIVE_FOLDER_ID`（資料夾須在共用雲端硬碟） | 每日 PDF 自動歸檔，突破 artifact 14 天保留限制 |
| BLS 高額度 | Secret 加 `BLS_API_KEY`（[免費註冊](https://data.bls.gov/registration_engine.htm)） | NFP/CPI 請求額度 25→500/日，降低快取失敗風險 |
| 本機 LLM 內容 | 本機設 User 級 `GEMINI_API_KEY` | 本機也能看跨域摘要卡與 GIVEN-WHEN-THEN 動態卡 |

### B. 中期優化候選（小～中工作量）

| 項目 | 說明 | 前置 |
|---|---|---|
| H 報表歷史對比 | 昨日 vs 今日 PDF 自動 diff：關鍵指標變化標注、頁面差異摘要（`main.py --diff` 或報表新區塊；本機已裝 pymupdf 可直接做文字層比對） | artifact 需保留兩日，或 Drive 歸檔後取歷史檔 |
| Global 徽章對比統一 | 部分領域徽章白字對比不足（琥珀底 ~1.9:1、抹茶綠 ~3.4:1），可比照 Financial 改墨藍 chip | 無 |
| 域分類持續調校 | `--stats` 的未分類樣本引導關鍵字擴充（目前 ~12%）；Global P1 趨勢表可考慮排除「未分類」列 | 無 |
| Spiritual 卦象大圖 | 易經頁下半空間可放當日卦象向量大圖＋動爻標記（視覺分析建議） | `systems_data` 需提供動爻結構化欄位 |
| P5 走勢圖擴充 | 白銀/銅歷史圖（`commodity_*` TTL 快取機制已就緒，加 fetcher 呼叫即可） | 無 |

### C. 長期／大工程（原評估路線）

| 項目 | 說明 |
|---|---|
| I 互動式 Dashboard | Web UI 取代/補充 PDF——指標即時查看、歷史趨勢互動圖（Streamlit/Gradio 或靜態 HTML＋JSON 資料，可掛 GitHub Pages） |
| J 多租戶／個人化 | 不同使用者→不同報表組合與內容（`config/spark.yaml`＋`birth-profile.yaml` 已有個人化雛形，需多設定檔路由） |
| 檢索層 remote store（GCP） | 語料從 commit-back 換成遠端 vector store；介面已預留（`CorpusStore` 合約） |

### D. 維運觀察項（不需開發，持續留意）

- **排程可靠性**：cron 已改 22:18 UTC（06:18 台北，避開 :00/:30 尖峰）；持續觀察延遲情況。
- **LLM 額度**：每日約 17–25 次呼叫（守門上限 60）；G-W-T 卡＋跨域摘要上線後重新觀察分佈，CI log 的 `GWT[domain] n/6` 與空回應 warning 是解析健康度指標。
- **CI artifact**：保留 14 天；長期歸檔依賴 A 項的 Drive 啟用。

---

---

## 進階資料層（已實作）

### Spiritual — 七術真實計算
`core/data/divination.py` 每日計算全部七術（皆免 key；前五術為即時計算，易經/塔羅為排程生成）：
- **西洋占星**：Swiss Ephemeris（`pyswisseph`）算太陽/月亮/水星黃道位置與相位 orb。
- **人類圖**：太陽黃經 → 64 閘門 Mandala 對應 + 動爻。
- **紫微斗數**：`lunar_python` 日支定位流日命宮 + 干支輪轉四化。
- **八字**：`lunar_python` 取當日干支（年/月/日柱）+ 五行動能。
- **梅花易數**：太陽黃經取上下卦 + 日序取動爻，得當日卦象。
任一術算不出就保留該頁靜態樣板。

### LLM 敘事增強（Gemini，key 選用）
`core/llm.py` 用官方 `google-genai` SDK。設 `GEMINI_API_KEY` 後：
- **Global**：RSS 即時快訊 → Gemini 萃取 **What / Why / So What**（報告級摘要卡 ＋ 每則主題卡的三段拆解）；缺 key 則主題卡顯示原始分析。
- 缺 key / 套件未裝 / API 失敗 → 一律自動退回編輯樣板（CI 即走此路徑）。

### 統一檢索層（Retrieval Layer · Phase 1 已開發）
`core/retrieval/` —— 跨來源 ingest → 去重 → 排序 → 檢索的共用層，Global 為首個消費者，架構上未來 Financial / Spiritual 也可共用（即專案路線圖的「統一檢索層」）。

**✅ 已開發（Phase 1，免 key、免 infra）：**
- `CorpusStore`：JSONL 語料庫存於 `data/retrieval/`，**commit 進 repo 以跨 CI run 累積**（runner 為拋棄式）；exact + overlap-coefficient 近似去重；30 天自動清理。介面設計成日後可換 GCP remote backend。
- `ingest`：正規化 + 關鍵字 domain 分類（地緣 / 巨觀 / IT-AI / 生技 / 硬體能源）。
- `retrieve`：BM25 評分 × 新近度衰減 × 來源權重；domain 過濾模式保留該領域項目排序。
- Global：每次抓 RSS 即 ingest；`synthesize` 每領域 retrieve 近 7 日項目，在 PDF 每頁加「🔍 即時檢索補充」區塊（**補充、不取代**編輯骨架）。
- Workflow：排程執行時把累積語料 commit 回 repo（`data/**` 不在 push paths-filter，不會重觸發）。

**⏳ 未開發（Phase 2 / 3）：**
- **Phase 2**：embedding 語意檢索 + vector store + 擴充智庫 RSS 來源 + store 換 remote backend（待 `GEMINI_API_KEY` + GCP）。
- **Phase 3**：Financial / Spiritual 也消費同一檢索層 = 完整「統一」願景。

### Macro Dashboard（已併入每日 Financial 第 6 頁）
原獨立的月度 Macro Digest 已退役，改為**每日 Financial 的第 6 頁**：美債殖利率曲線圖 + 近 12 個月 CPI / Core CPI 年增率趨勢圖；第 3 頁的總經表也改為即時值。月頻資料（BLS）走 **TTL 快取**（`data/macro_cache.json`：BLS 7 天、殖利率 1 天），由 CI commit 回 repo 跨 run 持久——每日 run 不重抓月度資料。獨立版仍可手動產出：`python main.py macro`。

### Google Drive 上傳（service account，選用）
每份報告的 PDF 自動上傳到 Drive——一個根資料夾下，每份報告各自的子資料夾（Financial / Global / Spiritual / Macro）。缺憑證時安全略過（CI 即如此）。

**設定步驟**（service account，最適合無人值守排程）：
1. 到 [Google Cloud Console](https://console.cloud.google.com/) 建專案，啟用 **Google Drive API**。
2. 「IAM 與管理 → 服務帳戶」建立一個 service account，下載 **JSON 金鑰**。
3. 在 Google Drive 的**共用雲端硬碟（Shared Drive）內**建一個資料夾，把 service account 的 email（如 `xxx@yyy.iam.gserviceaccount.com`）加為**編輯者**。（SA 無儲存配額，上傳到一般「我的雲端硬碟」會 403；共用雲端硬碟不受此限。）
4. 設環境變數：
   - `GOOGLE_APPLICATION_CREDENTIALS` = 金鑰 JSON 的路徑
   - 在 `config/spark.yaml` 設 `drive_folder_id`（資料夾 URL 中 `folders/` 後面那段 ID）
5. GitHub Actions：把金鑰 JSON 內容存成 Secret `GCP_SA_KEY`，workflow 寫成檔案再設環境變數（見 workflow 註解）。

> 排程自動在根資料夾下建立/重用 `Financial`、`Global`、`Spiritual`、`Macro` 四個子資料夾。

---

## Docker

提供 `Dockerfile`，可在本機或雲端容器內跑完整 pipeline：

```bash
docker build -t spark-schedule .
docker run --rm -v "$PWD/output:/app/output" -v "$PWD/fonts:/app/fonts" spark-schedule all
docker run --rm -e GEMINI_API_KEY=... -e GOOGLE_APPLICATION_CREDENTIALS=/key.json -v ... spark-schedule all
```

映像檔基於 `python:3.11-slim`，預裝字型（fonts-noto-cjk）與所有相依套件。

## 測試

```bash
pip install pytest
pytest -q          # 模組測試 + 煙霧測試（三份日報 + macro 產 PDF、頁數正確）
```

CI 會在 push / PR 時自動跑 pytest。

---

## 附註

- 本專案進場時，多數 `.py` / `.md` 其實是被冠錯副檔名的 `.docx` 二進位檔，已全數還原為真實純文字（6 個 `.py` 通過 `py_compile`）。原始 Word 檔備份在本機 `_docx_backup/`（已 gitignore），確認無誤後可刪除。
- 詳細規格見各資料夾的 `*_Design_Spec.md` / `*_API_and_Code_Spec.md` / `*_Cloud_Architecture_Spec.md`。
