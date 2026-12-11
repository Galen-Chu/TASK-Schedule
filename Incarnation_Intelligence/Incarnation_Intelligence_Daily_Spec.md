# Incarnation Intelligence — 靈魂回溯與生成計劃 規格

> 第五份每日報告（2026-11-29 立項）。把人類圖（Human Design）流日變化做「具身」（放回身體）與
> 「具象」（意象與生活場景）的解析，目的是讓 Galen 讀完後產生樂觀、正向的作用，並更依自我意志
> 生活、不受外界影響。**私人報告**：只上傳 Drive，不進公開 CI 產物。

## 1. 決策紀錄（Galen，2026-11-29）

| 議題 | 決定 |
|---|---|
| 文字 | **A：規則＋自寫內容庫**（`content.py`）；Gemini 儲值後再加 AI 敘事 |
| 科學性 | 接受「非科學實證、作為結構化自我覺察工具」的定位，P7 明載 |
| 用語 | 人類圖名詞用英文原文＋（中文），例 `Sacral（薦骨）`。只引用**短名稱/keynote**（名稱不受著作權保護）；整段釋義（Rave I'Ching 爻辭等）受保護 → 解讀文字全部自寫 |
| 回溯 | 讀 Obsidian_Journal 日記（僅 life/dreams，見 §4） |
| 出生資料 | 1995-04-15 **12:52 PM** 台北時間（= 04:52 UT），澎湖；`core/data/natal.py` |
| 版面 | 7 頁、每日、與其他報告同一 CI job |
| Drive | `ScheduleReport/spiritual_incarnation`（程式內為相對路徑 `spiritual_incarnation`） |

## 2. 計算（`core/data/human_design.py`）

- 13 星體（太陽、地球、真北交點、南交點、月亮、水金火木土天海冥）× Personality（出生）＋ Design
  （太陽回退 88° 黃經，二分法求解）= 26 個啟動點；曼陀羅沿用 `divination.hd_gate_line`
  （閘 41 起於黃經 302°）。
- 36 通道 → 9 中心 → 類型（薦骨定義＝Generator，再看動力中心是否連到喉嚨 → MG；否則動力連喉嚨＝
  Manifestor，其餘 Projector；無定義＝Reflector）、權威（情緒 → 薦骨 → 直覺 → 意志力 → G → 環境）、
  定義（連通分量數）、人生角色、輪迴交叉角度與四閘。**輪迴交叉名稱不建表**（192 個名稱，記憶錯誤風險高），以官方圖為準。
- 流日疊加 `overlay()`：每日 12:00 台北的 13 星體 ∪ 本命 →
  「暫時接通」（流日補上本命單邊閘門的通道）、「集體通道」（兩端皆流日）、
  「被放大的空白中心」（本命空白、今日被定義＝制約）。
- Galen 本命（已用測試釘住）：**Generator／Sacral 權威／5/1／Triple Split／Left Angle 42/32 | 60/56**；
  有定義中心＝頭腦、Ajna、喉嚨、G、薦骨、脾；通道 7-31、24-61、34-57。
  **2026-11-29 已與 Galen 提供的官方人類圖對照：26/26 啟動點（閘門.爻）全部一致**；
  交點必須用真交點（平均交點會得 28.5/44.4，官方為 28.4/44.5）。`test_matches_official_chart_all_26_activations` 釘住。
- 官方圖上另有的兩層尚未納入：四箭頭（Variables）與行星旁的 ▲▼（擢升／落陷）——列為後續候選。

## 3. 版面（7 頁）與文字原則

| 頁 | 內容 |
|---|---|
| P1 今日總覽 | 流日主題（太陽×地球閘門＋意象）、自繪人體圖（本命／今日接通／被放大）、今日三件事、主題落在身體哪裡 |
| P2 我的設計 | 類型/策略/標記/非自己、權威怎麼用、定義、人生角色、輪迴交叉、本命通道、26 啟動點 |
| P3 流日 × 本命 | 13 流日星體與你的關係、暫時接通的通道具象卡（最多 4 張）、太陽閘門週期 |
| P4 具身練習 | 今日身體焦點、權威練習、空白中心的智慧、一日身體節奏（早/午/晚）、覺察提問 |
| P5 回溯 | 近 7 日流日表＋日記心情/夢境、回溯小結（最常被放大的中心）、主題軌跡、日記摘錄 |
| P6 生成計劃 | 太陽換閘預告、未來 7 日表（每日意象）、即將到來的主題具象卡、本週生成意圖 |
| P7 方法論 | 計算依據、用語與引用原則、隱私、本命驗證清單 |

**文字原則（報告不能變成新的「外界權威」）**：邀請而非指令；提問而非預言；不寫負面預測；
每頁把決定交還給讀者的內在權威（`content.CLOSING`）。

**版面防線**：兩年掃描（2026–2027）最壞情況＝單日 8 條暫時接通（2026-12-21）→ P3 具象卡上限 4 張、
其餘一行列出；`test_worst_case_layout_stays_seven_pages` 以該日＋每天長日記釘住 7 頁。
行星符號（☊☋☽☿♃♄♅♆♇）不在字型子集中 → 一律用中文名。

## 4. 隱私（TASK-Schedule 是 PUBLIC repo）

- 日記 repo（private）的 work 條目含公司機密 → **只讀 `daily/life/YYYY-MM-DD.md` 與
  `daily/dreams/dream_YYYY-MM-DD.md`**。CI 以 sparse checkout 只下載這兩個資料夾，work 檔案不會出現在 runner。
- 存取：Obsidian_Journal 的**唯讀 deploy key**「TASK-Schedule CI (read-only, life/dreams)」，私鑰存為
  TASK-Schedule secret `JOURNAL_DEPLOY_KEY`。撤銷＝刪除該 deploy key。pull_request 事件不 checkout。
- 輸出分流（2026-12-11 Galen 決策「**私人但可公開**」）：7 頁 PDF（含回溯）寫 `output/private/`，
  只上 Drive、artifact 收不到；MD/JSON（星盤事實＋未來 7 日，**無日記文字**）寫公開
  `output/obsidian_vault/`（檔名即 Library 契約），隨 daily-notes artifact 匯入
  Obsidian_Library `raw/reports/{date}/`（第九條串流）。歷史不回填（舊 MD/JSON 隨
  runner 銷毀、Drive 只有 PDF），串流自 2026-12-11 後第一個 run 起累積。CI 頁數檢查只印頁數。
- 日記文字不寫日誌（只記天數）、不寫 `data/`；JSON digest 只含星盤事實與 `journal_days` 計數
  （`test_incarnation.py` 釘住）。

## 5. 後續候選

- Gemini 儲值後：以「流日 × 本命 × 日記」生成每日敘事（目前 P7 已預告）。
- 日記開始累積後，回溯可加「被放大日 vs 心情/能量」對照。
- 長週期（土星回歸、天王星對分等）脈絡頁。
