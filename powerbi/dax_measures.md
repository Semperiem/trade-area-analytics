# Power BI DAX Measures — BeanRoute Coffee Trade Area Analytics

All measures live in the `_Measures` table. Star-schema model:  
`fact_store_performance` → `dim_store` → `dim_cluster`  
`fact_site_evaluation` → `dim_candidate_site` → `dim_cluster`

---

## Revenue & Traffic

```dax
[Total Revenue (VND M)] =
SUMX(
    fact_store_performance,
    fact_store_performance[revenue_actual_vnd_m]
)

[Total Forecast (VND M)] =
SUMX(
    fact_store_performance,
    fact_store_performance[revenue_forecast_vnd_m]
)

[Revenue vs Forecast %] =
DIVIDE(
    [Total Revenue (VND M)] - [Total Forecast (VND M)],
    [Total Forecast (VND M)],
    0
) * 100

[Avg Monthly Revenue / Store (VND M)] =
DIVIDE(
    [Total Revenue (VND M)],
    DISTINCTCOUNT(fact_store_performance[store_id]),
    0
)

[Total Customer Count] =
SUM(fact_store_performance[customer_count])

[Avg Ticket (VND k)] =
DIVIDE(
    [Total Revenue (VND M)] * 1000,
    [Total Customer Count],
    0
)
```

---

## Profitability

```dax
[Total EBITDA (VND M)] =
SUM(fact_store_performance[ebitda_vnd_m])

[EBITDA Margin %] =
DIVIDE(
    [Total EBITDA (VND M)],
    [Total Revenue (VND M)],
    0
) * 100

[Avg Rent-to-Revenue %] =
AVERAGEX(
    SUMMARIZE(
        fact_store_performance,
        fact_store_performance[store_id],
        fact_store_performance[year_month],
        "rtr", fact_store_performance[rent_to_revenue_pct]
    ),
    [rtr]
)

[Stores Above RTR Threshold] =
CALCULATE(
    DISTINCTCOUNT(fact_store_performance[store_id]),
    fact_store_performance[rent_to_revenue_pct] > 32
)
```

---

## Time Intelligence

```dax
[Revenue MoM %] =
VAR CurrentMonth  = [Total Revenue (VND M)]
VAR PreviousMonth = CALCULATE(
    [Total Revenue (VND M)],
    DATEADD(dim_date[full_date], -1, MONTH)
)
RETURN
DIVIDE(CurrentMonth - PreviousMonth, PreviousMonth, 0) * 100

[Revenue YoY %] =
VAR CurrentYear  = [Total Revenue (VND M)]
VAR PreviousYear = CALCULATE(
    [Total Revenue (VND M)],
    SAMEPERIODLASTYEAR(dim_date[full_date])
)
RETURN
DIVIDE(CurrentYear - PreviousYear, PreviousYear, 0) * 100

[Revenue Rolling 3M (VND M)] =
CALCULATE(
    [Total Revenue (VND M)],
    DATESINPERIOD(dim_date[full_date], LASTDATE(dim_date[full_date]), -3, MONTH)
)

[Revenue YTD (VND M)] =
CALCULATE(
    [Total Revenue (VND M)],
    DATESYTD(dim_date[full_date])
)
```

---

## Post-Opening Analysis

```dax
[Avg Revenue by POM] =
AVERAGEX(
    VALUES(fact_store_performance[post_opening_month]),
    CALCULATE(AVERAGE(fact_store_performance[revenue_actual_vnd_m]))
)

[Ramp Index %] =
-- Revenue as % of mature-phase (month 18+) average
VAR MatureAvg =
    CALCULATE(
        AVERAGE(fact_store_performance[revenue_actual_vnd_m]),
        fact_store_performance[post_opening_month] >= 18
    )
RETURN
DIVIDE([Total Revenue (VND M)], MatureAvg * DISTINCTCOUNT(fact_store_performance[store_id]), 0) * 100

[Consecutive Months Underperforming] =
-- Custom measure returning max streak of months below -10% variance for selected store
VAR StoreID = SELECTEDVALUE(dim_store[store_id])
VAR MonthlyVariances =
    ADDCOLUMNS(
        FILTER(
            fact_store_performance,
            fact_store_performance[store_id] = StoreID
        ),
        "IsUnder", IF(fact_store_performance[variance_pct] < -10, 1, 0)
    )
RETURN
-- Simplified: count months below threshold in last 6 months
CALCULATE(
    COUNTROWS(fact_store_performance),
    fact_store_performance[store_id] = StoreID,
    fact_store_performance[variance_pct] < -10,
    TOPN(6, VALUES(fact_store_performance[year_month]), fact_store_performance[year_month], DESC)
)
```

---

## Cluster Planning

```dax
[Market Saturation %] =
DIVIDE(
    CALCULATE(DISTINCTCOUNT(dim_store[store_id]), dim_store[status] = "Active"),
    SELECTEDVALUE(dim_cluster[store_target]),
    0
) * 100

[NSO Slots Remaining] =
SELECTEDVALUE(dim_cluster[store_target])
- CALCULATE(
    DISTINCTCOUNT(dim_store[store_id]),
    dim_store[status] = "Active"
  )

[Approved Sites in Pipeline] =
CALCULATE(
    COUNTROWS(dim_candidate_site),
    dim_candidate_site[evaluation_status] = "Approved"
)

[Avg Composite Site Score] =
AVERAGE(fact_site_evaluation[composite_score])
```

---

## Row-Level Security (RLS)

```dax
-- Cluster Manager Role: restrict to own cluster(s)
[RLS_ClusterFilter] =
dim_cluster[cluster_id] IN
    LOOKUPVALUE(
        user_cluster_map[cluster_id],
        user_cluster_map[user_email], USERPRINCIPALNAME()
    )
```

---

## Formatting Measures (for card visuals)

```dax
[Revenue Display] =
VAR Rev = [Total Revenue (VND M)]
RETURN
IF(Rev >= 1000,
    FORMAT(Rev / 1000, "0.0") & " TỶ VND",
    FORMAT(Rev, "#,##0") & " M VND"
)

[Performance Flag] =
SWITCH(
    TRUE(),
    [Revenue vs Forecast %] >  10, "⬆ Outperformer",
    [Revenue vs Forecast %] < -10, "⬇ Underperformer",
    "◼ On Track"
)

[RTR Status] =
SWITCH(
    TRUE(),
    [Avg Rent-to-Revenue %] > 32, "🔴 High Risk",
    [Avg Rent-to-Revenue %] > 25, "🟡 Watch",
    "🟢 Healthy"
)
```
