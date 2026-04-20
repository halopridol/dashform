#!/usr/bin/env python3
"""Analyze historical stock price movements and produce a baseline forecast.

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


@dataclass
class Row:
    d: date
    close: float


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze stock prices from CSV")
    p.add_argument("--input", required=True, help="Path to CSV file")
    p.add_argument("--start", help="Start date (YYYY-MM-DD)")
    p.add_argument("--end", help="End date (YYYY-MM-DD)")
    p.add_argument("--horizon", type=int, default=5, help="Forecast horizon in days")
    return p.parse_args()


def parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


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
    if len(rows) < 3:
        raise ValueError("Need at least 3 rows to analyze movements")
    return rows


def filter_rows(rows: List[Row], start: Optional[date], end: Optional[date]) -> List[Row]:
    out = []
    for r in rows:
        if start and r.d < start:
            continue
        if end and r.d > end:
            continue
        out.append(r)
    if len(out) < 3:
        raise ValueError("Date filter leaves fewer than 3 rows")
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
    return math.sqrt(var) * math.sqrt(252.0)


def max_drawdown(rows: List[Row]) -> float:
    peak = rows[0].close
    worst = 0.0
    for r in rows:
        peak = max(peak, r.close)
        dd = (r.close - peak) / peak
        worst = min(worst, dd)
    return worst


def linear_forecast(rows: List[Row], horizon: int) -> dict:
    x = list(range(len(rows)))
    y = [r.close for r in rows]
    x_bar = mean(x)
    y_bar = mean(y)

    denom = sum((xi - x_bar) ** 2 for xi in x)
    if denom == 0:
        slope = 0.0
    else:
        slope = sum((xi - x_bar) * (yi - y_bar) for xi, yi in zip(x, y)) / denom

    intercept = y_bar - slope * x_bar
    last_date = rows[-1].d

    projections = []
    for i in range(1, horizon + 1):
        idx = len(rows) - 1 + i
        proj = intercept + slope * idx
        projections.append(
            {
                "date": (last_date + timedelta(days=i)).isoformat(),
                "predicted_close": round(proj, 4),
            }
        )

    return {
        "method": "linear_trend_baseline",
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


def main() -> None:
    args = parse_args()
    start = parse_date(args.start) if args.start else None
    end = parse_date(args.end) if args.end else None

    rows = load_rows(args.input)
    rows = filter_rows(rows, start, end)
    ret = daily_returns(rows)

    total_return = (rows[-1].close - rows[0].close) / rows[0].close
    avg_daily_return = mean(ret)

    output = {
        "range_summary": {
            "start": rows[0].d.isoformat(),
            "end": rows[-1].d.isoformat(),
            "rows": len(rows),
            "total_return": round(total_return, 6),
            "avg_daily_return": round(avg_daily_return, 6),
            "annualized_volatility": round(annualized_volatility(ret), 6),
        },
        "extremes": find_extreme_days(rows),
        "forecast": linear_forecast(rows, args.horizon),
        "notes": [
            "Baseline forecast uses simple linear trend over close prices.",
            "Use alongside fundamentals and scenario analysis.",
            "Educational use only; not investment advice.",
        ],
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
