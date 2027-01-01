import csv
import pytest
from analytics.quality_report import FIELDS, report

def write(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    return path

def test_conflicting_keys_are_preserved_separately_from_exact_repeats(tmp_path):
    row = ['123','a','2026-01-01','Expense','Food','9.01','card','sample','']
    changed = row.copy()
    changed[5] = "malformed"
    different = row.copy()
    different[1] = 'b'
    a,b = report([write(tmp_path/'a.csv',[row,row,changed,different]),
                  write(tmp_path/'b.csv',[row])])
    assert (a['rows'],a['exact_repeats'],a['retained_if_exact_only']) == (4,1,3)
    assert (a['candidate_keys'],a['conflicting_keys'],a['rows_for_conflict_review']) == (2,1,3)
    assert a['nonblank_amount_outside_plain_decimal'] == 1
    assert a['blanks']['notes'] == 4
    assert b['exact_repeats'] == b['conflicting_keys'] == 0

def test_missing_owner_prevents_false_grouping(tmp_path):
    with pytest.raises(ValueError):
        report([write(tmp_path/'bad.csv',[['txn','',*['x']*7]])])

def test_supplied_files_match_independent_counts():
    from analytics.quality_report import HERE
    data = report(sorted((HERE.parent/'Datasets').glob('budgetwise*.csv')))
    assert [(x['rows'],x['exact_repeats'],x['blank_cells']) for x in data] == [
        (15900,900,5136),(15836,804,3439)]
