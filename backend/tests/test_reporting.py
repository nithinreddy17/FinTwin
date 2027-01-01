from analytics_demo import demo
from services.bank_statement_parser import bank_statement_parser as parser

def test_report_isolates_owner_and_handles_calendar_gaps_zero_and_fraction():
    assert demo() == [('2025-12',100000,50000,50000,50.0,None),
                      ('2026-01',100000,45001,54999,55.0,4999),
                      ('2026-03',0,5000,-5000,None,None)]

def test_refund_order_and_excess_do_not_cancel_emi():
    rows = [dict(month="2026-01", type=t, amount=a, category=c) for t,a,c in [
        ('credit',100.01,'money_spent'), ('debit',60,'money_spent'),
        ('debit',11,'emi_monthly')]]
    for order in (rows,rows[::-1]):
        m = parser.aggregate_monthly(order)[0]
        assert (m["money_spent"],m["total_outflow"]) == (0,11)
    rows[0]["amount"] = 0.01
    assert parser.aggregate_monthly(rows)[0]["money_spent"] == 59.99
