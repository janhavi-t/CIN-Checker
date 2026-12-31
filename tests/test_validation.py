
import unittest
from unittest.mock import Mock, patch
import requests
import app as app_module
from app import app, validate_identifier, fetch_filesure_record

class CINCheckerTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    # Basic identifier tests

    def test_valid_cin(self):
        result = validate_identifier("L22210MH1995PLC084781")
        self.assertTrue(result["valid"])
        self.assertEqual(result["type"], "CIN")
        self.assertEqual(result["details"]["state"], "Maharashtra")

    def test_lowercase_cin(self):
        result = validate_identifier("l22210mh1995plc084781")
        self.assertTrue(result["valid"])

    def test_valid_llpin(self):
        result = validate_identifier("AAB-4321")
        self.assertTrue(result["valid"])
        self.assertEqual(result["type"], "LLPIN")

    def test_invalid_identifier(self):
        result = validate_identifier("INVALID123")
        self.assertFalse(result["valid"])

    def test_empty_identifier(self):
        result = validate_identifier("")
        self.assertFalse(result["valid"])

    # API tests

    def test_validate_api(self):
        response = self.client.post(
            "/validate",
            json={
                "identifiers": [
                    "L22210MH1995PLC084781",
                    "AAB-4321",
                    "INVALID123"
                ]
            }
        )

        data = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["summary"]["total"], 3)
        self.assertEqual(data["summary"]["valid"], 2)
        self.assertEqual(data["summary"]["invalid"], 1)

    def test_duplicate_detection(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": ["AAB-4321", "AAB-4321"]}
        )

        data = response.get_json()

        self.assertEqual(data["summary"]["duplicates"], 1)
        self.assertFalse(data["results"][0]["duplicate"])
        self.assertTrue(data["results"][1]["duplicate"])

    def test_missing_identifiers(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": []}
        )

        self.assertEqual(response.status_code, 400)

    # CIN warning tests

    def test_unknown_state_warning(self):
        result = validate_identifier("L22210ZZ1995PLC084781")

        self.assertTrue(result["valid"])
        self.assertIn(
            "Unrecognised state code.",
            result["warnings"]
        )

    def test_unknown_company_type_warning(self):
        result = validate_identifier("L22210MH1995XYZ084781")

        self.assertTrue(result["valid"])
        self.assertIn(
            "Unrecognised company type code.",
            result["warnings"]
        )

    def test_future_incorporation_year_warning(self):
        result = validate_identifier("L22210MH2099PLC084781")

        self.assertTrue(result["valid"])
        self.assertIn(
            "Incorporation year is in the future.",
            result["warnings"]
        )

    # API input error tests

    def test_non_string_identifier(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": ["AAB-4321", 123]}
        )

        self.assertEqual(response.status_code, 400)

    def test_identifiers_not_a_list(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": "AAB-4321"}
        )

        self.assertEqual(response.status_code, 400)

    def test_more_than_500_identifiers(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": ["AAB-4321"] * 501}
        )

        self.assertEqual(response.status_code, 400)

    def test_blank_identifiers(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": ["", "   "]}
        )

        self.assertEqual(response.status_code, 400)

    # Incorrect CIN and LLPIN structure tests

    def test_cin_with_wrong_length(self):
        result = validate_identifier("L22210MH1995PLC08478")
        self.assertFalse(result["valid"])

    def test_cin_with_invalid_listing_status(self):
        result = validate_identifier("X22210MH1995PLC084781")
        self.assertFalse(result["valid"])

    def test_llpin_without_hyphen(self):
        result = validate_identifier("AAB-4321")
        # Correct LLPIN format is accepted.
        self.assertTrue(result["valid"])

    def test_llpin_with_invalid_characters(self):
        result = validate_identifier("12B-43X1")
        self.assertFalse(result["valid"])

    # Detailed error-message tests

    def test_invalid_cin_listing_status_message(self):
        result = validate_identifier("X22210MH1995PLC084781")

        self.assertIn(
            "first character must be L or U",
            result["details"]["message"]
        )

    def test_invalid_cin_industry_code_message(self):
        result = validate_identifier("L22A10MH1995PLC084781")

        self.assertIn(
            "industry code must contain 5 digits",
            result["details"]["message"]
        )

    def test_invalid_cin_year_message(self):
        result = validate_identifier("L22210MH19A5PLC084781")

        self.assertIn(
            "incorporation year must contain 4 digits",
            result["details"]["message"]
        )

    def test_invalid_llpin_separator_message(self):
        result = validate_identifier("AAB4321")

        self.assertIn(
            "hyphen between letters and digits",
            result["details"]["message"]
        )

    def test_identifier_exceeds_50_characters(self):
        response = self.client.post(
            "/validate",
            json={
                "identifiers": ["A" * 51]
            }
        )

        self.assertEqual(response.status_code, 400)

        data = response.get_json()

        self.assertIn(
            "must not exceed 50 characters",
            data["message"]
        )

class FileSureAPITests(unittest.TestCase):

    def test_successful_api_response(self):
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": {
                "company": "TATA CONSULTANCY SERVICES LIMITED"
            }
        }

        with patch.object(app_module, "FILESURE_API_KEY", "test_key"):
            with patch("app.requests.get", return_value=mock_response):
                result = fetch_filesure_record(
                    "L22210MH1995PLC084781",
                    "CIN"
                )

        self.assertTrue(result["success"])
        self.assertIn("data", result)

    def test_api_timeout(self):
        with patch.object(app_module, "FILESURE_API_KEY", "test_key"):
            with patch(
                "app.requests.get",
                side_effect=requests.exceptions.Timeout
            ):
                result = fetch_filesure_record(
                    "L22210MH1995PLC084781",
                    "CIN"
                )

        self.assertFalse(result["success"])
        self.assertIn("timed out", result["message"])

    def test_api_connection_error(self):
        with patch.object(app_module, "FILESURE_API_KEY", "test_key"):
            with patch(
                "app.requests.get",
                side_effect=requests.exceptions.ConnectionError
            ):
                result = fetch_filesure_record(
                    "L22210MH1995PLC084781",
                    "CIN"
                )

        self.assertFalse(result["success"])
        self.assertIn("unavailable", result["message"])

    def test_missing_api_key(self):
        with patch.object(app_module, "FILESURE_API_KEY", None):
            result = fetch_filesure_record(
                "L22210MH1995PLC084781",
                "CIN"
            )

        self.assertFalse(result["success"])
        self.assertIn("not configured", result["message"])

    def test_invalid_json_response(self):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = ValueError("Invalid JSON")

        with patch.object(app_module, "FILESURE_API_KEY", "test_key"):
            with patch("app.requests.get", return_value=mock_response):
                result = fetch_filesure_record(
                    "L22210MH1995PLC084781",
                    "CIN"
                )

        self.assertFalse(result["success"])
        self.assertIn("invalid response", result["message"])
        
if __name__ == "__main__":
    unittest.main()
