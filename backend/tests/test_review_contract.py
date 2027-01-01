import pytest
from services.bank_statement_parser import bank_statement_parser as parser

HEADER = "Date,Narration,Type,Amount,Balance\n"
DATA = HEADER + "2026-01-01,Example,credit,1.00,1\n2026-01-02,Lunch,debit,1,0\n"

@pytest.mark.parametrize("bad", [
    DATA.replace("01-01", "02-31"), DATA.replace("1.00", "1.001"),
    DATA.replace("1.00", "NaN"), DATA.replace("1.00", "garbage"),
    DATA.replace("credit", "other"), DATA.replace(",1,0", ",1,0,extra"),
    "Date,Narration,Debit,Credit\n2026-01-02,x,2,3",
    DATA.replace("1.00", "-1.00"), DATA.replace("1.00", '"1,2"'),
    DATA.replace("Type", "Amount"), DATA.splitlines()[0],
])
def test_bad_batch_fails_without_partial_rows(bad):
    result = parser.parse_csv(bad)
    assert result["status"] == "error" and not result.get("transactions")

def test_exact_csv_and_zero():
    result = parser.parse_csv(DATA)
    assert result["verification"]["matched_transitions"] == 1
    assert result["transactions"][1]["balance"] == 0

def test_one_paisa():
    result = parser.parse_csv(DATA.replace(",1,0", ",1,0.01"))
    assert not result["verification"]["balance_verified"]
    assert result["verification"]["anomalies"][0]["difference"] == 0.01

def test_reverse_unequal_amounts_and_negative_balance():
    data = HEADER + "2026-01-02,food,debit,3,-1\n2026-01-01,pay,credit,2,2\n"
    check = parser.parse_csv(data)["verification"]
    assert check["balance_verified"] and check["direction"] == "reverse-chronological"

def test_indian_grouping_and_split_amounts():
    data = 'Date,Description,Debit Amount,Credit Amount,Balance\n01/01/2026,pay,,"₹1,20,000.50",120000.50\n02/01/2026,fee,0.50,,120000'
    result = parser.parse_csv(data)
    assert result["transactions"][0]["type"] == "credit"
    assert result["verification"]["matched_transitions"] == 1

def test_unavailable():
    assert not parser.get_sample_phonepe_csv()["verification"]["balance_verified"]
    assert not parser.verify_balance_continuity([])["balance_verified"]

def test_gap_does_not_count_as_full_coverage():
    check = parser.parse_csv(DATA + "2026-01-03,fee,debit,1,\n")["verification"]
    assert check["status"] == "unavailable" and check["total_checked"] == 1

def test_fractional_pass_rate_cannot_hide_mismatch():
    tx = [{"date":f"2026-01-0{i}", "balance":i if i<5 else 9, "amount":1, "type":"credit"} for i in range(1,6)]
    assert not parser.verify_balance_continuity(tx)["balance_verified"]

@pytest.mark.asyncio
async def test_invalid_month(async_client, user_a):
    response = await async_client.post("/financial/months", json={"month":"2026-13"}, headers=user_a["headers"])
    assert response.status_code == 422
