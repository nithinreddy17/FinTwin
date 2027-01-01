# FinTwinAI | Checking a monthly cash-flow ledger

A statement can add up at month end while individual rows are wrong. This React and FastAPI project previews INR transactions, tests running balances and lets the user review categories before saving a month. SQLite supports a laptop demo. No model key required.

**Try it in two minutes.** With the API running, open the ledger and upload [review.csv](examples/review.csv). The first balance of ₹1,050 anchors the check. Subtract ₹50.25 and ₹9.75 to reach ₹990. Two transitions can be checked. Change the final balance to 990.01 in a copy to see a mismatch. Remove the balance column for an incomplete check. A pass says nothing about missing transactions before the first row or bank authenticity.

```mermaid
flowchart TD
 A[CSV or PDF] --> B{Parse and validate}
 B -->|Invalid| C[Row error]
 B -->|Valid| D[Check balances]
 D --> E[Category review]
 F[Owner rules] --> E
 E -->|Signed in and confirmed| G[(SQLite monthly ledger)]
 G --> H[Dashboard and scenarios]
 G -. same schema .-> I[Standalone SQL example]
```

**Analyst case study.** [Should one transaction ID mean one row?](docs/data-quality.md) Reproduce conflicting keys and missing values with `python analytics/quality_report.py` from backend.

## Run on Windows 11

Use PowerShell at the repository root, Python 3.12 and Node 24. Use a fresh folder and database. The backend reads its own environment. For persistent local setup copy `backend/.env.example` to `backend/.env` and fill the secret privately. This one-session alternative generates a new key each time and invalidates old sign-ins.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
.\.venv\Scripts\python -m pip check
cd backend
$env:JWT_SECRET = (& ..\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))")
..\.venv\Scripts\python -m pytest -q
..\.venv\Scripts\python analytics_demo.py
..\.venv\Scripts\python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open another terminal at the root. Install from the workspace lock.

```powershell
npm ci --ignore-scripts
npm run test:frontend
npm run build:frontend
npm run dev:frontend
```

Open [UI](http://127.0.0.1:5173) and [interactive API](http://127.0.0.1:8000/docs). Sign up with synthetic data to persist months. Guest ledger data belongs to the browser profile. Demo and guest chat are transient. Use a fresh browser profile to avoid older local values. Never place credentials in Vite settings.

## API and data contract

| Request | Behavior |
|---|---|
| `POST /auth/register` | JSON name, email, password. Use returned access_token as a Bearer token. |
| `POST /financial/ingest` | Multipart file, optional password. Preview supports optional sign-in. Check body status even on HTTP 200. 413 above 5 MiB. CSV up to 10,000 rows with Date, Type, Amount or Date, Debit, Credit. Optional Balance and Narration. |
| `POST /financial/months` | Authenticated monthly upsert, e.g. `{"month":"2026-01","active_income":1000,"money_spent":60}`. Use a full snapshot when replacing data. GET lists your months. DELETE appends `/2026-01`. |
| `POST /financial/categorize/feedback` | Authenticated JSON merchant and category. The correction can affect subsequent uploads even if this review is cancelled. |
| `POST /chat/stream` | Question, months and optional conversation_id. Saving to a thread requires its owner. The answer is prepared before streaming. |

[SQL](backend/analytics/monthly.sql) computes income minus living spend, EMI and charges. Investment is excluded from mandatory outflow. The demo uses separate synthetic rows. It returns a January change of 4,999 paise, then a missing March comparison. Savings rate is undefined at zero income.

**Limits.** CSV pass requires exact adjacent balances in paise. Same-day sequence depends on the file. PDF extraction is provisional. Refunds offset living spend down to zero. Manual amounts and category edits need review. A multi-month save can partly succeed. Recheck existing months before retrying. Growth curves and reserve proxies are scenarios. Never interpret them as learned forecasts, confirmed cash reserves or advice. Keep external AI disabled. Training dependencies are optional and unverified.

![Local Chromium home screen](docs/home.png)

Based on the [team snapshot](https://github.com/nithinreddy17/FinTwin/tree/ea41de7242cbd0893b2796706fed00e92e728ee0) from the [upstream project](https://github.com/CHARANREDDY937/FinTwin). This guide covers the reviewed copy. Older planning notes may describe other versions.
