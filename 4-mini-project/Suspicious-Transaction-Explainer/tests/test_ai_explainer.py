
import unittest
import json

import pandas as pd

from types import SimpleNamespace
from unittest.mock import patch

from src.ai_explainer import (
    parse_json_response,
    generate_reviewer_notes
)


class TestAIExplainer(unittest.TestCase):

    def create_flagged_data(self):

        return pd.DataFrame({
            "txn_id": ["T001"],
            "timestamp": ["2026-12-01 02:00:00"],
            "amount": [5000],
            "merchant_category": ["Electronics"],
            "city": ["Mumbai"],
            "home_city": ["Chennai"],
            "triggered_rules": [
                ["Different city transaction",
                 "Night-time transaction"]
            ],
            "risk_level": ["Medium"],
            "is_flagged": [True]
        })

    def test_valid_json_response(self):

        response = '{"reviews": []}'

        result = parse_json_response(response)

        self.assertEqual(result, {"reviews": []})

    def test_invalid_json_response(self):

        with self.assertRaises(ValueError):
            parse_json_response("Invalid response")

    def test_empty_dataframe(self):

        df = self.create_flagged_data().iloc[0:0]

        result, error = generate_reviewer_notes(df)

        self.assertEqual(len(result), 0)
        self.assertIsNone(error)

    @patch(
        "src.ai_explainer.get_groq_client",
        side_effect=Exception("API unavailable")
    )
    def test_api_failure_fallback(self, mock_client):

        df = self.create_flagged_data()

        result, error = generate_reviewer_notes(df)

        self.assertIsNotNone(error)
        self.assertEqual(len(result), 1)

        self.assertEqual(
            result.iloc[0]["risk_level"],
            "Medium"
        )

        self.assertTrue(
            result.iloc[0]["is_flagged"]
        )

        self.assertIn(
            "unavailable",
            result.iloc[0]["ai_explanation"]
        )

    @patch("src.ai_explainer.load_prompt", return_value="Test prompt")
    @patch("src.ai_explainer.get_groq_client")
    def test_ai_explanation_preserves_flags(
        self, mock_client, mock_prompt
    ):

        fake_response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps({
                            "reviews": [{
                                "txn_id": "T001",
                                "explanation": "The transaction occurred in a different city at night.",
                                "reviewer_note": "Please verify the transaction."
                            }]
                        })
                    )
                )
            ]
        )

        fake_client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **kwargs: fake_response
                )
            )
        )

        mock_client.return_value = (
            fake_client,
            "test-model"
        )

        df = self.create_flagged_data()

        result, error = generate_reviewer_notes(df)

        self.assertIsNone(error)

        self.assertEqual(
            result.iloc[0]["risk_level"],
            "Medium"
        )

        self.assertTrue(
            result.iloc[0]["is_flagged"]
        )

        self.assertEqual(
            result.iloc[0]["txn_id"],
            "T001"
        )

        self.assertEqual(
            result.iloc[0]["reviewer_note"],
            "Please verify the transaction."
        )


if __name__ == "__main__":
    unittest.main()
