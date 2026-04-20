---
name: stock-movement-analyst
description: Analyze historical stock prices by date, summarize movement patterns, and produce transparent baseline predictions. Use when users ask for date-based price movement analysis, trend summaries, or simple forward estimates; supports optional alignment with Buffett-style long-term investing analysis.
---

# Stock Movement Analyst

Use this skill when the user needs date-based historical stock analysis, including:
- Daily/weekly/monthly movement summaries
- Return statistics over a selected date range
- Volatility and drawdown highlights
- Simple, explainable short-horizon baseline forecasts
- Optional integration with a Buffett-oriented qualitative framing

## Inputs expected

- A CSV file with at least `date` and `close` columns.
- Optional columns: `open`, `high`, `low`, `volume`.
- Date range and forecast horizon (number of days ahead).

## Workflow

1. Validate and normalize the dataset.
   - Parse `date` into ISO format.
   - Sort ascending by date.
   - Remove duplicate dates (keep most recent row for duplicate date).
2. Compute summary metrics.
   - Total return for range.
   - Average daily return and annualized volatility.
   - Best/worst day and max drawdown.
3. Build an explainable baseline prediction.
   - Fit a linear trend to closing prices over time.
   - Report trend slope and projected values for next `N` trading days.
   - Provide confidence caveat that this is a baseline, not investment advice.
4. Produce a concise narrative.
   - Include what moved, when it moved, and how stable/unstable the period was.
   - If Buffett context is requested, append a long-term framing prompt (see references).

## Script usage

Use `scripts/analyze_stock_csv.py` for deterministic analysis:

```bash
python skills/stock-movement-analyst/scripts/analyze_stock_csv.py \
  --input /path/to/prices.csv \
  --start 2024-01-01 \
  --end 2025-12-31 \
  --horizon 5
```

## Output contract

The script prints JSON with:
- `range_summary`: date range + count + return/volatility metrics
- `extremes`: best/worst day and max drawdown
- `forecast`: baseline trend slope and projected dates/prices
- `notes`: assumptions and warnings

## Buffett integration

When the Buffett skill is available:
- Run this skill first for quantitative movement analysis.
- Then pass key outputs (`total_return`, `volatility`, `drawdown`, baseline trend) to the Buffett skill for qualitative interpretation (moat quality, management, cash generation, valuation discipline).

If the Buffett skill is unavailable, still provide a "Buffett-style follow-up checklist" from `references/buffett_bridge.md`.
