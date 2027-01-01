"""Offline synthetic report, never opens the application database."""
import sqlite3
from pathlib import Path

QUERY = Path(__file__).with_name("analytics").joinpath("monthly.sql").read_text()

def demo():
    db = sqlite3.connect(":memory:")
    try:
        db.execute("""CREATE TABLE financial_months(
          user_id TEXT, month TEXT, active_income NUMERIC, passive_income NUMERIC,
          money_spent NUMERIC, emi_monthly NUMERIC, miscellaneous_charges NUMERIC,
          UNIQUE(user_id,month))""")
        db.executemany("INSERT INTO financial_months VALUES(?,?,?,?,?,?,?)", [
            ("demo","2025-12",1000,0,400,100,0),
            ("demo","2026-01",950,50,350,100,0.01),
            ("demo","2026-03",0,0,50,0,0),
            ("other","2026-02",200,0,0,0,0)])
        return db.execute(QUERY, {"user_id":"demo"}).fetchall()
    finally:
        db.close()

if __name__ == "__main__":
    print("month income outflow surplus savings_pct surplus_delta")
    for row in demo():
        print(*row)
