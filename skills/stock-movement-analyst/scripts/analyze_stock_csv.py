#!/usr/bin/env python3
"""Analyze historical stock price movements and produce deterministic forecasts.

Input CSV must include: date, close
Optional columns: open, high, low, volume
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from statistics import mean
from typing import List, Optional

TRADING_DAYS_PER_YEAR = 252.0


@dataclass
class Row:
    d: date
    close: float


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze stock prices from CSV")
    p.add_argument("--input", required=True, help="Path to CSV file")
    p.add_argument("--start", help="Start date (YYYY-MM-DD)")
    p.add_argument("--end", help="End date (YYYY-MM-DD)")
    p.add_argument("--horizon", type=int, default=5, help="Forecast horizon in trading days")
    p.add_argument(
        "--forecast-method",
        choices=["linear", "moving-average", "hybrid"],
        default="hybrid",
        help="Forecast method",
    )
    p.add_argument(
        "--output-format",
        choices=["json", "pretty"],
        default="json",
        help="Output format",
    )
    return p.parse_args()


def parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def next_trading_day(d: date) -> date:
    n = d + timedelta(days=1)
    while n.weekday() >= 5:
        n += timedelta(days=1)
    return n


def future_trading_dates(last: date, horizon: int) -> List[date]:
    out: List[date] = []
    cur = last
    for _ in range(horizon):
        cur = next_trading_day(cur)
        out.append(cur)
    return out


def load_rows(path: str) -> List[Row]:
    rows_by_date = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"date", "close"}
        header = set(reader.fieldnames or [])
        missing = required - header
        if missing:
            raise ValueError(f"Missing required columns: {sorted(missing)}")

        for raw in reader:
            d = parse_date(raw["date"].strip())
            close = float(raw["close"])
            rows_by_date[d] = Row(d=d, close=close)

    rows = sorted(rows_by_date.values(), key=lambda r: r.d)
    if len(rows) < 10:
        raise ValueError("Need at least 10 rows for robust summary and forecasting")
    return rows


def filter_rows(rows: List[Row], start: Optional[date], end: Optional[date]) -> List[Row]:
    out = []
    for r in rows:
        if start and r.d < start:
            continue
        if end and r.d > end:
            continue
        out.append(r)
    if len(out) < 10:
        raise ValueError("Date filter leaves fewer than 10 rows")
    return out


def daily_returns(rows: List[Row]) -> List[float]:
    returns = []
    for i in range(1, len(rows)):
        prev = rows[i - 1].close
        cur = rows[i].close
        returns.append((cur - prev) / prev)
    return returns


def annualized_volatility(ret: List[float]) -> float:
    if len(ret) < 2:
        return 0.0
    mu = mean(ret)
    var = sum((x - mu) ** 2 for x in ret) / (len(ret) - 1)
    return math.sqrt(var) * math.sqrt(TRADING_DAYS_PER_YEAR)


def annualized_return(total_return: float, n_returns: int) -> float:
    if n_returns <= 0:
        return 0.0
    years = n_returns / TRADING_DAYS_PER_YEAR
    if years <= 0:
        return 0.0
    if 1 + total_return <= 0:
        return -1.0
    return (1 + total_return) ** (1 / years) - 1


def sharpe_ratio(ret: List[float], risk_free_annual: float = 0.0) -> float:
    if len(ret) < 2:
        return 0.0
    rf_daily = (1 + risk_free_annual) ** (1 / TRADING_DAYS_PER_YEAR) - 1
    ex = [r - rf_daily for r in ret]
    mu = mean(ex)
    var = sum((x - mu) ** 2 for x in ex) / (len(ex) - 1)
    sd = math.sqrt(var)
    if sd == 0:
        return 0.0
    return (mu / sd) * math.sqrt(TRADING_DAYS_PER_YEAR)


def max_drawdown(rows: List[Row]) -> float:
    peak = rows[0].close
    worst = 0.0
    for r in rows:
        peak = max(peak, r.close)
        dd = (r.close - peak) / peak
        worst = min(worst, dd)
    return worst


def linear_components(rows: List[Row]) -> tuple[float, float]:
    x = list(range(len(rows)))
    y = [r.close for r in rows]
    x_bar = mean(x)
    y_bar = mean(y)

    denom = sum((xi - x_bar) ** 2 for xi in x)
    slope = 0.0 if denom == 0 else sum((xi - x_bar) * (yi - y_bar) for xi, yi in zip(x, y)) / denom
    intercept = y_bar - slope * x_bar
    return slope, intercept


def moving_average_forecast(rows: List[Row], horizon: int, window: int = 20) -> List[float]:
    history = [r.close for r in rows]
    preds: List[float] = []
    for _ in range(horizon):
        w = history[-min(window, len(history)) :]
        nxt = mean(w)
        preds.append(nxt)
        history.append(nxt)
    return preds


def forecast(rows: List[Row], horizon: int, method: str) -> dict:
    slope, intercept = linear_components(rows)
    last_idx = len(rows) - 1

    linear_preds = [intercept + slope * (last_idx + i) for i in range(1, horizon + 1)]
    ma_preds = moving_average_forecast(rows, horizon)

    if method == "linear":
        chosen = linear_preds
    elif method == "moving-average":
        chosen = ma_preds
    else:  # hybrid
        chosen = [(0.6 * lp) + (0.4 * mp) for lp, mp in zip(linear_preds, ma_preds)]

    f_dates = future_trading_dates(rows[-1].d, horizon)
    projections = [
        {
            "date": d.isoformat(),
            "predicted_close": round(v, 4),
            "linear_component": round(lp, 4),
            "moving_average_component": round(mp, 4),
        }
        for d, v, lp, mp in zip(f_dates, chosen, linear_preds, ma_preds)
    ]

    return {
        "method": method,
        "slope_per_row": round(slope, 8),
        "projections": projections,
    }


def find_extreme_days(rows: List[Row]) -> dict:
    best = None
    worst = None
    for i in range(1, len(rows)):
        prev = rows[i - 1].close
        cur = rows[i].close
        r = (cur - prev) / prev
        point = {"date": rows[i].d.isoformat(), "return": round(r, 6)}
        if best is None or r > best["return"]:
            best = point
        if worst is None or r < worst["return"]:
            worst = point
    return {
        "best_day": best,
        "worst_day": worst,
        "max_drawdown": round(max_drawdown(rows), 6),
    }


def volatility_bucket(ann_vol: float) -> str:
    if ann_vol < 0.20:
        return "low"
    if ann_vol < 0.35:
        return "moderate"
    return "high"


def buffett_bridge_signals(total_return: float, ann_vol: float, mdd: float, slope: float) -> dict:
    return {
        "trend_direction": "up" if slope > 0 else "down_or_flat",
        "volatility_bucket": volatility_bucket(ann_vol),
        "drawdown_severity": "deep" if mdd <= -0.30 else "contained",
        "screening_note": (
            "Use as quantitative context before fundamentals review (moat, management, cash generation, valuation)."
        ),
        "caution": "Statistical forecast only; not intrinsic-value estimation.",
        "total_return_sign": "positive" if total_return >= 0 else "negative",
    }


def format_pretty(output: dict) -> str:
    rs = output["range_summary"]
    ex = output["extremes"]
    fc = output["forecast"]
    bb = output["buffett_bridge"]
    lines = [
        f"Range: {rs['start']} -> {rs['end']} ({rs['rows']} rows)",
        f"Total return: {rs['total_return']:.2%} | CAGR: {rs['cagr']:.2%}",
        f"Avg daily return: {rs['avg_daily_return']:.4%} | Ann. vol: {rs['annualized_volatility']:.2%} | Sharpe: {rs['sharpe_ratio']:.2f}",
        f"Best day: {ex['best_day']['date']} ({ex['best_day']['return']:.2%})",
        f"Worst day: {ex['worst_day']['date']} ({ex['worst_day']['return']:.2%})",
        f"Max drawdown: {ex['max_drawdown']:.2%}",
        f"Forecast method: {fc['method']} | slope per row: {fc['slope_per_row']}",
        "Next projections:",
    ]
    for p in fc["projections"]:
        lines.append(f"  - {p['date']}: {p['predicted_close']}")
    lines.append(
        f"Buffett bridge: trend={bb['trend_direction']}, vol={bb['volatility_bucket']}, drawdown={bb['drawdown_severity']}"
    )
    lines.append("Educational analysis only; not investment advice.")
    return "\n".join(lines)


def main() -> None:
    args = parse_args()
    if args.horizon <= 0:
        raise ValueError("--horizon must be positive")

    start = parse_date(args.start) if args.start else None
    end = parse_date(args.end) if args.end else None

    rows = load_rows(args.input)
    rows = filter_rows(rows, start, end)
    ret = daily_returns(rows)

    total_return = (rows[-1].close - rows[0].close) / rows[0].close
    avg_daily_return = mean(ret)
    ann_vol = annualized_volatility(ret)
    cagr = annualized_return(total_return, len(ret))
    sr = sharpe_ratio(ret)
    short_window_note = len(ret) < 63

    extremes_block = find_extreme_days(rows)
    forecast_block = forecast(rows, args.horizon, args.forecast_method)

    output = {
        "range_summary": {
            "start": rows[0].d.isoformat(),
            "end": rows[-1].d.isoformat(),
            "rows": len(rows),
            "total_return": round(total_return, 6),
            "avg_daily_return": round(avg_daily_return, 6),
            "annualized_volatility": round(ann_vol, 6),
            "cagr": round(cagr, 6),
            "sharpe_ratio": round(sr, 6),
        },
        "extremes": extremes_block,
        "forecast": forecast_block,
        "buffett_bridge": buffett_bridge_signals(
            total_return,
            ann_vol,
            extremes_block["max_drawdown"],
            forecast_block["slope_per_row"],
        ),
        "notes": [
            "Forecast can be switched with --forecast-method linear|moving-average|hybrid.",
            "Hybrid blends linear trend (60%) and moving average (40%).",
            "Annualized metrics may be unstable on short windows (<63 trading days)." if short_window_note else "Annualized metrics are more stable on longer windows.",
            "Educational use only; not investment advice.",
        ],
    }

    if args.output_format == "pretty":
        print(format_pretty(output))
    else:
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
