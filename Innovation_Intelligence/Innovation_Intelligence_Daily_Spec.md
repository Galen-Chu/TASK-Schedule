# Innovation Intelligence — 全球生態脈動與轉折報告 規格

> 第六份每日報告（2026-11-29 立項）。理解全球地理生態環境的趨勢脈動與特殊事件，
> 作為「斷點、折返點、轉捩點」的對照分析；並對照「地球的變化」與「人類的回應」，加上台灣在地層。
> 呈現以地圖與圖表為主、避免全文字。公開報告（不含私人資料）。

## 1. 決策紀錄（Galen，2026-11-29）

| 議題 | 決定 |
|---|---|
| 範圍 | 地球系統＋人類的回應（能源轉型、排放）＋台灣在地（天氣、空品、洪水） |
| 頻率 | 每日；P1 強調「比昨天多了什麼」，慢變指標沿用 |
| P2 標題 | 「自然生態事件」，不標註來源更新快慢 |
| 呈現 | 圖表／地圖優先。方案 A（ReportLab 向量自繪，0 新套件）開發；上線前評估 C（熱力圖）→ **只加海溫日距平熱力圖** |
| Gymnasium | 要做：轉折偵測器的歷史回測沙盒 |
| 免費金鑰 | 先不註冊（NASA FIRMS／OpenAQ 等不用） |
| Drive | `ScheduleReport/global_innovation`（程式內相對路徑 `global_innovation`） |

## 2. 資料源（20 個，全部免金鑰，2026-11-29 實測）

| 面向 | 來源 | 頻率／歷史 |
|---|---|---|
| 大氣 | Copernicus ERA5 全球地表氣溫（Climate Pulse CSV） | 每日・1940 起（距平 +0.88 換算為相對 1850–1900） |
| 溫室氣體 | NOAA GML Mauna Loa CO2 日值、全球 CH4 月均 | 每日／每月 |
| 海洋 | **NOAA OISST NRT 海溫距平網格（ERDDAP 伺服器端取 2.5°，CSV ~470 KB）**；NOAA CPC ONI、Niño 3.4（sstoi）；Coral Reef Watch 觀測站 | 每日（延遲約 2 日）／每月 |
| 冰凍圈 | NSIDC Sea Ice Index v4 南北極 | 每日・1978 起 |
| 大氣環流／太空 | NOAA CPC 北極振盪 AO；NOAA SWPC Kp | 每月／3 小時 |
| 地圈與災害 | USGS 地震（M4.5+ 7 日）、GDACS 災害警報 API、NASA EONET、Smithsonian 火山週報 RSS | 即時～每週 |
| 人類的回應 | Our World in Data：再生能源發電占比、CO2 排放（30 日 TTL 快取於 `data/macro_cache.json`） | 每年 |
| 台灣在地 | Open-Meteo：4 城天氣、PM2.5；GloFAS 河川流量（4 河主河道格點，近 3 年＋7 日預報） | 每小時～每日 |

不可用（實測）：OpenAQ v3（401 需 key）、NASA FIRMS（需 MAP_KEY）、Global Forest Watch（需 key）、
ReliefWeb（403）、FAO 糧價 CSV（連結失效）、GDACS RSS（被擋；改用 API）。

### 地雷（實測）

1. **單一來源失敗不可拖垮全部**：Coral Reef Watch 5.8 MB 下載中斷丟出 `http.client.IncompleteRead`
   （HTTPException，不是 OSError），舊 except 清單沒接住 → 整份退成空白樣本，還把空快照存成「今天」。
   修法：`earth._get` 攔所有例外＋重試一次；`analysis.collect` 每個來源各自 try；零來源成功時不寫快照。
   回歸測試 `test_one_failing_source_never_sinks_the_others`。
2. **GDACS 清單含長期事件**（2022 年起的乾旱仍列在內）：只保留 `iscurrent` 或 `todate` 在 7 日內的橙／紅色警報。
3. **GeoJSON 幾何深度不一**（GDACS／EONET 混 Point 與 Polygon）：一律經 `earth._lonlat()`。
4. **GloFAS 格點要落在主河道**：高屏溪河口座標格點流量僅 ~20 m³/s，網格搜尋後改用 22.525N/120.375E（洪峰 >8,000）。
5. **CoastWatch ERDDAP 對 GitHub runner IP 回 403**（本機正常；2026-11-30 首次 CI 只有 19/20）：海溫網格改為三鏡像
   NCEI 本家（經度 0–360，由 parser 換算）→ upwell → CoastWatch，`test_sst_grid_falls_through_mirrors` 釘住順序。
6. 字型缺字：`CO₂` 的下標 ₂ 缺 → 一律寫 CO2；`³`、`²` 有字。

## 3. 轉折的定義與方法（`detect.py`）

| 轉折 | 意義 | 方法 |
|---|---|---|
| **斷點** | 突然跳階 | 先去除線性趨勢（暖化本身不算斷點），二元分割找平均值跳階；最小區段 24 月；懲罰 3·σ²·ln n，**σ² 用整體變異**（用差分估白噪音時，ENSO 的自相關讓 30 年找出 12 個假斷點）。近 30 年 ERA5 → 2007-06、**2023-07（+0.22°C）** |
| **折返點** | 方向反轉 | 平滑序列最近一次「離開極值 ≥ 門檻」確認的峰／谷 |
| **轉捩點** | 逼近臨界 | 門檻穿越（1.5°C 365 日均、ENSO ±0.5、CO2 整十 ppm）＋早期警訊：滾動變異與 lag-1 自相關的 Kendall τ（研究級，只當「值得觀察」） |
| 異常 | 偏離常態 | 對 1991–2020 同日（同月）平均的 z；\|z\|≥1 偏離、≥2 極端；燈號一律圖示＋文字 |

