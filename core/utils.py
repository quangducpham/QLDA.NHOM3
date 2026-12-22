"""Định dạng tiền tệ Việt Nam: 1000000 -> '1.000.000'."""
from decimal import Decimal, InvalidOperation


def format_money(value):
    if value is None or value == "":
        return ""
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    return f"{number:,.0f}".replace(",", ".")
