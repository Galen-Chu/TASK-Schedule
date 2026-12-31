#!/usr/bin/env python3
"""Financial Intelligence — Obsidian markdown writer.

Builds the daily Markdown note (frontmatter + body) from the market ``data``
dict and delegates file I/O to :mod:`core.obsidian_writer` so path handling is
shared with the other reports.
"""
import os
import sys
import datetime

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.obsidian_writer import digest_meta, write_json_note, write_note


def _g(data, key, default):
    return (data or {}).get(key, default)


def _item_json(it):
    """Project one retrieval item to the digest contract (sanitized, trimmed)."""
    from core.text_clean import strip_html
    it = it or {}
    return {
        "title": strip_html(it.get("title") or "")[:200],
        "source": it.get("source") or "",
        "link": it.get("link") or "",
        "published": it.get("published") or it.get("updated") or "",
        "summary": strip_html(it.get("summary") or "")[:300],
    }


def build_digest(data, date_str):
    """Curated machine-readable digest of the daily Financial report.

    Verdict inputs (vix/dxy/spread/…) stay null when their live fetch failed
    — consumers must treat null as 待補, never fall back to a sample value.
    ``live_keys`` lists the display fields that resolved live; display fields
    absent from it carry the offline sample value and are marked 「(樣本)」
    in the PDF.
    """
    d = data or {}

    def take(*keys):
        return {k: d.get(k) for k in keys}

    return {
        "meta": digest_meta("financial", date_str, d.get("_source") or ("sample" if d.get("_sample") else None)),
        "sample": bool(d.get("_sample")),
        "signal": {"score": d.get("signal_score"), "rating": d.get("signal_rating")},
        "live_keys": d.get("_live_keys") or [],
        "indicators": take(
            "vix", "dxy", "spread_10y2y", "fear_and_greed", "hy_oas",
            "treasury_10y", "treasury_2y", "treasury_2y_prev",
            "treasury_10y_prev", "spread_prev",
            "gold", "btc", "wti", "silver", "copper", "natgas",
            "spx", "ndx", "sox", "usdjpy", "usdtwd", "twii",
            "tw_margin_balance", "tw_short_balance"),
        "taiwan": take(
            "tw_foreign_net_shares", "tw_trust_net_shares", "tw_institutional_date",
            "futures_net_oi", "futures_oi_date", "futures_trade_net",
            "pc_ratio_oi", "pc_ratio_volume", "pc_date",
            "tw_advance", "tw_decline", "tw_breadth_date",
            "twii_bias20", "twii_bias60", "twii_hist_last_date"),
        "cross_domain_briefing": d.get("cross_domain_briefing"),
        "market_intel": [_item_json(it) for it in (d.get("market_intel") or [])[:12]],
        "trends": d.get("trends"),
    }


def _briefing_md(data):
    """(G) Cross-domain briefing callout; empty string when unavailable."""
    b = (data or {}).get("cross_domain_briefing")
    if not b:
        return ""
    rows = [("WHAT 市場全貌", b.get("what", "")),
            ("WHY 訊號×趨勢", b.get("why", "")),
            ("SO WHAT 投資啟示", b.get("so_what", ""))]
    body = "\n".join(f"> **{lab}**：{txt}" for lab, txt in rows if txt)
    return f"\n> [!tip] 🧭 今日情報摘要（跨域關聯）\n{body}\n\n"


_LIGHT_ICON = {"buy": "🟢", "hold": "🟡", "sell": "🔴", "neutral": "⚪"}
_LIGHT_RISK = {"buy": "低至中", "hold": "中等", "sell": "偏高", "neutral": "待補"}


def _verdicts(data):
    try:
        from Financial_Intelligence.pdf_generator import _market_verdicts
        return _market_verdicts(data or {})
    except Exception:  # noqa: BLE001
        return {}


def _fmt_row(verdicts, key):
    v = verdicts.get(key)
    if not v:
        return "待補", "⚪ 數據待補", "數據待補"
    _, light, headline, reason = v
    return _LIGHT_RISK.get(light, "中等"), f"{_LIGHT_ICON.get(light, '⚪')} {headline}", reason


