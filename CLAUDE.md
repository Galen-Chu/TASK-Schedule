# TASK-Schedule 開發指南（Claude Session 接續用）

雲端排程每日報告系統：六份 7 頁 A4 PDF（Financial / Global / Spiritual / Investigation 台股技術趨勢 / Incarnation 靈魂回溯〔私人〕 / Innovation 全球生態脈動），
GitHub Actions cron `18 19 * * *`（19:18 UTC＝名目 03:18 台北；實際落地
受佇列延遲 2.5-7h+，**watchdog 才是保證機制**）＋**本機 watchdog 主力**
（Windows 排程每日 **09:30 台北**，`scripts/watchdog_dispatch.py`＋
StartWhenAvailable 補跑錯過的觸發，當日無 in_progress/綠燈 run 則 API
dispatch 補跑——dispatch 不排隊）產出，共用 `core/` 核心
（ReportLab 排版、RSS 檢索語料庫、Gemini 選用增強、統一設計 token）。
詳細規格見 README.md 與各報告資料夾的 `*_Spec.md`。

## 當前狀態（2026-12-11 更新）

- 2026-12-11（**Incarnation 開放入庫**，Galen 決策「私人但可公開」，本 session）：
  * MD/JSON digest 改寫公開 `output/obsidian_vault/`（檔名即 Library 契約），
    隨 daily-notes artifact 匯入 Obsidian_Library `raw/reports/{date}/`
    （第九條串流 `Incarnation_Intelligence`）。**兩檔皆無日記文字**（MD＝星盤
    事實＋未來 7 日；JSON＝星盤事實＋`journal_days` 計數，測試釘住）。
  * **PDF 維持私人**：`output/private/` → Drive only（含回溯的日記衍生內容
    只存在 PDF）。**歷史不回填**：舊 MD/JSON 隨 runner 銷毀、Drive 只有 PDF，
    串流自 2026-12-11 後第一個 run 起累積。
  * 同步改：scheduler／obsidian_writer docstring、Spec §4、README 表列、
    workflow 註解、`test_incarnation.py`（改名
    `test_pdf_stays_private_and_digest_has_no_journal_text`，補 MD 無日記斷言）。
- 2026-12-03（首日實戰＋交付路徑優化 2'46" 實測，本 session）：
  * **cron 12-01 檔遲到 20h20m**（12-02 23:38 台北分派成功）→ 產出
    **12-02 日期**報告（日期＝建置時台北曆；watchdog 日切換同源，
    深夜 run 正確歸屬前一日、不誤判覆蓋——邊界案例實證）。
  * **本機 watchdog 09:30 首跑未執行**＝`New-ScheduledTaskSettingsSet`
    預設 `DisallowStartIfOnBatteries=True` 撞上筆電（被擋且不計
    missed，全靜默）。已修：`-AllowStartIfOnBatteries
    -DontStopIfGoingOnBatteries` 重註冊，**12-04 09:30 驗證**。
    **教訓：註冊排程任務必查 SettingsSet 的 battery/idle/network
    預設值。**
  * **repo watchdog 首飛正確**（09:48 檔延遲 2h35m 於 12:23 執行→
    判定當日已覆蓋→no-action→success）。
  * **dispatch→交付優化（b94755d）**：pytest --durations 診斷**修正
    盤中理論**——本機盤中全套僅 97s，CI 的 743-1038s 是 **datacenter
    IP 被來源節流**（「盤中」只是節流強度相關變數；修測試救不了 CI
    節流）。正解＝**測試移出生產 run 關鍵路徑**：push/PR 保持建置前
    閘門；schedule/dispatch 的測試移到 artifact 上傳後＋
    continue-on-error。**實測：dispatch→artifact 2 分 46 秒**（舊路徑
    15-20+ 分）、全 run 含 post-delivery tests 4.0 分鐘綠燈（閘門步驟
    正確 skipped、deferred tests 實跑且通過）。
  * **下一步已決議**：12-04 驗證電池修復版 09:30 watchdog 後，本機
    排程改 **07:00 台北**（＝主產出器；07:03-07:05 交付盤前晨報；
    07:00＝23:00 UTC 冬夏令皆在美股收盤後 2h+，資料地板安全）。
    cron 19:18 降為彩券、repo watchdog 保當天。