## 4. Gymnasium 回測沙盒（`sandbox.py`）

- `TurningPointEnv(gymnasium.Env)`：歷史逐月重播，observation＝最近 24 個月標準化值（裁 ±10σ，Box 有界），
  action＝{0 不宣告, 1 宣告轉折}；在真正轉折後 horizon 內宣告 +1＋提早加分，誤報 −0.5。通過 `check_env`（warnings as errors）。
- 偵測器（固定規則，不在每日排程訓練）：Z 分數門檻、CUSUM、EWMA、隨機基準。
- 任務：聖嬰／反聖嬰發生（Niño 3.4 月距平；正解＝NOAA ONI 連續 5 季規則）、全球氣溫跳階（正解＝全歷史事後斷點，對平均跳階型偵測器有利——頁面註明）。
- 2026-11-29 實績：ENSO 任務 EWMA 20.3／CUSUM 18.5（命中 77%）vs 隨機 −1.7；氣溫任務全部偵測器命中 6/6 但誤報多、得分為負 → 單月氣溫訊號需等待確認。

## 5. 版面（7 頁）與圖表

| 頁 | 主要圖像 |
|---|---|
| P1 今日地球脈動 | 比昨天多了什麼（最多 7 條）、12 格儀表板（現值・變化・偏離・sparkline）、轉折訊號表 |
| P2 自然生態事件 | Equal Earth 世界事件地圖（類別色＋地震環＋編號警報，重疊自動錯開）、警報表、地震規模×時間、火山週報 |
| P3 大氣與溫室氣體 | 逐年全球氣溫 vs 1.5°C、CO2 年增率長條、CH4、1940 起暖化條紋 |
| P4 海洋與冰 | **海表溫度距平熱力圖**、ONI 長條（紅藍正負）、南北極海冰 vs 1991–2020 範圍 vs 紀錄年 |
| P5 轉折偵測 | 去趨勢月距平＋斷點標記、lag-1 自相關、訊號表、Gymnasium 回測表＋得分長條 |
| P6 人類的回應 × 台灣 | 再生能源占比（5 經濟體）、全球排放、台灣地圖（PM2.5 等級＋河川）、空品天氣表、河川流量小圖組（P90 線） |
| P7 方法論 | 觀測→偵測→回測→報告流程圖、資料來源、方法 |

- 共用圖表模組 `core/charts.py`（ReportLab 向量；0 新套件；每頁 <1 秒）。底圖：Natural Earth 1:110m 陸地＋1:50m 台灣（公有領域，
  精簡後入庫 `core/data/geo/`，76 KB）。
- 配色：資料標記用 `charts.CAT`（dataviz 驗證器 light 模式全過；aqua/yellow/magenta 對比偏低 → 一律附圖例或表格）；
  品牌色（teal/amber/coral/sage/plum）作類別色會 FAIL，只留給頁框。發散色＝紅藍兩極＋灰色中點。單一 Y 軸，不做雙軸。
- 版面防線：`test_layout_seven_pages_with_no_data_and_with_worst_case`（全部來源失敗、20 件紅色警報、40 次 M6+、超長地名）。

## 6. 比昨天多了什麼

`data/global_innovation/state.json`（CI commit 回 repo，保留 14 日）：每日快照＝GDACS 警報 id／等級、M6+ 地震、火山週報標題、
ENSO 狀態、1.5°C 狀態、氣溫斷點、河川狀態、沙盒近期訊號。只在「報告日＝今天」且至少一個來源成功時寫入。
比對項目：新增／升級的警報、新 M6+ 地震、火山新報告、ENSO 轉相、1.5°C 穿越、新斷點、河川轉偏高／警戒、偵測器新訊號、氣溫創同日紀錄。

## 7. 後續候選

- 陸地＋海洋氣溫月距平熱力圖（GISTEMP 4°，ERDDAP `noaa_psl_6e43_2ea8_f6e0`，170 KB，已原型驗證）。
- 註冊 NASA FIRMS 後以火點座標取代 EONET 野火事件。
- RL 策略（如 PPO）放進同一個 `TurningPointEnv` 與規則偵測器比較——離線進行，不進每日排程。

## 8. 2026-12-17 實質強化＋修復（Galen 核准）

- **修復：海溫網格 ERDDAP 重載窗口**——12-16 三個鏡像同時 404「Currently unknown datasetID」（NCEI 已連續一週早上如此），
  數小時後同一代號又可用 ＝ ERDDAP 重載資料集時會暫時卸載。改為：第一輪全失敗 → 等 45 秒第二輪；
  並加 NCEI **正式版**（非初值，延遲約兩週）為最後備援，地圖標題印資料日期。
- **台灣長期氣候（P6 底部）**：Open-Meteo ERA5 歷史（台北 1940 起，單次約 600 KB／13 秒，archive 延遲約 5 日）→
  台灣暖化條紋（完整年）、近 30／90 日雨量占常年（1991–2020 同窗口）比例與乾濕判讀、近 30 日溫度距平、最暖三年。
  首跑 12-11：近 30 日雨量常年 42%（明顯偏乾）、90 日 55%、氣溫 +1.6°C。來源數 20 → **21**。
- **近兩週訊號軌跡（P7 頂部，P7 改名「訊號軌跡・方法論・資料來源」）**：`state.json` 每日快照逐日對照
  （全球氣溫、ONI、南北極海冰、紅／橙警報、M6+、河川偏高、偵測器訊號）。
- 實測不可行（2026-12-16）：台電即時發電／備轉容量 JSON（403）、水利署水庫蓄水（無穩定免金鑰端點）。
