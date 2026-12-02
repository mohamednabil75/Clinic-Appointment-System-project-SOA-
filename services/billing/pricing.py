"""Pure price calculations, independent of Flask and MySQL."""
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_price(fee, completed_visits, coverage_percent=0, max_coverage=0,
                    booking_fee=32, loyalty_threshold=3, loyalty_discount_percent=10):
    fee = money(fee)
    discount = money(fee * Decimal(loyalty_discount_percent) / 100) if completed_visits >= loyalty_threshold else Decimal("0.00")
    after_discount = fee - discount
    covered = money(after_discount * Decimal(str(coverage_percent)) / 100)
    covered = money(min(covered, money(max_coverage)))
    booking = money(booking_fee)
    total = money(after_discount - covered + booking)
    return {"consultation_fee": fee, "loyalty_discount": discount,
            "insurance_covered": covered, "booking_fee": booking, "total": total}
