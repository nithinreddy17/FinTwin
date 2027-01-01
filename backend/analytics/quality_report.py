"""Read-only CSV profiling. Uses a temporary in-memory SQLite staging area."""
from pathlib import Path
import csv
import json
import re
import sqlite3

HERE = Path(__file__).resolve().parent
FIELDS = 'transaction_id user_id date transaction_type category amount payment_mode location notes'.split()
PLAIN = re.compile(r'[+-]?[0-9]+(?:\.[0-9]{1,2})?')

def report(paths):
    conn = sqlite3.connect(':memory:')
    try:
        conn.row_factory = sqlite3.Row
        conn.execute('CREATE TABLE stage(source TEXT, record_no INTEGER,' +
                     ','.join(f'{field} TEXT NOT NULL' for field in FIELDS) +
                     ',PRIMARY KEY(source,record_no))')
        details = {}
        for path in paths:
            blanks = dict.fromkeys(FIELDS, 0)
            nonplain = 0
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.reader(stream, strict=True)
                if next(reader, None) != FIELDS:
                    raise ValueError('Unexpected columns in ' + path.name)
                for i, row in enumerate(reader, start=1):
                    if len(row) != len(FIELDS) or not all(s.strip() for s in row[:2]):
                        raise ValueError(f'{path.name} record {i}: missing identifier or invalid width')
                    conn.execute('INSERT INTO stage VALUES(?,?,?,?,?,?,?,?,?,?,?)', (path.name,i,*row))
                    for key, value in zip(FIELDS, row):
                        blanks[key] += not value.strip()
                    amount = row[FIELDS.index('amount')].strip()
                    if amount and not PLAIN.fullmatch(amount):
                        nonplain += 1
            details[path.name] = dict(blank_cells=sum(blanks.values()), blanks=blanks,
                                     nonblank_amount_outside_plain_decimal=nonplain)
        return [dict(row, **details[row['source']])
                for row in conn.execute((HERE/'quality.sql').read_text())]
    finally:
        conn.close()

if __name__ == '__main__':
    print(json.dumps(report(sorted((HERE.parent/'Datasets').glob('budgetwise*.csv'))), indent=2))
