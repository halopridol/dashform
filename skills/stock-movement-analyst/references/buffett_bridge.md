# Buffett Bridge Checklist

Use this after quantitative movement analysis to add long-term, fundamentals-driven context.

## Inputs expected from this skill
- `range_summary.total_return`
- `range_summary.annualized_volatility`
- `extremes.max_drawdown`
- `forecast.slope_per_row`
- `buffett_bridge` block (trend + volatility/drawdown labels)

## Buffett-style follow-up prompts
1. **Business quality** — Is the business understandable and durable over 10+ years?
2. **Moat durability** — Are margins and market position resilient?
3. **Management quality** — Is capital allocation rational and shareholder-aligned?
4. **Cash generation** — Do free cash flows support reinvestment and resilience?
5. **Valuation discipline** — Is market price attractive vs normalized owner earnings?

## Mapping guidance
- Positive trend + low/moderate volatility: investigate quality compounding and entry valuation.
- Positive trend + high volatility: prioritize balance sheet strength and cyclicality checks.
- Negative/flat trend + deep drawdown: separate temporary shock from structural impairment.

## Synthesis template
- "From {start} to {end}, price action was {trend_summary} with {volatility_level} volatility."
- "Maximum drawdown reached {drawdown}, signaling {risk_takeaway}."
- "Statistical baseline forecast suggests {forecast_takeaway}, but intrinsic value depends on fundamentals."
- "Next diligence focus: {top_3_items}."

## Required safety language
Always state:
- "Educational analysis only; not investment advice."
- "Price trend forecasts do not replace intrinsic value assessment."
