
import unittest
from app import app, validate_identifier


class CINCheckerTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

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
            "Incorporation year is outside the expected range.",
            result["warnings"]
        )



    def test_missing_identifiers(self):
        response = self.client.post(
            "/validate",
            json={"identifiers": []}
        )
        self.assertEqual(response.status_code, 400)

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


if __name__ == "__main__":
    unittest.main()

