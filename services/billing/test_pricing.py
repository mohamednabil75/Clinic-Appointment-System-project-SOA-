import unittest
from decimal import Decimal
from pricing import calculate_price


class BillingPricingTests(unittest.TestCase):
    def test_gold_with_loyalty(self):
        result = calculate_price(600, 5, 80, 500)
        self.assertEqual(result["loyalty_discount"], Decimal("60.00"))
        self.assertEqual(result["insurance_covered"], Decimal("432.00"))
        self.assertEqual(result["total"], Decimal("140.00"))

    def test_basic_without_loyalty(self):
        result = calculate_price(350, 0, 50, 200)
        self.assertEqual(result["total"], Decimal("207.00"))

    def test_cap_applies(self):
        result = calculate_price(600, 0, 100, 300)
        self.assertEqual(result["insurance_covered"], Decimal("300.00"))
        self.assertEqual(result["total"], Decimal("332.00"))

    def test_no_insurance(self):
        result = calculate_price(250, 0)
        self.assertEqual(result["total"], Decimal("282.00"))

    def test_loyalty_threshold(self):
        self.assertEqual(calculate_price(400, 2)["loyalty_discount"], Decimal("0.00"))
        self.assertEqual(calculate_price(400, 3)["loyalty_discount"], Decimal("40.00"))

    def test_rounding(self):
        result = calculate_price("99.99", 3, 50, 200)
        self.assertEqual(result["loyalty_discount"], Decimal("10.00"))
        self.assertEqual(result["insurance_covered"], Decimal("45.00"))
        self.assertEqual(result["total"], Decimal("76.99"))


if __name__ == "__main__":
    unittest.main()
