"""Synthetic CSV parser cost, excluding I/O, classification, network and database."""
import json
import statistics
import time
from services.bank_statement_parser import bank_statement_parser as parser

def run(n=1000):
    csv = "Date,Narration,Type,Amount,Balance\n" + "".join(
        f"2026-01-01,Sample {i},debit,1.00,{n-i}.00\n" for i in range(n))
    elapsed = []
    for _ in range(11):
        start = time.perf_counter_ns()
        result = parser.parse_csv(csv)
        elapsed.append((time.perf_counter_ns() - start) / 1e6)
        assert result["status"] == "success" and len(result["transactions"]) == n
    return dict(rows=n, verification=result.get("verification",{}).get("status"),
                median_ms=statistics.median(elapsed[1:]), samples_ms=elapsed[1:])

if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
