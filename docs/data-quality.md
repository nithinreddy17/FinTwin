# Can the pipeline keep just one row per transaction ID?

**Decision.** Preserve the raw records. Flag conflicting keys for review before publishing any spend total. No chronological update rule or authoritative source has been established. Keeping the first row would discard distinct data. Even exact copies require an explicit source contract before deletion.

From `backend` run `python analytics/quality_report.py` and `python -m pytest -q tests/test_quality.py`. The report uses only the Python standard library and a transient SQLite database. The tests require pytest. Both inputs have nine columns. A raw record is identified by source filename and record number. The candidate transaction key is source, user_id and transaction_id. The query compares all nine raw text fields within each file. Quoting is decoded by the CSV reader. It never combines the two datasets.

| Metric | budgetwise_finance_dataset.csv | budgetwise_synthetic_dirty.csv |
|---|---:|---:|
| Raw records | 15,900 | 15,836 |
| Exact repeat rows beyond first | 900 | 804 |
| Rows if keeping every distinct variant | 15,000 | 15,032 |
| Rows if keeping one per candidate key | 14,995 | 15,016 |
| Keys with conflicting variants | 5 | 16 |
| Raw rows associated with those keys | 10 | 32 |
| Blank date / amount | 486 / 291 | 344 / 178 |
| Blank notes | 2,335 | 1,534 |
| Nonblank amounts outside plain decimal format | 3,169 | 7,256 |

Removing exact copies would reduce row counts by 900/15,900 (5.66%) and 804/15,836 (5.08%). Choosing one record per key instead would lose another five and sixteen distinct variants. That is the sensitivity of the **record count**. It does not establish a monetary impact.

## What to check next

- Review the 10 and 32 flagged rows privately with the source owner. Establish whether IDs can be reused and whether any column represents a revision timestamp. Record unresolved conflicts explicitly.
- A blank note can be optional. A missing transaction date can prevent monthly assignment. Missing amount and missing date can overlap. Do not sum those counts into a rejected-row total.
- The decimal diagnostic accepts optional sign, digits and at most two fractional digits after trimming. Currency symbols, grouping and extra precision can fail it even for valid source amounts. Inspect formats and confirm units and currency before converting. Never fill unknown amounts with zero.
- The [SQL](../backend/analytics/quality.sql) groups variants first. This separates repeat copies from different facts attached to one candidate key. The staging script rejects unexpected schema, missing identifiers and malformed widths to prevent accidental pooling of unrelated records.