- 2026-11-30～12-01（CI 逾時事件＋排程強化，本 session）：
  * **11-30 排程 run 撞 `timeout-minutes: 15` 被取消**（六報告時代的
    pytest 打即時源：同一套 202 tests 63s→743s→1038s，台股盤中慢 12 倍+
    ——測試＋建置撞破天花板）。修：timeout 15→**60**（hang 防線＝
    concurrency cancel-in-progress＋public repo 免費；唯一代價＝失敗通知
    最多晚 60 分）＋actions 全升 **v7**（checkout/setup-python/
    upload-artifact，Node 24 原生，棄用警告歸零）。**時間變異根源未修**：
    新報告 fetcher/測試應加 timeout 或 marker 隔離 live tests（留給各
    報告 session）。診斷鑰匙＝check-runs annotations API。
  * **12-01 排程逾 6.7h 未起跑**（歷史延遲趨勢：10 月 2.5-4h → 11 月底
    4.8-6.7h）→ 組合方案上線：**cron 22:18→19:18 UTC**（計算：最快延遲
    2h25m＋冬令美股收盤 21:00 UTC 地板→最早落地 21:43 安全；中位數 5h40m
    →落地 ~08:58 台北盤前、避開測試慢窗）＋**watchdog**（13:00 台北檢查
    當日 run，無 in_progress/success 則 dispatch——dispatch 不排隊；
    `schtasks /TN "TASK-Schedule Watchdog"`，Interactive 模式＝需登入中）。
    **Cron 決定中位數、watchdog 保證下限。** 日報資料完整性論證：落地在
    22:00 UTC～13:00 台北之間資料集完全相同（前日美股收盤＋前台股交易
    日），提前零損失。
  * **12-02 三層 watchdog 定案＋corpus push race 修復**：19:18 檔首日逾
    7h 未分派（設定端全驗證無誤＝平台 best-effort；19:18 UTC＝美西
    11:18 屬上班高負載帶）→ watchdog 提早 **09:30 台北**（PowerShell
    重灌＋StartWhenAvailable）為主力；新增 **repo watchdog**
    （`.github/workflows/report_watchdog.yml`，09:48/12:48 台北——
    **GITHUB_TOKEN 可觸發 workflow_dispatch**＝反遞迴規則文檔例外，
    免 PAT；own concurrency group；鏈路已實測閉環）。三層：本機 09:30
    （繞佇列保早晨）→ repo watchdog（保當天）→ session 人工（最後手段，
    日常不再需要）。cron 19:18 維持觀察 3-5 天（提早會撞 16-18 UTC
    文檔最壞時段；安靜時段＝晚報語意變更屬產品決策）。**race 修復**：
    main push 撞上排程 run 最後一步的語料推送＝染紅整個 run（12-02
    實例）→ accumulate 改 `git pull --rebase`＋失敗降級 `::warning::`
    （報告已在 artifact、語料下輪重累積；新生產路徑已驗證 f5bcf65）。

- 2026-11-29（**第六份報告：全球生態脈動與轉折報告 `innovation`**）：規格＝
  `Innovation_Intelligence/Innovation_Intelligence_Daily_Spec.md`（含決策紀錄、20 來源實測表）。
  * **共用圖表模組 `core/charts.py`**（時間序列／sparkline／長條／暖化條紋／Equal Earth 世界地圖／熱力圖／台灣地圖），
    類別色 `CAT` 經 dataviz 驗證器驗證；品牌色當類別色會 FAIL。twstock 自帶舊版繪圖函式，之後可遷移。
  * 轉折：斷點需先去趨勢且 σ² 用整體變異（白噪音估計在 ENSO 自相關下找出 12 個假斷點）；Gymnasium
    `TurningPointEnv` 回測規則偵測器（每日不訓練）。熱力圖靠 NOAA ERDDAP 伺服器端降採樣成 CSV——0 新套件。
  * **地雷**：大檔下載中斷 `IncompleteRead` 不是 OSError → 曾拖垮全部來源並寫入空快照；現每來源獨立、
    `_get` 攔所有例外＋重試、零來源成功不寫快照。`data/global_innovation/state.json` 驅動「比昨天多了什麼」。
