# TASK-Schedule 開發指南（Claude Session 接續用）

雲端排程每日報告系統：六份 7 頁 A4 PDF（Financial / Global / Spiritual / Investigation 台股技術趨勢 / Incarnation 靈魂回溯〔私人〕 / Innovation 全球生態脈動），
GitHub Actions cron `18 19 * * *`（19:18 UTC＝名目 03:18 台北；實際落地
受佇列延遲 2.5-7h+）＋**本機 watchdog 主力**（Windows 排程 `TASK-Schedule Watchdog`
每日 **07:00 台北**跑 `scripts/watchdog_dispatch.py`＋StartWhenAvailable，當日無
in_progress/綠燈 run 則 API dispatch 補跑——dispatch 不排隊）產出，共用 `core/` 核心
（ReportLab 排版、RSS 檢索語料庫、Gemini 選用增強、統一設計 token）。
詳細規格見 README.md 與各報告資料夾的 `*_Spec.md`。

## 當前狀態（2026-12-12 蒸餾）

> 完整時間軸（2026-09-04 ~ 2026-12-11）在 `docs/HISTORY.md`；**新條目 append 到該檔**，本節只留現況。

- **交付三層**：本機 watchdog **07:00 台北**（主產出器，繞佇列；07:00＝23:00 UTC 已在美股收盤後
  2h+）→ repo watchdog `.github/workflows/report_watchdog.yml` 09:48/12:48（保當天；GITHUB_TOKEN
  可觸發 workflow_dispatch；實際落地常延到傍晚）→ session 人工（最後手段）。cron 19:18 UTC 只是彩券。
  生產 run 的測試已移到 artifact 上傳之後（continue-on-error），dispatch→artifact 約 2'46"。
- **本機 watchdog 綁電腦**（2026-12-12 重註冊於本機）：任務只存在註冊它的那台 Windows——
  **換主機開發時要在新主機重註冊**（`pythonw.exe scripts\watchdog_dispatch.py`，工作目錄＝repo 根，
  Daily 07:00、`-StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries`、
  Interactive 登入身分——token 取自 `git credential fill`）。健康檢查：`output/watchdog.log`
  每日一行；Actions 出現 `workflow_dispatch` 事件即為本機層補跑。
- **2026-12-11 Incarnation「私人但可公開」**：PDF 留 `output/private/` → Drive only；
  MD/JSON 走公開 `output/obsidian_vault/` 入 Obsidian_Library（第九串流），兩檔無日記文字（測試釘住）。
- **2026-11-30 更名**：`TWStock_Intelligence`→`Investigation_Intelligence`、
  `GlobalInnovation_Intelligence`→`Innovation_Intelligence`；report_id、`data/` 路徑、
  Drive 子資料夾、類別名**刻意不改**（改了斷歷史）。
- **2026-12-17 3I 強化**（詳見 HISTORY 與各 Spec 12-17 章節）：Investigation 新增籌碼庫 `data/twstock/chips.json`（每日補最近 40 交易日、融資晚公布會後補）；Innovation 來源 20→**21**（台灣長期氣候）、海溫多一輪重試；Incarnation 月亮時間軸在 P6、長期主題在 P7。三份仍 7 頁，各有最壞情況版面測試。
- 目前處於**觀察驗收期**（見下節）——沒有異常就不要主動改版。

## 常用指令

```bash
python main.py all            # 產六份每日報告到 output/（macro 月報不含在 all）
python main.py twstock        # 台股技術趨勢日報（需 data/twstock 歷史庫）
python scripts/backfill_twstock.py   # 歷史庫深度回補（本機、單程序、~20 分）
python scripts/backtest_twstock.py   # 趨勢/買進模型回測
python main.py financial      # 單份；--date / --output-dir 可用
python main.py --stats        # 語料庫健康度（feed 活躍度/領域分布/未分類樣本）
python main.py --reclassify   # 以現行關鍵字重分類語料
python -m pytest -q           # 全測試（~40s；含三份報告煙霧測試）
python scripts/fetch_fonts.py # 重建 fonts/ 靜態字型（見下方字型地雷）
```

