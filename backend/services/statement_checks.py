"""INR review. Preserve the public rupee fields, check transitions in integer paise."""
import csv
import io
import re
from decimal import Decimal

NUMBER = re.compile(r"([+-]?)\s*₹?\s*((?:[0-9]{1,12}|[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,2}(?:,[0-9]{2})+,[0-9]{3})(?:\.[0-9]{1,2})?)\s*(cr|dr)?", re.I)


def money(raw):
    match = NUMBER.fullmatch(str(raw).strip())
    if not match:
        raise ValueError("Expected INR with at most two decimal places.")
    sign, digits, suffix = match.groups()
    if len(digits.replace(",", "").split(".")[0]) > 12:
        raise ValueError("Amount too large.")
    hints = {v for v in ({"-": "debit", "+": "credit"}.get(sign),
                          {"dr": "debit", "cr": "credit"}.get((suffix or "").lower())) if v}
    if len(hints) > 1:
        raise ValueError("Conflicting amount signs.")
    return int(Decimal(digits.replace(",", "")) * 100), next(iter(hints), None)


def signed(raw):
    n, hint = money(raw)
    return -n if hint == "debit" else n


def verify(rows):
    dates = [r.get("date") or "" for r in rows]
    reverse = dates == sorted(dates, reverse=True) and dates != sorted(dates)
    ordered = list(reversed(rows)) if reverse else rows
    checks = 0
    failures = []
    expected = None
    for i, row in enumerate(ordered):
        if expected is not None:
            amount = signed(row["amount"])
            expected += amount if row["type"] == "credit" else -amount
        if row.get("balance") in (None, ""):
            continue
        observed = signed(row["balance"])
        if expected is not None:
            checks += 1
            if expected != observed:
                failures.append(dict(index=len(rows)-1-i if reverse else i,
                                     date=row.get("date"), narration=row.get("narration"),
                                     amount=row["amount"], type=row["type"],
                                     expected_balance=expected/100, actual_balance=observed/100,
                                     difference=abs(expected-observed)/100))
        expected = observed
    complete = checks > 0 and checks == len(rows)-1 and (reverse or dates == sorted(dates))
    status = "mismatch" if failures else "verified" if complete else "unavailable"
    return dict(status=status, balance_verified=status == "verified", total_checked=checks,
                matched_transitions=checks-len(failures), anomalies=failures[:5],
                direction="reverse-chronological" if reverse else "chronological",
                summary=f"Running balances {status}. Checked {checks} transitions, {len(failures)} differences.")


def column(label):
    name = re.sub(r"[^a-z0-9]+", " ", label.lower()).strip()
    if name in {"dr cr", "cr dr", "type", "transaction type", "txn type", "credit debit", "debit credit"}:
        return "type"
    for field, terms in (
        ("balance", "balance bal"), ("date", "date time dt"),
        ("narration", "narration description particulars remarks details merchant receiver payee"),
        ("ref", "reference ref utr cheque id upi"), ("debit", "debit withdrawal withdrawals dr"),
        ("credit", "credit deposit deposits cr"), ("amount", "amount amt total"),
    ):
        if set(name.split()) & set(terms.split()):
            return field
    if name == "paid to":
        return "narration"
    return None


def parse(text, parse_date):
    source = text.lstrip("\ufeff").strip()
    try:
        delimiter = csv.Sniffer().sniff(source[:4096], delimiters=",\t;|").delimiter
    except csv.Error:
        delimiter = ","
    reader = csv.reader(io.StringIO(source, newline=""), delimiter=delimiter, strict=True)
    header = [column(s) for s in next(reader, [])]
    required = {"date"} | ({"debit", "credit"} if "debit" in header and "credit" in header else {"amount"})
    if not required.issubset(header) or any(header.count(k)>1 for k in required | {"balance", "type"}):
        raise ValueError("Use unambiguous Date, Amount or Debit/Credit columns.")
    if "amount" in header and ("debit" in header or "credit" in header):
        raise ValueError("Choose one amount layout.")
    result = []
    for cells in reader:
        if not any(c.strip() for c in cells):
            continue
        try:
            if len(cells) != len(header) or len(result) >= 10000:
                raise ValueError("Wrong column count or more than 10000 rows.")
            row = {}
            for k, v in zip(header, cells):
                row.setdefault(k, v.strip())
            date = parse_date(row["date"])
            if not date:
                raise ValueError("Invalid date.")
            narration = row.get("narration") or "Transaction"
            kind = {"credit":"credit", "cr":"credit", "debit":"debit", "dr":"debit"}.get(row.get("type","").lower())
            if row.get("type") and not kind:
                raise ValueError("Invalid transaction type.")
            if "amount" in row:
                amount, hint = money(row["amount"])
                if kind and hint and kind != hint:
                    raise ValueError("Conflicting direction.")
                direction = kind or hint
                if not direction:
                    raise ValueError("Supply Type or an explicit sign.")
            else:
                pairs = []
                for field in ("debit", "credit"):
                    if row[field] in ("", "-", "--"):
                        continue
                    val, hint = money(row[field])
                    if hint and hint != field:
                        raise ValueError("Conflicting direction.")
                    if val:
                        pairs.append((field, val))
                if len(pairs) != 1 or (kind and kind != pairs[0][0]):
                    raise ValueError("Expected one positive debit or credit.")
                direction, amount = pairs[0]
            if not amount:
                raise ValueError("Zero movement.")
            balance = signed(row["balance"]) if row.get("balance") else None
            result.append(dict(date=date.date().isoformat(), month=date.date().isoformat()[:7],
                               narration=narration, type=direction, amount=amount/100,
                               balance=None if balance is None else balance/100, reference=row.get("ref","")))
        except ValueError as error:
            raise ValueError(f"CSV row {reader.line_num}. {error}") from None
    if not result:
        raise ValueError("No transactions.")
    return result