- 2026-11-29（**第五份報告：靈魂回溯與生成計劃 `incarnation`，私人**）：規格＝
  `Incarnation_Intelligence/Incarnation_Intelligence_Daily_Spec.md`（含 Galen 決策紀錄）。
  * 完整人類圖引擎 `core/data/human_design.py`（26 啟動點、36 通道、類型/權威/定義/交叉、
    流日 overlay）。Galen＝Generator／Sacral／5/1／Triple Split／Left Angle 42/32|60/56
    （**已對照官方圖 26/26 一致**，交點必用真交點；平均交點錯兩爻）。
  * 文字＝規則＋`content.py` 自寫庫（英文原名＋中文括號；只引短名稱，釋義全自寫——版權）。
    語氣鐵則：邀請不指令、不做負面預測、每頁把決定交還內在權威（報告不能變新的外界權威）。
  * **隱私地雷（public repo；2026-12-11 起部分放行，見當日條目）**：PDF 輸出進
    `output/private/`（artifact glob 不收）、只上 Drive
    `spiritual_incarnation`；MD/JSON 為「私人但可公開」，走公開 obsidian_vault 入
    Obsidian_Library（兩檔皆無日記文字）。日記只讀 life/dreams（work 含公司機密），CI sparse checkout＋
    唯讀 deploy key（secret `JOURNAL_DEPLOY_KEY`）；日記文字不進日誌、data/、JSON/MD。
    新增任何輸出前先確認不會落到公開 artifact／commit。
  * 版面：兩年掃描最壞＝單日 8 條暫時接通（2026-12-21）→ P3 卡片上限 4；行星符號缺字改中文名。
- 2026-11-29（**第四份報告：台股技術趨勢日報 `twstock`**，Galen 立項）：
  * 需求：用成交量／均線／KD／MACD 判定台股多空並評估買進；32 類股依產業整理；
    類股 KD 用市值龍頭股代算；7 頁；Drive `ScheduleReport/financial_investigation`；
    **暫不回饋 Financial**（穩定後再評估）。規格＝`Investigation_Intelligence/Investigation_Intelligence_Daily_Spec.md`。
  * 模型（`Investigation_Intelligence/indicators.py` 單一門檻來源）：六項 ±1 投票
    （收盤/MA20、MA20/MA60、MA60 斜率、DIF 零軸、OSC、量價）≥+3 多頭／≤−3 空頭；
    買進＝趨勢 × KD 時機 3×3 矩陣（KD 只管時機）。純規則、無 LLM。
  * 資料：`core/data/twse_history.py` 增量累積 `data/twstock/`（CI 的 `git add data/`
    commit 回 repo）。本機已回補：大盤 2015-01～（2,900 日）、類股 2025-10～（280 日）。
    龍頭股每 30 日以 OpenAPI 市值重算（塑膠龍頭是南亞、電子通路是文曄，非直覺）。
  * **地雷：TWSE 限流回 HTTP 307**——兩個回補並行（~1 次/秒）即觸發；初版把抓取失敗
    誤記為休市日（`no_trade`），12 月 7 個交易日被永久跳過。已修：失敗退避重試→停止，
    只有 TWSE 明確「沒有符合條件的資料」才記休市（有回歸測試）。回補務必單程序、間隔 ≥2 秒。
  * **回測結論（誠實揭露，寫在 Spec §5 與 P7）**：大盤 10 年，判定空頭時 20 日內跌逾
    10% 機率 13.1% vs 多頭 3.1%（下檔風險區分力明確），但平均報酬無預測力；類股一年
    資料中多頭類股下檔反而更大。定位＝風險過濾器，不調參避免過擬合。
  * 版面防線：P5 14 列，任何格多一行即溢頁——龍頭欄固定兩行，
    `test_worst_case_layout_stays_seven_pages` 釘住最壞情況。
  * 首日實績（本機 2026-11-29，資料截至 11-27）：加權 39,308、20 日 −13%、投票 −5 空頭、
    32 類中 28 類空頭 → 「不宜買進・空頭趨勢」。CI 首跑 7/7/7/7 綠燈。
  * **Drive 地雷**：`DRIVE_FOLDER_ID` 本身就是 ScheduleReport；`drive.file` 授權對使用者
    手建資料夾 files.get 回 404，「根目錄同名就跳層」的判斷無效 → 首跑多建一層
    `ScheduleReport/ScheduleReport/financial_investigation`。已改：`DRIVE_PATH` 寫相對路徑
    `financial_investigation`，移除名稱比對。