## 地雷與慣例（血淚教訓，勿再踩）

1. **字型**：`fetch_fonts.py` 用 fonttools instancer 把 Noto TC 可變字型
   實例化為靜態 wght=400/700。ReportLab 遇 variable font 會嵌**預設實例
   （Thin）**，小字白字會趨近隱形。任何字面調整後，用 fontTools cmap 掃
   PDF 逐字符驗證零缺字（emoji 皆不在字集 → `en()` 的 `_map_emoji` 已自動
   映射成 ●▲→✓ 等安全字符；新增特殊符號先查 cmap）。
2. **ReportLab 圖表**：時間序列要用 `HorizontalLineChart`——類別軸在 X。
   `VerticalLineChart` 是「類別軸垂直」，圖會側躺（已修正，勿回頭）。
3. **CI 與 commit**：push 尖端 commit 的標題**與內文**都不可含 skip-ci 標記
   字樣；語料/快取（`data/`）的 chore commit 放中間，實質 commit 收尾。
   跑報告或測試都會 ingest 語料 → `git checkout` 切分支前先 commit `data/`。
4. **驗證慣例**：改版面後至少（a）全套件 pytest（b）`python main.py all`
   產出（c）頁數 = 7/7/7（d）pymupdf 抽文字/像素驗證重點區塊在新位置。
   本機已裝 pymupdf；宣稱「已完成」必須有本輪真實工具輸出佐證。
5. **LLM**：CI 有 GEMINI_API_KEY（gemini-flash-lite-latest，每日額度守門
   60 於 `data/llm_usage.json`）；本機未設 → 本機跑是無 LLM fallback 路徑。
   LLM 相關功能（Global GIVEN-WHEN-THEN 卡、跨域摘要卡）要看效果請看
   CI artifact；`generate()` 的 `max_tokens` **必須 > 思考下限 512＋內容**
   （flash-lite 思考 token 計入 max_output_tokens，2026-08-31 前上限
   420/600 太低 → 每次回空、功能從未渲染而 CI 全綠；已釘
   thinking_budget=512 並在空回應時 log.warning，新增呼叫點照此辦理）。
6. **開發流程**：feature branch → 邏輯分層 commit → fast-forward merge
   main → push → 等 CI 綠（全套測試＋建置＋頁數斷言）→ 回報。2026-10-08
   起 Galen 同意**先 push 後驗收**：本機僅跑快速防線（check_encoding＋
   目標測試）即可推，完整驗收交 CI；版面/字型類變更仍建議本機先跑
   `main.py all`＋pymupdf 目視（CI 只驗頁數不驗視覺）。使用者偏好繁中
   回報、重大變更先提方案。
7. **決策欄位缺值要「可見失敗」**：verdict/訊號分的輸入（vix/dxy/
   spread_10y2y/tw_margin/fear_and_greed）抓不到時 scheduler 一律設 None
   → 報告顯示「數據待補」，**不可靜默沿用 sample**（2026-09-04 ^VIX 被
   Yahoo 限流，樣本 28.4 會偽造恐慌買點、當日實值僅 ~14）；展示型欄位
   （gold/btc/t10/tws…）仍可退回 sample。Yahoo 抓取已加 query1→query2
   鏡像備援（`_yahoo_chart`），`test_market_snapshot_or_skip` 為 ≥5/8
   符號軟門檻——單一符號缺席屬正常第三方行為，不是 CI 失敗。
