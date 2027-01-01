-- SQLite. Bind the authenticated owner's stored ID. All amounts are paise.
WITH totals AS (
  SELECT month,
    CAST(round(active_income*100) + round(passive_income*100) AS INTEGER) AS income,
    CAST(round(money_spent*100) + round(emi_monthly*100) +
         round(miscellaneous_charges*100) AS INTEGER) AS outflow
  FROM financial_months
  WHERE user_id = :user_id
), history AS (
  SELECT *, income-outflow AS surplus,
    lag(month) OVER (ORDER BY month) AS previous_month,
    lag(income-outflow) OVER (ORDER BY month) AS previous_surplus
  FROM totals
)
SELECT month, income, outflow, surplus,
       round(100.0*surplus/nullif(income,0),2) AS savings_pct,
       CASE WHEN date(previous_month || '-01','+1 month') = month || '-01'
            THEN surplus-previous_surplus END AS surplus_delta
FROM history ORDER BY month;