- 2026-11-10（月刊回饋兩項：訊號分數鑑別度＋Global 規則版摘要）：
  * **訊號分數改分級制**（月刊：32 天恆 50 全🟡）。根因＝舊模型單段二元：
    融資 9.0~9.6M 整月不觸發 +15、VIX<25 不觸發 +10、**利差>0 的 +10 與
    外資 OI<-3萬的 -10 天天互相抵銷**；F&G/DXY/P&C/廣度根本不是輸入。
    11-06 VIX 破 25 才跳 60（不是完全死的，是無鑑別度）。新版
    `calculate_signal_score`：八因子分級（VIX/恐貪/利差/融資/OI/DXY/P/C/
    廣度），門檻與 `_market_verdicts` 表列完全同檻（橫幅不矛盾不變式），
    缺值不給分。回測 41 天：舊 2 種分數 → 新 12 種（43-61）。**Spec
    第 2 節同步重寫**（舊文件描述的還是從未上線過的維持率模型）。
  * **Global 規則版 G/W/T 摘要**（月刊：llm_digest 0/32——根因仍是
    Gemini 額度未儲值，11-09 run 仍 402×2＋短路生效）。`build_rules_digest`
    只用管線既有事實組三段（GIVEN=域聲量週比、WHEN=當日頭條、THEN=熱詞），
    P1 卡在 LLM 缺席時渲染「規則版」表格而非空白；**JSON 契約不變**：
    `llm_digest` 維持 null 當機器訊號、規則版放新增的 `digest_fallback`
    鍵（additive、不 bump schema）。額度恢復後自動回到 AI 版。
  * **首日實績**（run 42742494006）：Financial **score 66 🟢**——歸檔
    41 天首次非 🟡（VIX 恐慌＋極度恐貪的逆向買訊組合）；規則版摘要
    三段齊全。驗收過程修兩個瑕疵：熱詞 dict 形狀（CI 紅燈一次，
    fixture 假形狀掩蓋真實 producer）、「(未分類)」偽域漏進 GIVEN 行
    （`domain_trends` 未分類桶）。流程教訓：scheduler 路徑的新程式碼，
    快速防線要加跑對應報告單一 smoke test（fixture 盲區互補）。