def build_note_content(data, date_str):
    data = data or {}
    twm = _g(data, "tw_margin_balance", None)
    vix = _g(data, "vix", None)
    spread = _g(data, "spread_10y2y", None)
    dxy = _g(data, "dxy", None)
    score = _g(data, "signal_score", 50)
    rating = _g(data, "signal_rating", "🟡 中性觀望 / 等待訊號確認")
    live_keys = set(data.get("_live_keys") or [])
    src = str(data.get("_source") or "")
    is_sample = bool(data.get("_sample"))
    has_live = bool(live_keys or src)
    # Verdict inputs arrive as None when their live fetch failed — frontmatter
    # keeps a YAML null and the body shows 待補 instead of the stale sample.
    twm_d = f"{twm/10000:.1f} 萬張" if twm is not None else "待補"
    if twm is None:
        twm_tag = "數據待補"
    elif is_sample or (not src and not live_keys and data.get("tw_margin_balance") == 8970000):
        twm_tag = "離線樣本"
    elif "TWSE" in src or not src:
        twm_tag = "TWSE MI_MARGN 即時加總"
    else:
        twm_tag = "離線樣本"
    vix_d = f"{vix}" if vix is not None else "待補"
    spread_d = (f"{'+' if spread >= 0 else ''}{spread}%" if spread is not None else "待補")
    dxy_d = f"{dxy}" if dxy is not None else "待補"

    def _disp(key, default, fmt):
        val = data.get(key)
        if val is None:
            return "待補"
        s = fmt(val)
        if has_live and key not in live_keys and not (key.startswith("treasury_") and "Treasury" in src):
            return f"{s} (樣本)"
        return s

    t10_d = _disp("treasury_10y", 3.85, lambda x: f"{x}%")
    twd_d = _disp("usdtwd", 32.15, lambda x: f"{x}")
    gold_d = _disp("gold", 2450, lambda x: f"${x:,}")
    btc_d = _disp("btc", 58500, lambda x: f"${x:,}")

    verdicts = _verdicts(data)
    tw_risk, tw_sig, tw_obs = _fmt_row(verdicts, "tw")
    us_risk, us_sig, us_obs = _fmt_row(verdicts, "us")
    bd_risk, bd_sig, bd_obs = _fmt_row(verdicts, "bond")
    fx_risk, fx_sig, fx_obs = _fmt_row(verdicts, "forex")
    cm_risk, cm_sig, cm_obs = _fmt_row(verdicts, "cmdty")

    return f"""---
title: "Financial Intelligence 每日投資趨勢 ({date_str})"
date: {date_str}
type: daily-report
tags:
  - finance
  - market-trends
  - quant-indicators
  - asset-allocation
tw_margin_balance_lots: {twm if twm is not None else 'null'}
vix: {vix if vix is not None else 'null'}
signal_rating: "{rating}"
---

# Financial Intelligence 每日投資趨勢與市場指標 ({date_str})

> [!abstract] 核心決策與資產評級
> **本日綜合評級**：`{rating}` (Signal Score: {score}/100)
>
> 台股全市場融資餘額 **{twm_d}**（{twm_tag}），美股 VIX **{vix_d}**。各項燈號由量化規則依當日實測指標動態推導。
{_briefing_md(data)}
---

---

## 📊 五大市場核心數據監控

| 市場類別 | 當前關鍵指標 | 風險評級 | 進出場訊號 | 短線趨勢與籌碼觀察 |
| :--- | :--- | :--- | :--- | :--- |
| **1. 台股市場** | 融資餘額 {twm_d} | {tw_risk} | {tw_sig} | {tw_obs} |
| **2. 美股市場** | VIX {vix_d} | {us_risk} | {us_sig} | {us_obs} |
| **3. 全球債券** | 10Y {t10_d} (利差 {spread_d}) | {bd_risk} | {bd_sig} | {bd_obs} |
| **4. 外匯與美元** | DXY {dxy_d} / TWD {twd_d} | {fx_risk} | {fx_sig} | {fx_obs} |
| **5. 商品與加密** | 黃金 {gold_d} / BTC {btc_d} | {cm_risk} | {cm_sig} | {cm_obs} |

---

## 🟢 適合進場 / 分批加碼標的清單

1. **台股市場**：市值型 / 半導體 ETF (如 `0050`, `0052`)
2. **美股市場**：標普 500 / 納指 ETF (如 `VOO`, `QQQ`)
3. **全球債券**：20 年期以上美國公債 ETF (如 `TLT`, `00679B`)

## 🔴 需要注意退場 / 減碼避險標的清單

1. **台股市場**：高融資比率之純題材中小型股
2. **美股市場**：高債務與零獲利高估值科技股

---

*Generated automatically by Financial Intelligence System on {date_str}*
"""


def write_obsidian_note(data, output_dir=None):
    """Write the daily Financial markdown note + JSON digest.

    Returns the markdown path (the ``render_obsidian`` contract); the JSON
    digest lands next to it with the same basename.
    """
    data = data or {}
    date_str = data.get("date") or datetime.date.today().strftime("%Y-%m-%d")
    output_dir = output_dir or os.path.join(_REPO_ROOT, "output", "obsidian_vault")
    filename = f"{date_str}_Financial_Intelligence_每日投資趨勢.md"
    content = build_note_content(data, date_str)
    path = write_note(output_dir, filename, content)
    write_json_note(output_dir, f"{date_str}_Financial_Intelligence_每日投資趨勢.json",
                    build_digest(data, date_str))
    return path


if __name__ == "__main__":
    path = write_obsidian_note({"date": "2026-08-11", "vix": 28.4, "tw_margin_balance": 8969841})
    print("Obsidian note created:", path)
