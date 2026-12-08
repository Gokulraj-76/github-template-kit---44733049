
import unittest
from io import BytesIO

from src.data_loader import load_and_validate_csv


class TestCSVValidation(unittest.TestCase):

    def create_csv(self, content):
        return BytesIO(content.encode("utf-8"))

    def test_valid_csv(self):

        csv_data = """txn_id,customer_id,timestamp,amount,merchant_category,city,home_city
T001,C001,2026-12-01 10:00:00,1000,Grocery,Chennai,Chennai"""

        valid_df, invalid_df = load_and_validate_csv(
            self.create_csv(csv_data)
        )

        self.assertEqual(len(valid_df), 1)
        self.assertEqual(len(invalid_df), 0)

    def test_invalid_amount(self):

        csv_data = """txn_id,customer_id,timestamp,amount,merchant_category,city,home_city
T001,C001,2026-12-01 10:00:00,invalid,Grocery,Chennai,Chennai"""

        valid_df, invalid_df = load_and_validate_csv(
            self.create_csv(csv_data)
        )

        self.assertEqual(len(valid_df), 0)
        self.assertEqual(len(invalid_df), 1)

    def test_missing_columns(self):

        csv_data = """txn_id,customer_id,amount
T001,C001,1000"""

        with self.assertRaises(ValueError):
            load_and_validate_csv(
                self.create_csv(csv_data)
            )

    def test_empty_csv(self):

        csv_data = ""

        with self.assertRaises(ValueError):
            load_and_validate_csv(
                self.create_csv(csv_data)
            )

    def test_invalid_timestamp(self):

        csv_data = """txn_id,customer_id,timestamp,amount,merchant_category,city,home_city
T001,C001,invalid-date,1000,Grocery,Chennai,Chennai"""

        valid_df, invalid_df = load_and_validate_csv(
            self.create_csv(csv_data)
        )

        self.assertEqual(len(valid_df), 0)
        self.assertEqual(len(invalid_df), 1)


if __name__ == "__main__":
    unittest.main()