- 2026-10-08（排查修復四件：死 feed／語料降噪／402 短路／Spiritual MD 對齊）：
  * **finance.yahoo.com/news/rss.xml 已 404**（靜默斷流 13 天才被 --stats
    抓到）→ 換 **NYT Business**（keyless、當日新鮮）；舊源 108 筆以
    `purge_source` 立即清除（同 Global 的 reddit purge 模式）。教訓：feed
    死亡是靜默的，--stats 的「last N days ago」欄位要定期看。
  * **股利公告降噪**：seekingalpha 的 "declares $0.44 dividend" 樣板文
    （未分類大宗、稀釋 market_intel 選卡）→ `ingest.is_noise()` 於入庫前
    drop＋`store.prune_noise()` 清舊庫存（--reclassify 會先跑 prune）。
    模式刻意收緊：只匹配「declares $N＋dividend/distribution」措辭，
    真正的股利政策新聞不誤殺。
  * **Gemini 402 帳務短路**：402＝帳務問題，重試/換模型無解 →
    `_mark_payment_down()` 於 usage 檔記 `payment_down`，當日其餘呼叫直接
    skip（原本每天燒 47 次無效呼叫＋22 行 WARNING）。跨日自動清除＝儲值
    後隔日自動恢復，零改動。503/429 等不觸發。
  * **Spiritual MD 詳註對齊**：`_detail_content` 改吃
    `_systems_rendered`（與 JSON digest 同源、與 PDF 同版），每系統加
    「論述來源：AI（流日×本命）／編輯樣板」行；不再讀靜態樣板。
  * 驗證：155 tests＋main.py all 7/7/7＋yahoo 殘留 0＋NYT 進站＋MD 帶當日
    流日閘門。search.cnbc.com（Global macro feed）查證為活著（低頻非死亡），
    未動。
- 2026-09-30（Obsidian writer 補完：MD＋JSON 雙產出，社群管線地基）：
  * **三報告各自產出 JSON digest**（與 MD 同基底名，`output/obsidian_vault/`
    下）：`core.obsidian_writer` 新增 `write_json_note`＋`digest_meta` 共用
    信封——`meta{schema_version, report_id, date, generated_at, producer,
    source_chain}`＋各報告策展區塊。決策輸入（vix/dxy/spread 等）缺值保持
    `null`（可見失敗教義），`live_keys` 標記哪些展示欄位是活值（PDF 的
    「(樣本)」對應 JSON 端 absence from live_keys）。
  * Spiritual JSON 序列化的是 **PDF 實際渲染的疊加清單**（render_pdf 存
    `data["_systems_rendered"]`/`_render_location`，底線前綴同 `_source`
    慣例），非靜態 SYSTEMS_CONFIG——每系統帶 `content_source`
    (AI/template)。Global 的 `llm_digest: null` 即「LLM 層缺席」的機器
    可讀訊號（下游消費者應對此反應）。
  * CI 新增 **`daily-notes-{run_id}` artifact**（obsidian_vault 全部，
    14 天保留）與 PDF artifact 分離。未來消費端（AI agent／社群發文／
    vault 匯入）讀 JSON，不解析 PDF。
  * 測試：`tests/test_obsidian_digest.py`（builder 契約：null 透傳、
    消毒截斷、meta）＋ smoke test 擴充（每報告斷言 MD+JSON 存在且可解
    析）。147 passed；09-30 本機產出 7/7/7 頁＋三 JSON 驗證。
- 2026-09-10（TAIFEX OpenAPI 復活＋本日經典每系統一則）：
  * **期交所有官方 OpenAPI**：`https://openapi.taifex.com.tw/v1`（Swagger
    於 /swagger.json，135 端點）——09-08「opendata API 不存在」結論錯誤，
    當時只查了官網 JS 表單與 data.gov.tw。教訓：查 keyless 資料源時
    OpenAPI 子網域（openapi.*）要單獨驗證。
  * **外資台指期淨未平倉復活**：`DetailsOfFuturesContractsBytheDate` 取
    `Item=外資及陸資`＋`ContractCode=臺股期貨`（TX，媒體口徑；總表為全
    商品合計會被股票期貨淹沒）。地雷：API 對假日/盤前**靜默回退到最近
    交易日**，日期必須取自 row 的 Date 欄，不可標查詢日；dateStart/
    dateEnd 參數 YYYY/MM/DD、需瀏覽器 UA（Cloudflare）。09-09 外資 TX
    淨額 -81,066 口已驗證。
  * 同源加兩項台股數據（display＋表列判讀，**未動計分模型**——OI 本就
    在模型內只是缺值，P/C 與廣度入分屬後續議題）：台指選 P/C OI 比
    （PutCallRatio，API 忽略日期範圍回多日，取 Date<=報告日最新列；
    判讀帶 <80 偏多 / >120 避險升溫）、上市漲跌家數（TWSE MI_INDEX
    type=ALL 的「漲跌證券數合計」表・股票欄，約 4-5MB；漲跌比 >1.5
    偏多 / <0.67 偏弱）。監控表台股列併入「漲/跌 N/M」。
  * **Spiritual 本日經典每系統一則**：`divination.daily_classic(date,
    system_id)` 以各系統當日符號（motto_keywords 同源）套系統視角樣板
    ——同一個大環境、七種角度；**干支前綴移除**（八字頁干支自然融入
    句中）。LLM `spiritual_daily_classic(system_title, spotlight)` 同步
    每系統一呼叫（每日 +6，總量 ~21 仍在 60 守門內）。PDF `classic`
    參數改 {system_id: text} dict（相容舊單一字串）。
