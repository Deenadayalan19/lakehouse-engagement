# Data Lineage — `main.acme_retail_poc`

```mermaid
graph LR
  n_main_acme_retail_poc_bronze_orders["acme_retail_poc.bronze_orders (**in-scope**)"]
  n_main_acme_retail_poc_gold_daily_revenue["acme_retail_poc.gold_daily_revenue (**in-scope**)"]
  n_main_acme_retail_poc_gold_daily_revenue_forecast["acme_retail_poc.gold_daily_revenue_forecast (**in-scope**)"]
  n_main_acme_retail_poc_bronze_orders --> n_main_acme_retail_poc_gold_daily_revenue
  n_main_acme_retail_poc_gold_daily_revenue --> n_main_acme_retail_poc_gold_daily_revenue_forecast
```

## Edges

- `main.acme_retail_poc.bronze_orders` -> `main.acme_retail_poc.gold_daily_revenue`
- `main.acme_retail_poc.gold_daily_revenue` -> `main.acme_retail_poc.gold_daily_revenue_forecast`
