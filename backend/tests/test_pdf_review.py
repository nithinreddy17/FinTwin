import pytest
import pymupdf
from services.bank_statement_parser import bank_statement_parser as parser

@pytest.mark.asyncio
async def test_ungrouped_four_digit_pdf_amount_is_retained_but_provisional():
    with pymupdf.open() as doc:
        doc.new_page().insert_text((60,72),
          "Date     Description     Amount    Balance\n"
          "01/01/2026   SALARY CREDIT     1000.00  1050.00\n"
          "03/01/2026 Groceries debit    50.25   999.75")
        pdf = doc.tobytes()
    result = await parser.ingest_file(pdf, "test.pdf")
    assert result["status"] == "success"
    assert [(x["type"], x["amount"], x["balance"]) for x in result["transactions"]] == [
        ("credit",1000,1050),("debit",50.25,999.75)]
    assert not result["verification"]["balance_verified"]

def test_ungrouped_amount_in_multiline_statement():
    result = parser.extract_transactions_block_format("01/01/2026\nSALARY CREDIT\n1000.00\n1050.00")
    assert [(r["amount"],r["balance"]) for r in result] == [(1000,1050)]