8. **RSS 摘要是原始 HTML，截斷前必先消毒**：WordPress 全文 feed
   （Electrek/SpaceNews/QuantumInsider）的 summary 帶完整標籤；任何截斷
   （store 的 `[:500]`、卡片的 `[:200]`）都可能切在標籤中間，未閉合殘骸
   過得了 `<[^>]+>` 剝除、又被 `en()` 黏進 `<font>` 包裹躲過轉義 →
   paraparser「invalid attribute name」炸掉整份報告（2026-09-07；地雷在
   語料躺 5 天、等 BM25 排名洗牌把它選進卡片才引爆）。規則：外部文字
   一律先 `core.text_clean.strip_html()` 再截斷；`en()` 的 `_LATIN_RUN_RE`
   字元類別**不可**含 `<`/`>`（會把殘骸黏進 font 標籤內）；語料由
   `sanitize_summaries()` 維持純文字（`compact()` 每日自癒）。
9. **時間基準要同源：顯示用什麼欄位，篩選/排序就用什麼欄位**：2026-09-08
   前語料的「時效」全靠 `fetched_at`（我們幾時抓到），卡片卻顯示
   `published`——而 fetcher 根本沒帶 published（1483 筆全空），導致一週
   前舊文天天以「新鮮」身分入選。規則：`fetch_rss_items` 必帶
   `published/updated`；`retrieve._age_days` 以 published 優先、無則退
   fetched_at；新增任何時間欄位時，顯示端與過濾端必須掛同一個來源。
   另：排程器用到的新 fetcher 記得加進檔頭 import——NameError 會被
   BaseReportScheduler 的 catch-all 吃掉、整份報告靜默退回全樣本
   （2026-09-08 fetch_twse_institutional 實例，日志只有一行 WARNING）。
10. **中文字元間歇性傳輸損毀（U+FFFD）**：模型工具呼叫內容在傳輸層偶發
   單一中文字元壞成替換字元（一個 3-byte 字＝3 個 U+FFFD；同字常在旁邊
   完好，證與生成無關）。損毀後檔案仍是合法 UTF-8——import/測試/CI 全綠，
   只在版面或 prompt 露出（2026-09-08 共 10 起：【、權、止、衝、陽…）。
   防線：`scripts/check_encoding.py` 已掛 CI（checkout 後 fail-fast）與
   pre-commit（`git config core.hooksPath .githooks` 一次性啟用）；大量
   寫入中文靜態資料後仍應即時目視。未來報告資料的字串斷言可掛同一入口。
11. **隱私（public repo）**：日記只讀 `daily/life`＋`daily/dreams`（CI sparse checkout＋
   唯讀 deploy key `JOURNAL_DEPLOY_KEY`），**永不讀 `daily/work`**；日記文字不進 log、
   `data/`、公開 MD/JSON。新增任何輸出前先確認不會落到公開 artifact／commit。
12. **TWSE 限流回 HTTP 307**：回補務必單程序、間隔 ≥2 秒；只有 TWSE 明確回「沒有符合條件
   的資料」才記休市（曾把抓取失敗誤記休市、永久跳過 7 個交易日）。
13. **多來源抓取各自隔離**：`IncompleteRead` 不是 OSError——`_get` 攔所有例外＋重試；
   零來源成功時不寫快照。新報告的 fetcher／live test 要加 timeout 或 marker 隔離。
14. **Drive**：`DRIVE_FOLDER_ID` 本身就是 ScheduleReport，`DRIVE_PATH` 寫相對路徑；
   `drive.file` 授權對使用者手建資料夾 files.get 回 404，不可靠名稱比對跳層。
15. **CI**：語料推送用 `git pull --rebase`＋失敗降級 `::warning::`（避免撞 main push 染紅 run）；
   逾時診斷用 check-runs annotations API；報告日期＝建置時台北曆。
16. **Incarnation 內容**：人類圖交點用真交點（平均交點錯兩爻）；語氣＝邀請不指令、不做負面
   預測；只引短名稱、釋義全自寫（版權）。

## 觀察驗收期（2026-11-30 歸檔；三份新報告上線後）

2026-11-29 新增三份報告（twstock／incarnation〔私人〕／innovation），已推 main、CI 綠燈、
Drive 路徑確認。Galen 決議「先收尾歸檔，後續再觀察驗收」——接續時先逐項看下表，
有異常再開發；**沒有異常就不要主動改版**。

