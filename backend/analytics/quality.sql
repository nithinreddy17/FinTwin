-- Preserve raw values. Exclude lineage columns when checking exact row equality.
WITH variants AS (
  SELECT source, user_id, transaction_id, date, transaction_type, category,
         amount, payment_mode, location, notes, count(*) AS copies
  FROM stage
  GROUP BY source, user_id, transaction_id, date, transaction_type, category,
           amount, payment_mode, location, notes
), keys AS (
  SELECT source, user_id, transaction_id, sum(copies) AS n, count(*) AS versions
  FROM variants
  GROUP BY source, user_id, transaction_id
)
SELECT source, sum(n) AS rows, sum(n - versions) AS exact_repeats,
       sum(versions) AS retained_if_exact_only, count(*) AS candidate_keys,
       sum(versions > 1) AS conflicting_keys,
       sum(CASE WHEN versions > 1 THEN n ELSE 0 END) AS rows_for_conflict_review
FROM keys GROUP BY source ORDER BY source;
