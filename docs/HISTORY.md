# 開發時間軸歸檔(HISTORY)

> 自根目錄 `CLAUDE.md`「當前狀態」移出的時間軸(2026-09-04 ~ 2026-12-11;2026-12-12 蒸餾)。內容原封搬移、不刪不改;之後新條目直接 append 到本檔(新的在下),`CLAUDE.md` 只留現況、地雷與下一步。原文為新→舊排列。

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

---

## 2026-12-12 起新條目（新的在下）

- 2026-12-12（**本機 watchdog 重註冊於現行開發主機**）：
  * 查證：現行主機 `schtasks` 查無 `TASK-Schedule Watchdog`（Galen：先前在另一台主機開發，
    任務留在舊主機）；Actions 最後一次 workflow_dispatch 為 12-03。12-04～12-11 每日仍由 cron
    產出成功，但落地 08:57～17:44 台北；repo watchdog 本身也延到傍晚才落地，只保當天。
  * 修復：本機重註冊，時間採 12-03 已決議但未執行的 **07:00 台北**（主產出器）——
    `pythonw.exe scripts\watchdog_dispatch.py`、Daily 07:00、StartWhenAvailable、
    AllowStartIfOnBatteries＋DontStopIfGoingOnBatteries、Interactive 身分（token 取自
    `git credential fill`）。dry-run 與排程器實跑皆 exit 0（當日已由 schedule run 覆蓋 → no action）。
  * 教訓：**本機排程任務綁主機，換主機開發要重註冊**——已寫進 CLAUDE.md 當前狀態。
  * 同批：CLAUDE.md 時間軸移入本檔（蒸餾）、`main.py all` 註解更正為六份。
- 2026-12-17（**3I 實質強化＋海溫修復**，Galen 核准全部建議、維持 7 頁）：
  * 評估依據（12-16 實際產出）：三份皆穩定 7 頁，偏空頁 Investigation P3/P4 62%、Innovation P2/P7、
    Incarnation P5/P7；Innovation 海溫 12-16 三鏡像同時 404（ERDDAP 重載卸載資料集）→ 第二輪＋NCEI 正式版備援。
  * Investigation：P1 判定軌跡＋類股廣度、P2 關鍵價位、P3–P5 輪動熱力格、P3/P4 趨勢色帶、P6 改「籌碼與資金輪動」
    （新 `data/twstock/chips.json`：BFI82U＋MI_MARGN；本機已回補 293 交易日 0 失敗）。
  * Innovation：P6 台灣長期氣候（ERDDAP 外第 21 源：Open-Meteo ERA5 台北 1940 起；首跑近 30 日雨量常年 42%）、
    P7 近兩週訊號軌跡（state.json 快照）。
  * Incarnation：P6 今日月亮時間軸（放 P3 時最壞情況溢第 8 頁 → 移 P6）、P5 回溯改「通道變化」、
    P7 本季長期主題（天王星 2026-04～2027-05 停 20 號閘門＝回溯表每天重複 20-34/20-57 的根因）。
  * 各 Spec 新增 12-17 章節；JSON digest 只增欄位（schema 不變；Incarnation 仍無日記文字）。
- 2026-12-19（**排程紅燈：Incarnation 8 頁＋watchdog 誤判，未補跑**）：
  * 主因：12-17 改版後 P6（生成計劃）在 12-19 溢出——當天月亮 4 段＋7 日內兩次太陽換閘＋計畫表「暫時接通」
    每列列滿 7 條通道換三行。12-17 只挑幾個手選極端日壓測，**沒有全期間掃描**＝驗證缺口。
    修：計畫表改「通道變化（較前日）」、月亮表中心只列中文、換閘合併一框、欄寬重配 → **730 天全掃 0 溢頁、P6 最高 92%**；
    `test_known_tight_days_stay_seven_pages` 釘住 12-19／12-30。
  * 連帶：「Show generated files」失敗讓 Accumulate 被跳過（當日 corpus/twstock/chips/state 未 commit；資料庫可自癒）→
    Accumulate 改 `!cancelled()`。
  * watchdog 兩個 bug（12-17 起每天誤判「已覆蓋」）：查 `actions/runs`（全 repo，把 Report Watchdog 自己的綠燈算進去）
    →改 `workflows/daily_reports.yml/runs`；`taipei_midnight - 8h` 對已帶 +08:00 的時間重複換算（截止點提早到前日 16:00）
    →改 `astimezone(utc)`。dry-run 驗證：12-19 判定 NOT covered。
  * 教訓：**可變內容的版面要全期間掃描**（`/tmp` 掃描腳本：逐日 build+render，報溢頁與最大填滿率）。

