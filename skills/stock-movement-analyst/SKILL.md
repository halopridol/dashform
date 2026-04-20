---
name: stock-movement-analyst
description: Analyze historical stock prices by date, summarize movement patterns, and generate transparent baseline forecasts. Use when users ask for date-window stock movement analysis, structured summaries, forecast scenarios (linear, moving-average, hybrid), and Buffett-style qualitative handoff.
---

# Stock Movement Analyst

Use this skill for deterministic, date-driven market history analysis and baseline projections.

## Suitable requests
- "Summarize how this stock moved between two dates"
- "Show risk metrics and biggest up/down days"
- "Generate a short-horizon baseline forecast"
- "Give me numbers first, then Buffett-style interpretation"

## Inputs expected
- CSV with required columns: `date`, `close`
- Optional columns: `open`, `high`, `low`, `volume`
- Optional date window: `start`, `end`
- Forecast horizon in trading days
- Forecast method: `linear`, `moving-average`, or `hybrid`

## Deterministic workflow
1. **Validate and normalize data**
   - Parse dates (`YYYY-MM-DD`), sort ascending, deduplicate by date.
   - Require at least 10 rows after filtering.
2. **Compute movement summary**
   - Total return, average daily return, annualized volatility, CAGR, Sharpe ratio.
   - Best/worst day and max drawdown.
3. **Generate forecast**
   - `linear`: ordinary least-squares trend on closes.
   - `moving-average`: rolling mean extrapolation.
   - `hybrid` (default): 60% linear + 40% moving average.
   - Forecast future **trading days** (skip weekends).
4. **Bridge to Buffett framing**
   - Convert quantitative signals to a structured handoff (`trend_direction`, `volatility_bucket`, `drawdown_severity`).
   - Then run Buffett skill for moat/management/cashflow/valuation interpretation.

## Script usage

```bash
python skills/stock-movement-analyst/scripts/analyze_stock_csv.py \
  --input /path/to/prices.csv \
  --start 2024-01-01 \
  --end 2025-12-31 \
  --horizon 10 \
  --forecast-method hybrid \
  --output-format json
```

For narrative output:

```bash
python skills/stock-movement-analyst/scripts/analyze_stock_csv.py \
  --input /path/to/prices.csv \
  --horizon 5 \
  --output-format pretty
```

## Output contract
- `range_summary`: period, row count, return/risk metrics
- `extremes`: best day, worst day, max drawdown
- `forecast`: selected method, slope, per-day projections
- `buffett_bridge`: structured qualitative handoff signals
- `notes`: method and risk caveats

## Risk language requirements
Always include:
- "Educational use only; not investment advice."
- Forecasts are statistical baselines, not intrinsic-value models.
- Results should be paired with business quality and valuation analysis.

## Buffett integration behavior
- If Buffett skill is available: pass `range_summary`, `extremes`, and `buffett_bridge` to it.
- If Buffett skill is unavailable: use `references/buffett_bridge.md` checklist and synthesis template.