- 2026-09-09（LLM 營運事件＋Global 容量自適應）：
  * **Gemini 預付額度用罄**（run #98 起全部 429 RESOURCE_EXHAUSTED
    「prepayment credits depleted」）→ 三報告 LLM 全退樣板、embedding 退
    BM25，CI 仍綠；待至 AI Studio 儲值/換 key。期間 Global CI 產物即為
    fallback-12 版面，可直接驗收。
  * `_DEFAULT_MODEL` gemini-2.5-flash（已被 Google 404 退役）→
    **gemini-3.6-flash**；探測鏈挑到活模型時不影響，僅最後退路換成活的。
  * **Global 域頁容量自適應**：GWT 論述解析成功→8 張深度卡（不變）；
    LLM 無法產出（無 key/呼叫失敗/未解析）→ **12 張 slim 廣度卡**
    （標題裁 [:55]、摘要 [:120]、內文 7.3pt/8.9 行距、卡距 1.2pt——
    最壞情況 12 卡+註記仍在一頁內；retrieve k=8→12）。回歸測試
    `test_global_fallback_twelve_cards_still_7_pages` 釘住最壞情況。
- 2026-09-08 第四、五波（版面微調＋防線）：
  * 新聞卡日期統一 ISO YYYY-MM-DD（Financial P1／Global 六域，無時間）。
  * Spiritual 基準行「流日基準 日期 12:00 Taiwan・台北」；「意識定錨座右銘」
    →「意識流座右銘」（上色無括號）；motto 卡新增「本日經典」＝當日大環境
    流日白話註腳 ≤100 字（LLM 主 `llm.spiritual_daily_classic`、
    `divination.daily_classic` 確定性 fallback）。
  * 七術座右銘統一為固定金句、版面一律不標出處（來源註記於 systems_data
    docstring；六爻出《易經・賁卦・彖傳》、塔羅為通行格言）。
  * 編碼防線上線（見地雷 10）：CI fail-fast＋pre-commit hook。
- 2026-09-08 第二波（晚）：
  * **紫微本命全盤**——`natal.ziwei_chart()` 十四主星全盤（五行局算術法、
    安紫微訣借數奇退偶進、天府寅申軸鏡像、紫微系逆行/天府系順行；規則
    以 iztro 安星訣＋福山堂例題交叉驗證，Galen 盤=土5局命宮丙戌〔巨門〕、
    紫貪同宮酉/武破同宮巳）。本命對照卡顯示全盤＋流日落宮主星。
  * **五維度論述＋三段式改 LLM 生成**——`llm.spiritual_system_brief()`
    依「流日×本命」逐系統生成（max_tokens=2400；缺欄位→整頁保留樣板，
    標題「AI 依流日×本命生成」vs「編輯樣板」分明）；7 呼叫/日仍在額度內。
  * **TAIFEX 期貨 OI 結論**——官方頁 futContractsDate 表單由 JS 動態構建
    （僅 pstring token），opendata API 不存在、data.gov.tw 無直接 CSV：
    keyless 抓取不可行，futures_net_oi 維持 None/待補（誠實呈現）；要補
    需瀏覽器級抓取，屬後續評估。〔09-10 已推翻：OpenAPI 存在，見頂部
    09-10 條目——當時漏查 openapi.taifex.com.tw 子網域〕
  * **feed 替換**——IEEE Spectrum 半導體 feed（7-12 天一篇）→
    EE Times（每日、純半導體）＋ Semiconductor Engineering（產業深度）；
    權重 1.2。TrendForce/鉅亨 RSS 不可達。
  * CI「產生兩次」虛驚：dispatch 補跑（#91）被 4 分鐘後的 push（#92）
    cancel-in-progress 取消，殘留 249KB 半成品 artifact（14 天自動過期）。
