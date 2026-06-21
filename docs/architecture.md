# MVP Architecture

```text
vnstock_data / local snapshots
  -> Data quality node
  -> Deterministic strategy adapters
  -> Strategy-family aggregation
  -> Market and liquidity risk gate
  -> Recommendation contract
  -> Audit store
  -> API / dashboard / alerts
```

## Strategy policy

| Family | Initial lane | Purpose |
|---|---|---|
| Core MVP9 | Actionable | Primary candidate source |
| Flow V2 | Actionable | Primary candidate source; collapse correlated variants |
| Hostile combo | Research | Observe high-risk hostile-market leadership |
| Classic | Research | Confirmation, contradiction, and shadow evaluation |

## Agent boundary

LangGraph is the workflow runtime, not an alpha model. Numeric recommendations come from
versioned strategy and risk services. Future LLM analyst nodes may add evidence summaries,
critic reviews, and user-facing explanations, but the final publication gate remains rules-based.