**2026-11-30 更名（Galen）**：資料夾／檔名前綴 `TWStock_Intelligence` → `Investigation_Intelligence`、`GlobalInnovation_Intelligence` → `Innovation_Intelligence`（中文名不變）。**刻意不改**：report_id （`twstock`／`innovation`，即 `main.py` 子命令）、資料庫路徑（`data/twstock`、`data/global_innovation`——改了會斷歷史）、Drive 子資料夾、類別名 `TWStockReportScheduler`。Drive 上 11-29/30 的舊檔名維持原樣。

| 報告 | 驗收觀察點（看哪裡） |
|---|---|
| 全部 | 排程 run（event=schedule）每日成功、六份 PDF 皆 7 頁；Drive 各子資料夾每日一份（push 觸發會多傳，屬已知行為） |
| twstock | `data/twstock/` 每個交易日由 schedule run commit 增量（sectors +1、TAIEX 當月更新）；12-29 前後龍頭名單 30 日重算；P7 回測數字隨資料延伸 |
| incarnation | PDF 只在 Drive `spiritual_incarnation`、daily-reports artifact **不得出現**；MD/JSON **應出現**在 daily-notes artifact 且經 Obsidian_Library 入庫（2026-12-11 起「私人但可公開」，兩檔無日記文字）；Galen 寫 life/dreams 後回溯頁出現內容、日誌只記天數 |
| innovation | 每日 log「來源成功 20/20」（SST 應 via NCEI）；12-01 起 P1「比昨天多了什麼」有內容（`data/global_innovation/state.json` 由 schedule run commit）；GDACS 只剩近 7 日事件；下雨時河川狀態是否合理轉「偏高」 |

可能的後續（皆待 Galen 決定）：陸地氣溫月熱力圖（GISTEMP，已原型）、NASA FIRMS 火點（需註冊）、
twstock 結論回饋 Financial 台股燈號、Human Design 四箭頭／擢升落陷、twstock 繪圖遷移到 `core/charts.py`、
Gemini 儲值後各報告的 AI 敘事。

## 接下來最可能做的事（2026-10-02 結案盤點）

- **下次開發從 B3 門檻軌道開始**（2026-10-02 決議）：確定性規則＋自動開
  GitHub Issue，不需 LLM。資料源＝已上線的 JSON digest（signal_score、域
  熱度、feed 活躍度）；前置：`data/` 存歷史 signal_score（比照
  llm_usage.json 模式）供「連續 N 日」判斷。例：score ≤ -2 連 3 日 → 開
  Issue；某 feed 連 7 日 0 條 → 開換源 Issue（--stats 自動化）。
- 社群/agent 管線（09-30 評估四軌道）：A1 Library 匯入**已完成上線**
  （10-08 驗證：`raw/reports/` 自 09-30 連續累積、import-reports.yml＋
  fetch_reports.py 每日自動 commit——14 天保留死線已解除）；A2 Gemini
  儲值 **pending**（10-08 仍 402——第 30 天，儲值同時解鎖 Phase 2
  評論生成與既有報告 LLM 內容恢復；402 已有當日短路，log 乾淨）；B4
  評論生成模組可先以 fallback 路徑開發；Phase 4 發文前才註冊平台
  （Threads/Mastodon/Telegram）＋起草免責/AI 揭露文案。
- 設定即用：Drive 上傳（GCP_SA_KEY/DRIVE_FOLDER_ID——已評估不啟用）、
  BLS_API_KEY、本機 Gemini key
- 中期：H 報表歷史對比（pymupdf 已裝）、Global 徽章對比統一、域分類調校、
  易經卦象大圖、P5 白銀/銅走勢圖；（可選）CI 把 digest commit 進 repo
  擺脫 artifact 14 天限制
- 長期：I 互動 Dashboard、J 多租戶、檢索層 remote store
- 維運：cron 可靠性觀察、LLM 額度、artifact 14 天保留

細節與前置條件見 README.md 路線圖與「未來評估開發項目」區塊。