- 原路線圖 A~H+E 全數完成（檢索層 Phase 1-3、NFP、跨域摘要 G、方案 C 分頁、
  P1 新聞多樣化、P5 六商品+走勢圖、七術向量圖示、交易判斷橫幅）。
- 2026-09-08 內容誠實化五件套：
  ① **Global published 一條龍**——`fetch_rss_items` 現在帶回 `published/
  updated`（此前語料 1483 筆全空、時效全靠 fetched_at），`retrieve` 的
  年齡過濾與 recency 以 published 優先（見地雷 9）。舊語料無 published
  者依 fetched_at 計齡、7 天窗口自然代謝。
  ② **Financial B案**——「當前數據」欄全部接真源（^GSPC/^IXIC/^SOX/JPY=X/
  TWD=X/^TWII、TWSE T86 三大法人、FRED 高收益 OAS、Treasury 上月回溯列）；
  signal_score 永遠重算（樣本 72 曾與實算 60 同報告矛盾）；KPI 標籤隨值
  變動；監控表燈號接 `_market_verdicts`；Yahoo 斷線值標「（樣本）」；
  futures_net_oi 無源→None 不計分；F&G 正名加密市場版；`&amp;` 雙重
  轉義一併修（顯示層字串一律寫裸 `&`，href 屬性內才手動轉義）。
  ③ **Spiritual 基準與座右銘**——頁首標流日基準（報告日 12:00 台北）；
  motto＝固定核心金句＋「今日錨點」關鍵詞（與 spotlight 同源，見
  `divination.motto_keywords` docstring 的資料流說明）。
  ④ **轉換點偵測**——`divination.transitions()` 比較 date±1：行星換座／
  HD 換閘／節氣換月柱，頁面以 ◆ 徽章呈現（紫微四化逐日輪替、梅花六爻
  塔羅逐日起卦，無跨日連續性，不在偵測列）。
  ⑤ **本命分區**——每系統頁新增【個人本命對應】卡（示範本命 Galen
  1995-04-15 12:52 澎湖，`core/data/natal.py`）；七術引擎全面正統化：
  HD 真實曼陀羅（閘41=寶瓶2°、閘N=易經N卦；Galen 回推 5/1 交叉驗證）、
  紫微正統十天干四化表、梅花年月日時起卦、六爻通用爻位釋義、卦名改
  (上卦,下卦) 顯式表。
- 2026-09-07：修復 Electrek 等 WordPress 全文 RSS 的「截斷 HTML 殘骸」炸掉
  ReportLab（週末潛伏、週一語料排名洗牌才選中引爆；見地雷 8）——文字一律
  先過 `core.text_clean.strip_html()` 再截斷，語料已全量清理並每日自癒。
- 2026-09-04：修復 Yahoo `^VIX` 限流導致排程失敗——抓取加 query1→query2
  鏡像備援、決策欄位（vix/dxy/spread/融資/恐貪）缺值改 None→「數據待補」
  而非靜默沿用樣本（見地雷 7）、快照測試改 ≥9/14 軟門檻。
- 未來候選項盤點在 **README.md「未來評估開發項目」**（A 設定即用／B 中期／
  C 長期／D 維運觀察）——接續開發先讀那一節。下一步最自然：五維度論述
  與三段式導引改由 LLM 依「流日×本命」生成（現為通用編輯樣板）。

## 常用指令

```bash
python main.py all            # 產四份每日報告到 output/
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
