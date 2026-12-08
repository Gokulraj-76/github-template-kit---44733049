
import unittest
import pandas as pd

from src.rules import detect_suspicious_transactions


class TestSuspiciousRules(unittest.TestCase):

    def create_data(self, amounts, times=None, cities=None):

        count = len(amounts)

        if times is None:
            times = ["2026-12-01 12:00:00"] * count

        if cities is None:
            cities = ["Chennai"] * count

        return pd.DataFrame({
            "txn_id": [f"T{i+1:03}" for i in range(count)],
            "customer_id": ["C001"] * count,
            "timestamp": times,
            "amount": amounts,
            "merchant_category": ["Grocery"] * count,
            "city": cities,
            "home_city": ["Chennai"] * count
        })

    def test_high_amount_detection(self):

        df = self.create_data([1, 1, 1, 1, 1, 26])

        result = detect_suspicious_transactions(df)

        self.assertTrue(result.iloc[5]["high_amount_flag"])

    def test_exact_five_times_threshold(self):

        df = self.create_data([1, 1, 1, 1, 1, 25])

        result = detect_suspicious_transactions(df)

        self.assertFalse(result.iloc[5]["high_amount_flag"])

    def test_single_transaction(self):

        df = self.create_data([5000])

        result = detect_suspicious_transactions(df)

        self.assertFalse(result.iloc[0]["high_amount_flag"])

    def test_different_city_detection(self):

        df = self.create_data(
            [1000],
            cities=["Mumbai"]
        )

        result = detect_suspicious_transactions(df)

        self.assertTrue(result.iloc[0]["different_city_flag"])

    def test_same_city_detection(self):

        df = self.create_data([1000])

        result = detect_suspicious_transactions(df)

        self.assertFalse(result.iloc[0]["different_city_flag"])

    def test_night_time_detection(self):

        df = self.create_data(
            [1000],
            times=["2026-12-01 02:00:00"]
        )

        result = detect_suspicious_transactions(df)

        self.assertTrue(result.iloc[0]["night_time_flag"])

    def test_day_time_detection(self):

        df = self.create_data(
            [1000],
            times=["2026-12-01 14:00:00"]
        )

        result = detect_suspicious_transactions(df)

        self.assertFalse(result.iloc[0]["night_time_flag"])

    def test_risk_level(self):

        df = self.create_data(
            [1000, 1000, 1000],
            times=[
                "2026-12-01 14:00:00",
                "2026-12-01 02:00:00",
                "2026-12-01 02:00:00"
            ],
            cities=[
                "Chennai",
                "Chennai",
                "Mumbai"
            ]
        )

        result = detect_suspicious_transactions(df)

        self.assertEqual(result.iloc[0]["risk_level"], "Not flagged")
        self.assertEqual(result.iloc[1]["risk_level"], "Low")
        self.assertEqual(result.iloc[2]["risk_level"], "Medium")

    def test_invalid_amount(self):

        df = self.create_data(["invalid"])

        with self.assertRaises(ValueError):
            detect_suspicious_transactions(df)


if __name__ == "__main__":
    unittest.main()
